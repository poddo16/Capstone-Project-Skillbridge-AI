
import unittest

from recommendation_engine import (
    recommend, VERIFIED, REQUIRED, COURSES
)


class TestRecommendationEngine(unittest.TestCase):

    def test_skill_gaps(self):
        result = recommend(VERIFIED, REQUIRED, COURSES)

        self.assertEqual(
            result["skill_gaps"]["AWS Cloud"], 3
        )
        self.assertEqual(
            result["skill_gaps"]["Networking"], 2
        )
        self.assertEqual(
            result["skill_gaps"]["Cybersecurity"], 1
        )

    def test_unapproved_courses_excluded(self):
        result = recommend(VERIFIED, REQUIRED, COURSES)

        course_ids = [
            course["course_id"]
            for course in result["recommendations"]
        ]

        self.assertNotIn("C105", course_ids)

    def test_recommendation_ranking(self):
        result = recommend(VERIFIED, REQUIRED, COURSES)

        recommendations = result["recommendations"]

        self.assertEqual(
            recommendations[0]["course_id"], "C104"
        )

        self.assertEqual(
            [item["rank"] for item in recommendations],
            list(range(1, len(recommendations) + 1))
        )

    def test_no_skill_gaps(self):
        verified = {
            "Networking": 5,
            "AWS Cloud": 5,
            "Cybersecurity": 5
        }

        result = recommend(verified, REQUIRED, COURSES)

        self.assertEqual(result["recommendations"], [])
        self.assertEqual(
            result["message"], "No skill gaps found."
        )


if __name__ == "__main__":
    unittest.main()
