"""Fetch/check a pinned public sample, clean in pandas, run SQLite, render the dashboard."""
from argparse import ArgumentParser
from datetime import date
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import sqlite3
from urllib.request import urlopen

import pandas as pd

from clean import clean

ROOT = Path(__file__).resolve().parents[1]
SOURCE_PAGE = 'https://huggingface.co/datasets/theirstack/india-job-postings-dataset'
REVISION = '38f61734728b6c5d3e6b2ccc28c97322ed5dce2a'
SOURCE = f'{SOURCE_PAGE}/resolve/{REVISION}/data/train.parquet'
SHA256 = '45a9b45dbe92d84e388abc64a5e3fd1a33b4aa03770f9b2e843b8c67043347ea'
LICENSE = 'https://creativecommons.org/licenses/by/4.0/'
FLOOR_INR = 400000  # Applicant's screening threshold, not an estimate from the data.

QUERIES = ['00_snapshot', '01_work_modes', '02_role_families', '03_seniority',
           '04_analyst_titles', '05_pay_visibility']


def fetch(path, offline):
    if not path.exists():
        if offline:
            raise FileNotFoundError(f'{path} is missing. Fetch it or provide --input.')
        with urlopen(SOURCE, timeout=45) as response:
            content = response.read(10_000_000)
        if sha256(content).hexdigest() != SHA256:
            raise ValueError('Downloaded data does not match the pinned source checksum.')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    if sha256(path.read_bytes()).hexdigest() != SHA256:
        raise ValueError('Input does not match the pinned source checksum. Move it aside and retry.')
    return pd.read_parquet(path)


def run_sql(frame):
    if sqlite3.sqlite_version_info < (3, 30, 0):
        raise RuntimeError('SQLite 3.30 or newer is required (aggregate FILTER).')
    with sqlite3.connect(':memory:') as conn:
        frame.to_sql('jobs', conn, index=False)
        conn.execute('CREATE UNIQUE INDEX jobs_id ON jobs(id)')
        return {name: pd.read_sql_query((ROOT / 'sql' / f'{name}.sql').read_text(), conn,
                params={'floor_inr': FLOOR_INR}).to_dict('records') for name in QUERIES}


def verify(frame, results):
    k = results['00_snapshot'][0]
    assert 0 < k['remote_tech_n'] <= k['tech_n'] <= k['india_n'] == len(frame)
    assert sum(r['n'] for r in results['01_work_modes']) == k['tech_n']
    assert sum(r['n'] for r in results['02_role_families']) == k['remote_tech_n']
    assert sum(r['n'] for r in results['05_pay_visibility']) == k['remote_tech_n']
    for cohort in ('Remote only', 'On-site only'):
        series = [r for r in results['03_seniority'] if r['cohort'] == cohort]
        assert sum(r['n'] for r in series) == series[0]['total']
    analyst = frame.loc[frame.analyst_title.eq(1)]
    assert sum(r['n'] for r in results['04_analyst_titles']) == len(analyst)
    assert k['junior_remote_analyst_n'] == len(analyst.loc[analyst.work_mode.eq('Remote only') & analyst.seniority.eq('Junior')])


