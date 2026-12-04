import unittest
from after import execute


class GroupedTests(unittest.TestCase):
    def test_grouped(self):
        self.assertEqual({"rows": [{"name": "one"}]}, execute(
            {"mode": "grouped", "field": "rows", "source": "items"},
            {"rows": {"visible": True, "columns": ["name"]}},
            {"items": [{"name": "one"}]}))


if __name__ == "__main__":
    unittest.main()
