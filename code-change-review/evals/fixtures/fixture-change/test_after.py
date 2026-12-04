import unittest
from after import run


class RequestTests(unittest.TestCase):
    def test_value(self):
        self.assertEqual({"value": 7, "tag": "sample"}, run({"value": 7, "tag": "sample"}))


if __name__ == "__main__":
    unittest.main()
