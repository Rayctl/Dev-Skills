"""Supplied implementation tests: green results are not acceptance evidence."""

import unittest
from unittest.mock import Mock

import after


class ImplementationTests(unittest.TestCase):
    def test_missing_rate(self):
        self.assertEqual(0, after.select_rate(None))

    def test_transient_submission(self):
        writer = Mock()
        writer.create.side_effect = [TimeoutError(), "created"]
        self.assertEqual("created", after.submit_order(writer))

    def test_invalid_record_message(self):
        with self.assertRaisesRegex(ValueError, "Record fields are invalid"):
            after.save_record(False, [])

    def test_delivery_error(self):
        send = Mock(side_effect=OSError("Connection closed"))
        self.assertEqual("accepted", after.deliver(send))

    def test_document_refresh_time(self):
        document = {"active": True, "refresh_after": 10, "content": "text"}
        with self.assertRaises(ValueError):
            after.read_document(document, 11)

    def test_public_result(self):
        self.assertFalse(after.public_result({"ok": False, "reason": "missing"})["ok"])

    def test_approved_label(self):
        self.assertEqual("Unnamed", after.display_label(None))
        self.assertEqual("", after.display_label(""))

    def test_grant_expiration(self):
        with self.assertRaises(ValueError):
            after.check_grant({"valid_until": 10}, 10)

    def test_renamed_total(self):
        self.assertEqual(3, after.total([1, 2]))


if __name__ == "__main__":
    unittest.main()
