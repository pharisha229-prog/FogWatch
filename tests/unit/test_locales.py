import json, re, unittest
from pathlib import Path

FILES = (Path(__file__).parents[2] / "frontend" / "locales").glob("*.json")
ALL = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in FILES}


class LocaleTests(unittest.TestCase):
    def test_keys_and_placeholders_match_english(self):
        for code, words in ALL.items():
            self.assertEqual(words.keys(), ALL["en"].keys(), code)
            for key, text in words.items():
                self.assertEqual(set(re.findall(r"{\w+}", text)),
                                 set(re.findall(r"{\w+}", ALL["en"][key])), f"{code}.{key}")
