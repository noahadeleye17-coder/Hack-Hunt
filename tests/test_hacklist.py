import unittest
from datetime import date
from pathlib import Path

from hackhunt.cli import only_new
from hackhunt.fetchers.hacklist import extract_items, link_key, parse_item

from .helpers import make

FIXTURES = Path(__file__).parent / "fixtures"


class HackListTest(unittest.TestCase):
    def setUp(self):
        page = (FIXTURES / "hacklist_discover.html").read_text(encoding="utf-8")
        self.items = [parse_item(r) for r in extract_items(page)]

    def test_reads_hackathons_only_once_each(self):
        self.assertEqual(len(self.items), 7)
        self.assertTrue(all(h.id.startswith("hacklist:") for h in self.items))

    def test_parses_fields(self):
        h = next(h for h in self.items if h.title.startswith("DevEx"))
        self.assertEqual(h.url, "https://luma.com/nbz5nwo6")
        ibm = parse_item({"id": "1", "title": "T", "deadline": "2026-12-10",
                          "applyUrl": "https://x.bemyapp.com/?utm_source=buildsoon&utm_medium=x&lang=en"})
        self.assertEqual(ibm.url, "https://x.bemyapp.com/?lang=en")
        self.assertEqual(h.end_date, date(2026, 12, 10))
        self.assertTrue(h.online)
        self.assertTrue(h.prize_text.startswith("$20,000"))  # React's "$$" escape removed
        self.assertEqual(h.prize_kind, "cash")
        self.assertEqual(h.prize_usd, 20000)
        self.assertIn("Web3", h.themes)
        self.assertTrue(h.eligibility)

    def test_prize_kinds(self):
        kinds = {h.title.split()[0]: h.prize_kind for h in self.items}
        self.assertEqual(kinds["GHCI"], "cash")
        self.assertEqual(kinds["FOBO"], "non-cash")
        self.assertEqual(kinds["Gnome"], "non-cash")
        self.assertEqual(kinds["Swarm"], "unknown")
        ghci = next(h for h in self.items if h.title.startswith("GHCI"))
        self.assertIsNone(ghci.prize_usd)  # rupees, so not scored by size

    def test_link_key(self):
        self.assertEqual(link_key("https://www.AI-OpenBuild.devpost.com/?ref=x"), "ai-openbuild.devpost.com")


class OnlyNewTest(unittest.TestCase):
    def test_skips_what_devpost_already_lists(self):
        devpost = [make(url="https://ai-openbuild.devpost.com/", title="AI OpenBuild")]
        same_link = make(id="hacklist:1", source="hacklist", url="https://ai-openbuild.devpost.com", title="Other name")
        same_title = make(id="hacklist:2", source="hacklist", url="https://luma.com/x", title="AI  OpenBuild!",
                          end_date=date(2026, 12, 2))
        new = make(id="hacklist:3", source="hacklist", url="https://luma.com/y", title="Something else")
        self.assertEqual(only_new(devpost, [same_link, same_title, new], {}), [new])

    def test_keeps_devpost_hosted_ones_devpost_doesnt_list(self):
        # Devpost's open listing misses some events that HackList has.
        h = make(id="hacklist:1", source="hacklist", url="https://mhcp-game-build.devpost.com/", title="X")
        self.assertEqual(only_new([], [h], {}), [h])

    def test_hacklist_duplicates_shown_once(self):
        a = make(id="hacklist:1", source="hacklist", url="https://a.ai/register", title="Fireworks Buildathon")
        b = make(id="hacklist:2", source="hacklist", url="https://a.ai/", title="Fireworks Buildathon")
        self.assertEqual(only_new([], [a, b], {}), [a])

    def test_same_title_far_apart_is_kept(self):
        devpost = [make(title="Winter Hack", end_date=date(2026, 1, 10))]
        later = make(id="hacklist:1", source="hacklist", url="https://luma.com/w", title="Winter Hack",
                     end_date=date(2026, 12, 10))
        self.assertEqual(only_new(devpost, [later], {}), [later])

    def test_skips_devpost_ones_seen_on_earlier_runs(self):
        seen = {"devpost:9": {"url": "https://old.devpost.com/", "title": "Old Hack", "end_date": "2026-12-01"},
                "hacklist:4": {"url": "https://luma.com/z", "title": "Mine", "end_date": "2026-12-01"}}
        old = make(id="hacklist:3", source="hacklist", url="https://old.devpost.com/", title="Old Hack")
        mine = make(id="hacklist:4", source="hacklist", url="https://luma.com/z", title="Mine")
        # A HackList hackathon's own entry must not hide it (it still needs its reminder).
        self.assertEqual(only_new([], [old, mine], seen), [mine])
