"""v3.11.0: currency web card — live rate + briefing jodi panel se."""
import json
import tempfile
import unittest
from pathlib import Path

from dost_agent import __version__
from dost_agent.money import (currency_pair_status, get_currency_pair,
                              set_currency_pair)
from dost_agent.web import PAGE, currency_action


def fake_fetch(url):
    assert url.endswith("/USD")
    return {"result": "success", "rates": {"INR": 83.5},
            "time_last_update_utc": "Wed, 30 Dec 2026 00:00:01 +0000"}


def dead_fetch(url):
    raise OSError("net band")


class CurrencyWebCardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_page_mein_card_hai(self):
        for text in ("Currency live rate · Briefing jodi", "Live rate badlo",
                     "Briefing jodi lagao", "Ulta karo", "Jodi band karo",
                     "/api/currency", "banaya rate kabhi nahi"):
            self.assertIn(text, PAGE)

    def test_convert_live_rate_date_ke_saath(self):
        out = currency_action(self.ws, "convert", "100", "usd", "inr",
                              fetch=fake_fetch)
        self.assertIn("$100.00 USD = ₹8,350.00 INR", out)
        self.assertIn("rate ki date", out)

    def test_convert_comma_rakam(self):
        out = currency_action(self.ws, "convert", "1,000", "USD", "INR",
                              fetch=fake_fetch)
        self.assertIn("₹83,500.00 INR", out)

    def test_convert_net_band_saaf_mana(self):
        out = currency_action(self.ws, "convert", "100", "usd", "inr",
                              fetch=dead_fetch)
        self.assertIn("Live rate la nahi paya", out)
        self.assertIn("Banaya hua rate nahi", out)

    def test_convert_galat_rakam_ya_code(self):
        for amount, src, dst in (("", "usd", "inr"), ("-5", "usd", "inr"),
                                 ("inf", "usd", "inr"), ("100", "", "inr"),
                                 ("100", "usd", "!!")):
            out = currency_action(self.ws, "convert", amount, src, dst,
                                  fetch=fake_fetch)
            self.assertIn("Aise likho dost", out)

    def test_set_jodi_save_hoti_hai(self):
        out = currency_action(self.ws, "set", "", "usd", "inr")
        self.assertIn("USD → INR", out)
        self.assertEqual(get_currency_pair(self.ws), ["USD", "INR"])
        saved = json.loads((self.ws / "settings.json").read_text())
        self.assertEqual(saved["currency_pair"], ["USD", "INR"])

    def test_set_hinglish_naam_bhi_chalta_hai(self):
        currency_action(self.ws, "set", "", "dollar", "rupaye")
        self.assertEqual(get_currency_pair(self.ws), ["USD", "INR"])

    def test_set_galat_jodi_kuch_save_nahi(self):
        currency_action(self.ws, "set", "", "usd", "inr")
        for src, dst in (("usd", "usd"), ("", "inr"), ("!!", "inr")):
            out = currency_action(self.ws, "set", "", src, dst)
            self.assertIn("Pasandeeda jodi aise lagao", out)
            self.assertEqual(get_currency_pair(self.ws), ["USD", "INR"])

    def test_swap_jodi_ulti_ho_jati_hai(self):
        currency_action(self.ws, "set", "", "usd", "inr")
        out = currency_action(self.ws, "swap", "", "USD", "INR")
        self.assertIn("INR → USD", out)
        self.assertEqual(get_currency_pair(self.ws), ["INR", "USD"])

    def test_band_jodi_hat_jati_hai(self):
        currency_action(self.ws, "set", "", "usd", "inr")
        out = currency_action(self.ws, "band")
        self.assertIn("hata di", out)
        self.assertEqual(get_currency_pair(self.ws), [])

    def test_status_bina_network(self):
        self.assertIn("nahi lagi hai", currency_pair_status(self.ws))
        currency_action(self.ws, "set", "", "eur", "inr")
        out = currency_action(self.ws, "status")
        self.assertIn("EUR → INR", out)

    def test_corrupt_settings_crash_nahi(self):
        (self.ws / "settings.json").write_text("{galat json")
        self.assertEqual(get_currency_pair(self.ws), [])
        self.assertIn("nahi lagi hai", currency_pair_status(self.ws))
        (self.ws / "settings.json").write_text(
            json.dumps({"currency_pair": ["usd", "usd"]}))
        self.assertEqual(get_currency_pair(self.ws), [])

    def test_anjaan_action_saaf_mana(self):
        self.assertIn("nahi hai", currency_action(self.ws, "kuch-bhi"))
        self.assertEqual(get_currency_pair(self.ws), [])

    def test_cli_set_waisa_hi(self):
        self.assertIn("USD → INR", set_currency_pair(self.ws, "usd inr"))
        self.assertEqual(get_currency_pair(self.ws), ["USD", "INR"])

    def test_version(self):
        self.assertEqual(__version__, "3.14.0")


if __name__ == "__main__":
    unittest.main()
