import unittest

import pandas as pd

from build import run_sql, verify
from clean import classify, clean, work_mode


class AnalysisTest(unittest.TestCase):
    def test_roles(self):
        self.assertEqual(classify('Senior BI Analyst'), ('Data / AI', True))
        self.assertEqual(classify('IT Business Analyst'), ('Unclassified', False))
        self.assertEqual(classify('Salesforce IT Recruiter'), ('Unclassified', False))
        self.assertEqual(classify('QA Automation Engineer - AI/ML'), ('QA / test', False))

    def test_modes(self):
        self.assertEqual(work_mode('["hybrid","remote"]'), 'Remote + hybrid')
        self.assertEqual(work_mode('[]'), 'Not stated')
        self.assertEqual(work_mode('["remote"]'), 'Remote only')
        self.assertEqual(work_mode('["hybrid"]'), 'Hybrid only')

    def test_sql_uses_cohort_and_salary_rules(self):
        base = dict(id=1, job_title='Data Analyst', date_posted='2026-11-07',
                    country_code='IN', workplace_types='["remote"]', remote=1, hybrid=0,
                    seniority='junior', salary_currency='INR', salary_period='year',
                    min_salary=400000, max_salary=550000)
        frames = [base, dict(base,id=2,min_salary=399999), dict(base,id=3,salary_period='month'),
                  dict(base,id=4,salary_currency='USD'), dict(base,id=5,max_salary=350000),
                  dict(base,id=6,job_title='Unlabelled role'), dict(base,id=7,country_code='US'),
                  dict(base,id=8,workplace_types='["remote","hybrid"]',hybrid=1),
                  dict(base,id=9,workplace_types='["on_site"]',remote=0),
                  dict(base,id=10,min_salary=None)]
        frame = clean(pd.DataFrame(frames))
        result = run_sql(frame)
        verify(frame, result)
        self.assertEqual(result['00_snapshot'][0]['remote_tech_n'], 6)
        buckets = {r['label']:r['n'] for r in result['05_pay_visibility']}
        self.assertEqual(buckets, {'At or above target':1, 'Below target':1, 'No usable annual INR minimum':4})
        with self.assertRaisesRegex(ValueError, 'unique publisher IDs'):
            clean(pd.DataFrame([base,base]))


if __name__ == '__main__':
    unittest.main()