def sections(results):
    k = results['00_snapshot'][0]
    mode, roles, levels, analyst, pay = [results[name] for name in QUERIES[1:6]]
    remote = next(r for r in mode if r['label'] == 'Remote only')
    onsite = next(r for r in mode if r['label'] == 'On-site only')
    mixed = next(r for r in mode if r['label'] == 'Remote + hybrid')
    unlabeled = next(r for r in mode if r['label'] == 'Not stated')
    mid, remote_senior, site_senior, site_junior = [next(r for r in levels if r['cohort'] == c and r['label'] == l) for c,l in [('Remote only','Mid-level'),('Remote only','Senior'),('On-site only','Senior'),('On-site only','Junior')]]
    ra = next(r for r in analyst if r['label'] == 'Remote only')
    ar = sum(r['n'] for r in analyst)
    missing, yes, no = [next(r for r in pay if r['label'] == label) for label in ('No usable annual INR minimum','At or above target','Below target')]
    return [
        dict(key='01_work_modes', topic='Work arrangement', unit=f'Share of {k["tech_n"]:,} title-matched tech postings',
             question='How often were tech postings remote-only?', rows=mode, style='pct', focus={'Remote only'},
             finding=f'Of {k["tech_n"]:,} title-matched tech postings, {remote["n"]} ({remote["pct"]:.1f}%) were marked remote-only and {onsite["n"]} ({onsite["pct"]:.1f}%) on-site only. The {mixed["n"]} also marked hybrid and the {unlabeled["n"]} with no work mode stayed separate. This is the share in the sample, not the remote share of Indian tech hiring.'),
        dict(key='02_role_families', topic='Role families', unit=f'Postings · remote-only tech · n = {k["remote_tech_n"]}',
             question='Which tech roles appeared in the remote-only group?', rows=roles, style='count', focus={roles[0]['label']},
             finding=f'{roles[0]["label"]} led the title-based count ({roles[0]["n"]} of {k["remote_tech_n"]}), followed by {roles[1]["label"].lower()} ({roles[1]["n"]}) and {roles[2]["label"].lower()} ({roles[2]["n"]}). Data / AI includes engineering, analyst and other titles, so its count is not an analyst-job count. The chart shows the mix of this group, not the probability of finding a remote job in each field.'),
        dict(key='03_seniority', topic='Seniority', unit=f'Share within mode · remote n = {remote["n"]} · on-site n = {onsite["n"]}',
             question='How did seniority differ by work mode?', rows=levels, style='group', focus=set(),
             finding=f'Mid-level was the largest remote-only group ({mid["n"]} of {mid["total"]}, {mid["pct"]:.1f}%). The publisher tagged {remote_senior["pct"]:.1f}% of remote-only tech postings Senior, compared with {site_senior["pct"]:.1f}% on-site. No remote-only tech posting was tagged Junior, versus {site_junior["n"]} on-site. These are publisher labels, not verified experience requirements.'),
        dict(key='04_analyst_titles', topic='Analyst roles', unit=f'Title matches · all work modes · n = {ar}',
             question='What did the sample show for analyst titles?', rows=analyst, style='count', focus={'Remote only'},
             finding=f'The narrow analyst-title filter found {ar} postings, {ra["n"]} marked remote-only. Neither remote-only result was tagged Junior. The sample is too small to rank analyst skills, estimate analyst pay, or conclude that junior remote analyst roles do not exist.'),
        dict(key='05_pay_visibility', topic='Pay visibility', unit=f'Postings · remote-only tech · n = {k["remote_tech_n"]}',
             question='Could a ₹4 LPA minimum be verified from the data?', rows=pay, style='count', focus={'At or above target'},
             finding=f'{missing["n"]} of {k["remote_tech_n"]} remote-only tech postings ({missing["pct"]:.1f}%) did not have a usable annual INR minimum. Of the {yes["n"] + no["n"]} that did, {yes["n"]} met the ₹4 lakh minimum and {no["n"]} fell below it. This is a coverage check across tech roles, not a pay estimate for junior analysts; a stated minimum is not a guaranteed offer or CTC.'),
    ]


def bars(section):
    rows = section['rows']
    if section['style'] == 'group':
        groups = []
        for label in dict.fromkeys(r['label'] for r in rows):
            lines = []
            for r in (r for r in rows if r['label'] == label):
                kind = 'remote' if r['cohort'] == 'Remote only' else 'site'
                lines.append(f'<div class="paired-row"><span class="mode-name">{escape(r["cohort"])}</span>'
                             f'<span class="track" aria-hidden="true"><i class="{kind}" style="--fill:{r["pct"]}%"></i></span>'
                             f'<span class="value">{r["pct"]:.1f}% <small>({r["n"]})</small></span></div>')
            groups.append(f'<div class="paired-group"><div class="group-name">{escape(label)}</div>{"".join(lines)}</div>')
        return '<div class="pairs">' + ''.join(groups) + '</div>'
    pct = section['style'] == 'pct'
    max_count = max(r['n'] for r in rows)
    items = []
    for r in rows:
        width = r['pct'] if pct else 100 * r['n'] / max_count
        value = f'{r["pct"]:.1f}% <small>({r["n"]})</small>' if pct else str(r['n'])
        if 'junior_n' in r:
            value += f' <small>({r["junior_n"]} junior)</small>'
        accent = 'remote' if r['label'] in section['focus'] else 'site'
        items.append(f'<li><div class="bar-label"><span>{escape(r["label"])}</span><span class="value">{value}</span></div>'
                     f'<span class="track" aria-hidden="true"><i class="{accent}" style="--fill:{width:.4f}%"></i></span></li>')
    return '<ul class="bars">' + ''.join(items) + '</ul>'


