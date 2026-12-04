import unittest
from before import run


class RequestTests(unittest.TestCase):
    def test_value(self):
        self.assertEqual({"value": 7}, run({"value": 7}))


if __name__ == "__main__":
    unittest.main()
