# Remote tech jobs in India

While looking for a junior data analyst role in India, I wanted to know where remote roles actually showed up and whether the listings gave me enough information to check my ₹4 LPA target. This dashboard is a way to test those questions on a published sample. It is not a job search engine or a live list of openings.

[Open the live dashboard](https://adxtya-job-market-analysis.vercel.app/) · [Dashboard source and charts](dashboard/) · [Query outputs (JSON)](dashboard/analysis.json) · [SQL queries](sql/)

## Product thinking

Before spending time on applications, I wanted to know whether explicitly remote tech postings included the kind of junior analyst role I was looking for. The point was to make a better search decision, not to build another list of jobs.

I counted work modes first, then looked at tech role titles and seniority. I checked how often the data gave an annual INR minimum that I could compare with my ₹4 LPA target. Keeping missing labels visible made the limits of each answer easier to see.

I left out skill rankings, salary estimates for junior analysts, and national hiring trends. The sample has no job descriptions and too few remote analyst matches to support those claims.

I'd test whether I missed relevant roles by hand-checking a random set of matched and unmatched titles. If I found many missed analyst titles, inconsistent remote labels, or very different counts in a comparable snapshot, I'd revisit the rules and narrow what I claim.

## Data

**TheirStack (2026), India Job Postings Dataset 2026.** [Published dataset](https://huggingface.co/datasets/theirstack/india-job-postings-dataset) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) on TheirStack's selection and compilation. TheirStack says the original postings' text belongs to the employers. This repository includes derived aggregate counts, not the raw file or individual listings. It downloads an existing published Parquet file; it does not scrape LinkedIn, Naukri or any other job board. The publisher explicitly excludes LinkedIn and Indeed postings from this sample. The release does not provide per-row source URLs.

The sample contains **5,000 India postings** dated **7 Nov 2026 to 7 Dec 2026**. The title rules matched **614 tech postings**, including **55 marked remote-only** ([sample count query](sql/00_snapshot.sql)). The country is the publisher's main country code, not proof a listing accepts applicants from every place in India.

## Method

- Pandas checks the pinned file, selects primary country `IN`, checks for unique publisher IDs, validates dates and keeps the publisher's work-mode tags. `remote` plus `hybrid` and unstated modes stay distinct. The pipeline fails on duplicate IDs rather than picking a row arbitrarily.
- Ordered, case-insensitive title patterns assign one tech family. The first match wins; recruiter and selected commercial titles are excluded. Unmatched titles are unclassified, not necessarily non-tech. The analyst cut matches explicit Data Analyst, BI Analyst, Business Intelligence Analyst, Reporting Analyst or Analytics Analyst title phrases. A generic Business Analyst title does not count.
- SQLite uses conditional counts, grouped denominators and window functions. It compares the supplied seniority labels rather than inferring years of experience. The pay check uses a positive minimum with explicit annual INR and skips inverted ranges. Unknowns stay unknown; there is no currency conversion or pay imputation.
- Python renders the chart labels, written findings and JSON from those same query outputs. Every dashboard chart exposes its SQL. The ₹4 LPA threshold is an input to the pay query, not a number estimated from the sample.

## Findings

**1. How often were tech postings remote-only?** ([SQL](sql/01_work_modes.sql))

Of 614 title-matched tech postings, 55 (9.0%) were marked remote-only and 442 (72.0%) on-site only. The 2 also marked hybrid and the 19 with no work mode stayed separate. This is the share in the sample, not the remote share of Indian tech hiring.

**2. Which tech roles appeared in the remote-only group?** ([SQL](sql/02_role_families.sql))

Enterprise platforms led the title-based count (17 of 55), followed by cloud / it / security (15) and software development (13). Data / AI includes engineering, analyst and other titles, so its count is not an analyst-job count. The chart shows the mix of this group, not the probability of finding a remote job in each field.

**3. How did seniority differ by work mode?** ([SQL](sql/03_seniority.sql))

Mid-level was the largest remote-only group (29 of 55, 52.7%). The publisher tagged 43.6% of remote-only tech postings Senior, compared with 34.8% on-site. No remote-only tech posting was tagged Junior, versus 11 on-site. These are publisher labels, not verified experience requirements.

**4. What did the sample show for analyst titles?** ([SQL](sql/04_analyst_titles.sql))

The narrow analyst-title filter found 13 postings, 2 marked remote-only. Neither remote-only result was tagged Junior. The sample is too small to rank analyst skills, estimate analyst pay, or conclude that junior remote analyst roles do not exist.

**5. Could a ₹4 LPA minimum be verified from the data?** ([SQL](sql/05_pay_visibility.sql))

45 of 55 remote-only tech postings (81.8%) did not have a usable annual INR minimum. Of the 10 that did, 9 met the ₹4 lakh minimum and 1 fell below it. This is a coverage check across tech roles, not a pay estimate for junior analysts; a stated minimum is not a guaranteed offer or CTC.

## Limitations and next steps

This is one snapshot and the public sample has no documented sampling weights. The counts cannot establish national market share, hiring volume, a trend, how many distinct vacancies employers meant to fill or whether those jobs are still open. Title regexes miss some tech roles and can misclassify others. The publisher's work-mode, seniority and salary values are not independently verified against original postings. Hybrid does not tell you the number of office days. Missing salary may not be random, and annual pay in a posting is not necessarily total CTC. The file omits description text, so it cannot answer which tools or skills employers want.

Next I would label a random subset of titles by hand, including unmatched titles, and compare it with the rules. I'd then look for more licensed postings or repeat snapshots that provide explicit eligibility and comparable salary fields. I'd check coverage and deduplicate before making claims over time or narrowing the analysis to junior analyst jobs.

## Reproduce it

Requires Python 3.10+ and SQLite 3.30+ (via Python's `sqlite3`). No API keys or Node install.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python analysis/build.py
python -m http.server 8000 --directory dashboard
```

Open `http://localhost:8000`. The build downloads the exact source revision and validates its SHA-256. For an offline build, manually download the [pinned Parquet file](https://huggingface.co/datasets/theirstack/india-job-postings-dataset/resolve/38f61734728b6c5d3e6b2ccc28c97322ed5dce2a/data/train.parquet), save it as `data/source.parquet`, and run `python analysis/build.py --offline`. The raw file is gitignored. Run `python -m unittest discover -s analysis` for checks on title matching, work modes, salary rules and cohort counts.

## How to talk about it in an interview

1. **Why didn't you scrape live job boards?** I used a published release with a clear licence and pinned the source revision and checksum so someone else can run the same analysis. That makes the result easier to reproduce, but I traded away live job links and full descriptions.
2. **How did you decide what counted as remote tech?** I kept remote-only distinct from hybrid and mixed tags, then used explicit title patterns to define tech and analyst cohorts. The definitions are visible in the code. I would validate the patterns with manual labels before using their counts to make a wider claim.
3. **What did you learn about remote junior analyst pay?** This dataset can't answer that. The analyst sample is tiny and the remote matches were not tagged Junior. The salary chart shows how often a comparable annual INR minimum is available across remote tech roles, not what a junior analyst can expect to earn.