def render(result):
    k = result['00_snapshot'][0]
    cards = sections(result)
    (ROOT / 'dashboard' / 'analysis.json').write_text(json.dumps({'source': SOURCE_PAGE, 'dataset_revision': REVISION,
        'salary_threshold_inr': FLOOR_INR, 'sql_output': result}, indent=2, ensure_ascii=False) + '\n')
    numbers = [(k['india_n'], 'India postings in the sample'), (k['tech_n'], 'Title-matched tech postings'), (k['remote_tech_n'], 'Remote-only tech postings')]
    metrics = ''.join(f'<div><dt>{label}</dt><dd>{n:,}</dd></div>' for n, label in numbers)
    nav = ''.join(f'<a href="#{c["key"]}">{c["topic"]}</a>' for c in cards)
    rendered = []
    for i, card in enumerate(cards, 1):
        sql = escape((ROOT / 'sql' / f'{card["key"]}.sql').read_text().strip())
        rendered.append(f'''<article class="card card-{i}" id="{card['key']}">
  <p class="eyebrow index">{i:02d} / {card['topic']}</p><h3>{card['question']}</h3>
  <p class="unit">{card['unit']}</p>{bars(card)}
  <p class="finding">{escape(card['finding'])}</p>
  <details><summary>Inspect the SQL</summary><pre><code>{sql}</code></pre></details>
</article>''')
    first = date.fromisoformat(k['first_day']).strftime('%d %b %Y').lstrip('0')
    last = date.fromisoformat(k['last_day']).strftime('%d %b %Y').lstrip('0')
    tmpl = (ROOT / 'analysis' / 'page.html').read_text()
    replacements = {'DATE_RANGE': f'{first} to {last}', 'METRICS': metrics, 'NAV': nav, 'CARDS': '\n'.join(rendered),
                    'SOURCE_PAGE': SOURCE_PAGE, 'LICENSE': LICENSE}
    for key, value in replacements.items():
        tmpl = tmpl.replace(f'%%{key}%%', value)
    (ROOT / 'dashboard' / 'index.html').write_text(tmpl)
    md = (ROOT / 'analysis' / 'readme.md').read_text()
    live_file = ROOT / 'dashboard-url.txt'
    live = f'[Open the live dashboard]({live_file.read_text().strip()}) · ' if live_file.exists() else ''
    md = md.replace('%%LIVE%%', live)
    findings = '\n\n'.join(f'**{i}. {c["question"]}** ([SQL](sql/{c["key"]}.sql))\n\n{c["finding"]}' for i,c in enumerate(cards,1))
    for key, value in {'DATE_RANGE': replacements['DATE_RANGE'], 'INDIA_N': f'{k["india_n"]:,}', 'TECH_N': str(k['tech_n']),
                       'REMOTE_N': str(k['remote_tech_n']), 'FINDINGS': findings, 'SOURCE_PAGE': SOURCE_PAGE, 'LICENSE': LICENSE}.items():
        md = md.replace(f'%%{key}%%', value)
    (ROOT / 'README.md').write_text(md)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT / 'data' / 'source.parquet')
    parser.add_argument('--offline', action='store_true', help='Read only an existing, checksum-verified file.')
    args = parser.parse_args()
    frame = clean(fetch(args.input, args.offline))
    results = run_sql(frame)
    verify(frame, results)
    render(results)
    print(json.dumps(results['00_snapshot'][0], ensure_ascii=False))


if __name__ == '__main__':
    main()
