"""v3.10.0: EMI compare web form — panel se hisaab + do loan tulna."""
import unittest

from dost_agent import __version__
from dost_agent.money import emi, emi_command
from dost_agent.web import PAGE, emi_action

LOAN_A = ["500000", "9", "5"]
LOAN_B = ["500000", "10", "7"]


class EmiWebFormTest(unittest.TestCase):
    def test_page_mein_form_hai(self):
        for text in ("EMI hisaab · Do loan tulna", "EMI hisaab (Loan A)",
                     "Do loan tulna karo", "/api/emi", "Loan A:", "Loan B:",
                     "financial salah nahi"):
            self.assertIn(text, PAGE)

    def test_single_emi_form_se(self):
        out = emi_action("emi", LOAN_A)
        self.assertIn("Mahina EMI: ₹10,379.18", out)
        self.assertIn("Kul dena hoga: ₹622,750.66", out)

    def test_compare_form_se(self):
        out = emi_action("compare", LOAN_A, LOAN_B)
        self.assertIn("Loan A", out)
        self.assertIn("Loan B", out)
        self.assertIn("Kul rakam mein Loan A ₹74,499.07 kam", out)

    def test_comma_wali_rakam(self):
        out = emi_action("compare", ["5,00,000", "9", "5"], LOAN_B)
        self.assertIn("₹500,000.00", out)
        self.assertIn("Loan A ₹74,499.07 kam", out)

    def test_zero_byaaj(self):
        out = emi_action("emi", ["120000", "0", "1"])
        self.assertIn("Mahina EMI: ₹10,000.00", out)

    def test_galat_value_saaf_mana(self):
        for bad in (["", "", ""], ["abc", "9", "5"], ["-5", "9", "5"],
                    ["500000", "-1", "5"], ["500000", "9", "51"],
                    ["500000", "9", "0"]):
            self.assertIn("Aise likho dost", emi_action("emi", bad))

    def test_compare_ek_loan_galat_to_mana(self):
        out = emi_action("compare", LOAN_A, ["", "", ""])
        self.assertIn("Tulna aise likho dost", out)

    def test_inf_nan_hisaab_nahi_banta(self):
        for bad in (["inf", "9", "5"], ["500000", "inf", "5"],
                    ["500000", "nan", "5"], ["500000", "9", "inf"]):
            out = emi_action("emi", bad)
            self.assertIn("Aise likho dost", out)
            self.assertNotIn("nan", out.lower().replace("financial", ""))

    def test_overflow_byaaj_crash_nahi(self):
        self.assertIn("Aise likho dost",
                      emi_action("emi", ["500000", "10000", "50"]))

    def test_ek_mahine_se_chhoti_muddat_crash_nahi(self):
        self.assertIn("Aise likho dost",
                      emi_action("emi", ["500000", "9", "0.04"]))

    def test_anjaan_action_saaf_mana(self):
        self.assertIn("nahi hai", emi_action("kuch-bhi", LOAN_A, LOAN_B))

    def test_malformed_loan_crash_nahi(self):
        self.assertIn("Aise likho dost", emi_action("emi", None))
        self.assertIn("Tulna aise likho dost",
                      emi_action("compare", ["500000", "9"], "x"))

    def test_cli_emi_waisa_hi(self):
        self.assertIn("Mahina EMI: ₹10,379.18", emi_command("500000 9 5"))
        self.assertIn("Aise likho dost", emi("500000", "inf", "5"))

    def test_version(self):
        self.assertEqual(__version__, "3.10.0")


if __name__ == "__main__":
    unittest.main()
