import unittest

from careerpilot.services.job_scorer import score_job


class JobScorerTests(unittest.TestCase):
    def test_reports_weighted_dimensions_and_skill_coverage(self):
        result = score_job(
            {"title": "Principal Data Architect", "company": "Northwind", "location": "Toronto",
             "description": "Lead data architecture with Python, Spark, cloud governance."},
            {"target_titles": ["Principal Data Architect"], "required_skills": ["Python", "Spark", "SQL"]},
        )
        self.assertEqual(set(result["dimensions"]), {
            "technical_skills", "relevant_experience", "role_seniority", "domain_expertise",
            "architecture_leadership", "location_compensation",
        })
        self.assertEqual(result["missing_skills"], ["sql"])
        self.assertGreaterEqual(result["overall"], 0)
        self.assertLessEqual(result["overall"], 100)

    def test_can_flag_mandatory_skill_constraint_and_excluded_company(self):
        result = score_job(
            {"title": "Architect", "company": "Acme", "location": "Remote", "description": "Build data platforms."},
            {"required_skills": ["Python"], "enforce_required_skills": True, "excluded_companies": ["Acme"]},
        )
        self.assertEqual(len(result["hard_constraint_failures"]), 2)
        self.assertEqual(result["recommendation"], "deprioritize")


if __name__ == "__main__":
    unittest.main()
