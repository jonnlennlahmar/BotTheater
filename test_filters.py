"""Tests hors ligne : python -m unittest test_filters"""
import tempfile
import unittest
from pathlib import Path

import yaml

import filters
from publisher import format_message
from state import State

KEYWORDS = filters.compile_keywords(
    yaml.safe_load((Path(__file__).parent / "sources.yaml").read_text("utf-8"))["keywords"]
)
GENERAL = {"theatre_only": False}
THEATRE = {"theatre_only": True, "min_length": 60}


class FilterTests(unittest.TestCase):
    def test_keywords_fr_en_km(self):
        for text in [
            "Nouvelle pièce de théâtre à l'Institut français",
            "THEATRE night at Meta House",
            "Come see our new play this Friday!",
            "ការសម្តែងល្ខោននៅថ្ងៃសៅរ៍នេះ",  # khmer, sans espaces entre les mots
            "Spectacle de fin d'année",
        ]:
            self.assertTrue(filters.is_relevant(text, GENERAL, KEYWORDS), text)

    def test_general_source_without_keyword_is_ignored(self):
        for text in ["Open call for audit services", "Our new playlist is out", "Display of paintings"]:
            self.assertFalse(filters.is_relevant(text, GENERAL, KEYWORDS), text)

    def test_theatre_only_source_skips_short_chatter(self):
        self.assertFalse(filters.is_relevant("ok merci 👍", THEATRE, KEYWORDS))
        self.assertTrue(filters.is_relevant("NOW SHOWING: The Last Great Ape, on tour this weekend at Aquation, 7pm", THEATRE, KEYWORDS))

    def test_same_announcement_from_two_sources(self):
        a = "🎭 HERITAGES (Sosoro) — Saturday 12 December, 7pm! https://t.me/a/1"
        b = "Heritages (SOSORO) - saturday 12 december 7PM https://facebook.com/x"
        self.assertEqual(filters.fingerprint(a), filters.fingerprint(b))
        self.assertNotEqual(filters.fingerprint(a), filters.fingerprint("Littoral, 9 June"))

    def test_find_date(self):
        self.assertEqual(filters.find_date("Le 12 décembre à 19h00"), ("12 décembre", "19h00"))
        self.assertEqual(filters.find_date("Friday Dec 18, 7pm"), ("Dec 18", "7pm"))
        self.assertEqual(filters.find_date("pas de date ici"), (None, None))


class FormatTests(unittest.TestCase):
    def test_message_escapes_html_and_has_link(self):
        item = {"text": "Tom & Jerry <live> — 12 December 7pm", "link": "https://t.me/x/5?a=1&b=2"}
        msg = format_message("The Last Stage", item, translate_to="")
        self.assertIn("Tom &amp; Jerry &lt;live&gt;", msg)
        self.assertIn('href="https://t.me/x/5?a=1&amp;b=2"', msg)
        self.assertIn("📅 12 December", msg)


class StateTests(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "state.json"
            s = State(path)
            self.assertTrue(s.is_new_source("rss:x"))
            s.mark_seen("rss:x", [{"id": "u1"}, {"id": "u2"}])
            s.telegram["telegram:abc"] = 42
            s.remember("fp1")
            s.save()
            s2 = State(path)
            self.assertFalse(s2.is_new_source("rss:x"))
            self.assertEqual([i["id"] for i in s2.unseen("rss:x", [{"id": "u2"}, {"id": "u3"}])], ["u3"])
            self.assertEqual(s2.telegram["telegram:abc"], 42)
            self.assertTrue(s2.already_published("fp1"))


if __name__ == "__main__":
    unittest.main()
