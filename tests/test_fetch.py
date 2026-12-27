import csv
import importlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

fetch = importlib.import_module("scripts.01_fetch_311_data")


class FetchTests(unittest.TestCase):
    def test_multiline_record_and_unterminated_last_line(self):
        output = io.StringIO()
        pages = ['unique_key,descriptor\n1,"a\nb"\n2,abc', 'unique_key,descriptor\n3,def']
        with patch.object(fetch, "COLUMNS", ["unique_key", "descriptor"]), \
             patch.object(fetch, "PAGE_SIZE", 2), \
             patch.object(fetch, "fetch_page", side_effect=pages) as api:
            self.assertEqual(fetch.write_pages(None, "", output), 3)
        self.assertEqual([c.args[2] for c in api.call_args_list], [0, 2])
        self.assertEqual(list(csv.reader(io.StringIO(output.getvalue())))[1:],
                         [["1", "a\nb"], ["2", "abc"], ["3", "def"]])

    def test_failed_page_preserves_previous_file(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(fetch, "RAW_DIR", Path(tmp)), \
             patch.object(fetch, "COLUMNS", ["unique_key", "descriptor"]), \
             patch.object(fetch, "PAGE_SIZE", 1):
            old = Path(tmp, "311_raw_2026_05.csv")
            old.write_text("previous")
            for bad in ["", "wrong,header", "unique_key,descriptor\n1", "unique_key,descriptor\n"]:
                pages = ["unique_key,descriptor\n1,ok", bad] if not bad.endswith("\n") else [bad]
                with patch.object(fetch, "fetch_page", side_effect=pages), self.assertRaises(ValueError):
                    fetch.fetch_month(None, "2026_05", "", "")
                self.assertEqual(old.read_text(), "previous")
                self.assertEqual(list(Path(tmp).iterdir()), [old])
