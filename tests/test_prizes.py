import unittest

from hackhunt.prizes import CASH, NON_CASH, UNKNOWN, classify, usd_value


class ClassifyTest(unittest.TestCase):
    def check(self, expected, *lines):
        for line in lines:
            with self.subTest(line=line):
                self.assertEqual(classify(line), expected)

    def test_cash(self):
        self.check(CASH,
                   "$15,000",
                   "INR 300,000 in cash prizes",
                   "₹24,000",
                   "10,000 THB",
                   "€997",
                   "$20,000 (1st $10,000; 2nd $6,000; 3rd $4,000) + MVP-to-production support for the winner",
                   "$51,750+ prize pool + $35,000 in AI compute credits",
                   "$2,000 in API credits + $1,000",
                   "up to $7,000 (cash and credits)")

    def test_stablecoins_count_as_cash(self):
        self.check(CASH, "500 USDC", "$1,500 USDT", "200,000 USDT (Judges' Pick 25,000)")

    def test_not_cash(self):
        self.check(NON_CASH,
                   "Kaggle swag (top 3)",
                   "$2,500 in AI subscriptions",
                   "Mac mini + 3 headphones + $10,000 in credits",
                   "up to $30K (hardware and credits)",
                   "$10,000 ($2,000 in Replit credits per track × 5 tracks)",
                   "~$60 at listing (44,977 $FOBO), split 50% / 30% / 20%",
                   "$1,000 in $SERV (top 10 builds at $100 each)",
                   "$20,000 in GNOT (up to $10,000 additional builder retention prizes)",
                   "1,500 PROS across top 5",
                   "3 non-cash prizes",
                   "No cash prizes",
                   "None")

    def test_not_announced(self):
        self.check(UNKNOWN, "", "To be announced", "Not yet announced", "TBA (prizes announced as sponsors join)",
                   "Not published", "Not published for the 2nd edition (1st edition awarded $400,000)",
                   "Internship + certificates (grand prizes TBA)")

    def test_usd_value(self):
        self.assertEqual(usd_value("$20,000 (1st $10,000)"), 20000)
        self.assertEqual(usd_value("$100K+ total value"), 100000)
        self.assertEqual(usd_value("US$5,003 to the first solver"), 5003)
        self.assertEqual(usd_value("200,000 USDT"), 200000)
        self.assertIsNone(usd_value("INR 300,000 in cash prizes"))
