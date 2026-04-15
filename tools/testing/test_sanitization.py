import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from filename_processor import FilenameProcessor

class TestSanitization(unittest.TestCase):
    def setUp(self):
        # Create minimal config for testing
        config = {
            "sanitize_filenames": True,
            "illegal_chars": r'[<>:"/\\|?*]',
            "noise_patterns": [
                r'\[.*?\]',
                r'\(.*?\)',
                r'_+',
                r'-+',
                r'\s+',
                r'\.+'
            ]
        }
        self.processor = FilenameProcessor(config)

    def test_sanitize_filename(self):
        cases = [
            ("My Weird_Movie__[2023](HD).mpeg", "My_Weird_Movie.mpeg"),
            ("Another-Movie---Part__2.m4v", "Another_Movie_Part_2.m4v"),
            ("Series_Vol.1_[Clean].cbr", "Series_Vol_1.cbr"),
            ("File<>with|illegal*chars.txt", "Filewithillegalchars.txt"),
            ("Multiple___underscores.txt", "Multiple_underscores.txt"),
            ("Spaces  and   tabs.txt", "Spaces_and_tabs.txt"),
        ]
        for original, expected in cases:
            with self.subTest(original=original):
                sanitized = self.processor.sanitize_filename(original)
                self.assertEqual(sanitized, expected)

if __name__ == "__main__":
    unittest.main()
