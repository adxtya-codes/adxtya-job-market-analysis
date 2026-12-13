"""Input contract and title-only classification for the TheirStack India sample."""
import json
import re
import unicodedata

import pandas as pd

# First match wins. Narrow on purpose: a title is evidence about a role, not skills.
ANALYST = r'\b(?:data|business intelligence|bi|reporting|analytics) analysts?\b'
RULES = [
    ('Data / AI', ANALYST + r'|\b(?:data (?:engineer|scientist|architect|steward|governance|migration)|dataops|analytics engineer|artificial intelligence|machine learning|mlops|(?:generative |agentic )?ai (?:engineer|architect|developer)|bi developer|power bi)\b'),
    ('Cloud / IT / security', r'\b(?:devops|sre|site reliability|cloud (?:engineer|architect|platform|security)|platform engineer|infrastructure engineer|network engineer|cybersecurity|(?:application|software|information|endpoint) security|security (?:operations|engineer|architect|analyst)|systems? (?:engineer|architect)|support engineer|help desk engineer|system administrator|endpoint engineer)\b'),
    ('QA / test', r'\b(?:qa (?:automation|engineer|analyst|tester|lead|specialist)|quality assurance (?:engineer|analyst|tester|automation)|sdet|test (?:automation|engineer)|software tester)\b'),
    ('Enterprise platforms', r'\b(?:sap|servicenow|salesforce|workday|peoplesoft|jd edwards|oracle cloud|oracle erp|dynamics 365|infor)\b'),
    ('Software development', r'\b(?:software (?:development |application )?(?:engineer|developer|architect)|(?:front[ -]?end|back[ -]?end|full[ -]?stack|web|mobile|android|ios|java|python|react(?:js)?|wordpress|application|firmware|microservices|\.net) (?:software )?(?:developer|engineer|development lead)|forward deployed engineer|lead software engineer|enterprise integration engineer|application developer|senior developer)\b'),
]
EXCLUDE = re.compile(r'\b(?:recruiter|recruitment|talent acquisition|sales executive|sales manager|account executive|customer success)\b')
MODES = {
    frozenset({'remote'}): 'Remote only',
    frozenset({'remote','hybrid'}): 'Remote + hybrid',
    frozenset({'hybrid'}): 'Hybrid only',
    frozenset({'on_site'}): 'On-site only',
    frozenset(): 'Not stated',
}


def classify(title):
    title = unicodedata.normalize('NFKC', title).casefold()
    title = re.sub(r'[\u2010-\u2015]', '-', title)
    if EXCLUDE.search(title):
        return ('Unclassified', False)
    return (next((name for name, pattern in RULES if re.search(pattern, title)), 'Unclassified'),
            bool(re.search(ANALYST, title)))


def work_mode(value):
    tags = frozenset(json.loads(value)) if pd.notna(value) else frozenset()
    return MODES.get(tags, 'Other / mixed')


def clean(raw):
    cols = ['id','job_title','date_posted','country_code','workplace_types','remote','hybrid',
            'seniority','salary_currency','salary_period','min_salary','max_salary']
    d = raw.loc[:, cols].copy()
    d['country_code'] = d.country_code.str.strip().str.upper()
    d = d.loc[d.country_code.eq('IN')].copy()
    if d.id.isna().any() or d.id.duplicated().any():
        raise ValueError('Expected non-null unique publisher IDs. Review input before counting.')
    d['date_posted'] = pd.to_datetime(d.date_posted, format='%Y-%m-%d', errors='raise').dt.strftime('%Y-%m-%d')
    if d.date_posted.isna().any():
        raise ValueError('Expected a posting date in each input row.')
    d['work_mode'] = d.workplace_types.map(work_mode)
    flag_agrees = [bool(int(r)) == ('remote' in json.loads(t or '[]')) and
                   bool(int(h)) == ('hybrid' in json.loads(t or '[]'))
                   for t, r, h in zip(d.workplace_types, d.remote, d.hybrid)]
    if not all(flag_agrees):
        raise ValueError('Source flags and work-mode tags disagree. Investigate before classifying.')
    titles = d.job_title.fillna('').map(classify)
    d['role_family'] = titles.map(lambda row: row[0])
    d['analyst_title'] = titles.map(lambda row: row[1]).astype(int)
    d['seniority'] = d.seniority.map({'junior':'Junior','mid_level':'Mid-level','senior':'Senior','staff':'Staff','c_level':'C-level'}).fillna('Not stated / other')
    for col in ['min_salary','max_salary']:
        d[col] = pd.to_numeric(d[col], errors='coerce')
    # Restrict to comparable, positive INR amounts with an explicit year period.
    # Never assume missing values are zero or back-convert USD.
    d['usable_floor'] = (d.salary_currency.eq('INR') & d.salary_period.eq('year') &
                         d.min_salary.gt(0) & (d.max_salary.isna() | d.max_salary.ge(d.min_salary))).astype(int)
    return d[['id','date_posted','work_mode','role_family','analyst_title','seniority','usable_floor','min_salary']]
