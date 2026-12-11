import unittest
from scripts.long_history import begin


class LongHistoryTests(unittest.TestCase):
    def test_duplicate_checksum_is_rejected(self):
        history = {'version': 1, 'uploads': {}}
        begin(history, 'checksum', 1, 2, 'Test title', lambda: None)
        with self.assertRaises(Exception):
            begin(history, 'checksum', 1, 2, 'Test title', lambda: None)

    def test_pending_upload_blocks_another_upload(self):
        history = {'version': 1, 'uploads': {}}
        begin(history, 'first', 1, 2, 'Test title', lambda: None)
        with self.assertRaises(Exception):
            begin(history, 'second', 1, 3, 'Other title', lambda: None)
