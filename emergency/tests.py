from django.test import SimpleTestCase

from .utils import calculate_priority, completion_hours


class PriorityRulesTests(SimpleTestCase):
    def test_critical_sub_issue(self):
        priority = calculate_priority("Water", "Water pipeline burst", "water is flooding")
        self.assertEqual(priority, "Critical")
        self.assertEqual(completion_hours(priority), 3)

    def test_raise_by_one_tier_for_keyword(self):
        priority = calculate_priority("Road", "Minor pothole", "accident at the site")
        self.assertEqual(priority, "High")

    def test_low_cosmetic_issue(self):
        priority = calculate_priority("Road", "Road damage", "small cosmetic scratch")
        self.assertEqual(priority, "Low")
