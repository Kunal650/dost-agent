"""v1.9 tests: countdown, convert, umar/din, budget, wazan/BMI. Sab offline."""
from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from dost_agent import __version__
from dost_agent.backup import export_backup, import_backup
from dost_agent.briefing import briefing
from dost_agent.calc import convert_command
from dost_agent.countdown import (
    countdown_briefing_line,
    countdown_command,
    din_command,
    umar_command,
)
from dost_agent.expenses import (
    add_expense,
    budget_briefing_line,
    budget_command,
    kharcha_command,
)
from dost_agent.health import bmi, bmi_command, wazan_command, wazan_report
from dost_agent.intents import route_intent
from dost_agent.tools import ToolBox
from dost_agent.web import PAGE

NOW = datetime(2026, 12, 21, 21, 0)


class CountdownTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_list_today_tomorrow_past(self):
        out = countdown_command(
            self.ws, "add 2026-12-22 Product Hunt launch", NOW)
        self.assertIn("kal hai", out)
        countdown_command(self.ws, "add 2026-12-21 Aaj wala kaam", NOW)
        countdown_command(self.ws, "add 2026-12-18 Purana kaam", NOW)
        countdown_command(self.ws, "add 2027-03-14 Astra deadline", NOW)
        listing = countdown_command(self.ws, "", NOW)
        self.assertIn("aaj hai", listing)
        self.assertIn("3 din pehle ho gaya", listing)
        self.assertIn("83 din baaki", listing)
        # Tareekh kram: purana pehle, deadline aakhir mein.
        self.assertLess(listing.index("Purana"), listing.index("Astra"))

    def test_briefing_nearest_upcoming(self):
        countdown_command(self.ws, "add 2026-12-18 Purana", NOW)
        self.assertEqual("", countdown_briefing_line(self.ws, NOW))
        countdown_command(self.ws, "add 2027-03-14 Astra deadline", NOW)
        countdown_command(self.ws, "add 2026-12-22 Product Hunt launch", NOW)
        line = countdown_briefing_line(self.ws, NOW)
        self.assertIn("Product Hunt launch", line)
        self.assertIn("kal hai", line)
        self.assertIn("Countdown:", briefing(self.ws, NOW))

    def test_hatao_number_naam_ambiguous(self):
        countdown_command(self.ws, "add 2026-12-22 Video launch", NOW)
        countdown_command(self.ws, "add 2026-12-25 Video part 2", NOW)
        self.assertIn("2 countdown mile",
                      countdown_command(self.ws, "hatao Video", NOW))
        self.assertIn("hata diya",
                      countdown_command(self.ws, "hatao 1", NOW))
        self.assertIn("hata diya",
                      countdown_command(self.ws, "hatao part 2", NOW))
        self.assertIn("koi countdown nahi",
                      countdown_command(self.ws, "", NOW))
        self.assertIn("nahi mila",
                      countdown_command(self.ws, "hatao 9", NOW))

    def test_invalid_duplicate_empty(self):
        self.assertIn("koi countdown nahi", countdown_command(self.ws, "", NOW))
        self.assertIn("Tareekh samajh nahi",
                      countdown_command(self.ws, "add 2026-02-30 Galat", NOW))
        self.assertIn("Aise likho", countdown_command(self.ws, "add", NOW))
        countdown_command(self.ws, "add 2026-12-22 Launch", NOW)
        self.assertIn("pehle se hai",
                      countdown_command(self.ws, "add 2026-12-22 launch", NOW))


class ConvertTests(unittest.TestCase):
    def test_convert_common_units(self):
        self.assertIn("3.106856 mile", convert_command("5 km mile"))
        self.assertIn("3.106856 mile", convert_command("5 km to mile"))
        self.assertIn("154.323584 pound", convert_command("70 kg pound"))
        self.assertIn("98.6°F", convert_command("37 celsius fahrenheit"))
        self.assertIn("0.528344 gallon", convert_command("2 litre gallon"))
        self.assertIn("30.48 cm", convert_command("12 inch cm"))
        self.assertIn("0.404686 hectare", convert_command("1 acre hectare"))
        self.assertIn("-40°F", convert_command("-40 celsius fahrenheit"))

    def test_convert_hindi_names(self):
        self.assertIn("मील", convert_command("5 किलोमीटर मील"))
        self.assertIn("पाउंड", convert_command("70 किलो पाउंड"))
        self.assertIn("212", convert_command("100 सेल्सियस फारेनहाइट"))

    def test_convert_errors_never_invent(self):
        self.assertIn("nahi badal sakta", convert_command("5 km kg"))
        self.assertIn("nahi pehchana", convert_command("5 xyz mile"))
        self.assertIn("nahi pehchana", convert_command("5 km xyz"))
        self.assertIn("/currency", convert_command("100 usd inr"))
        self.assertIn("Aise likho", convert_command(""))
        self.assertIn("Aise likho", convert_command("bahut door"))


class TareekhTests(unittest.TestCase):
    def test_umar_years_months_days(self):
        out = umar_command("2005-08-15", NOW)
        self.assertIn("21 saal 4 mahine 6 din", out)
        self.assertIn("Agla janamdin 15 Aug 2027", out)
        # Janamdin aaj ho to wahi bole.
        out = umar_command("2000-12-21", NOW)
        self.assertIn("26 saal 0 mahine 0 din", out)
        self.assertIn("Aaj hi janamdin", out)
        # Mahina udhaar wala hisaab (31 Jan -> 1 Mar).
        out = umar_command("2000-01-31", datetime(2026, 3, 1))
        self.assertIn("26 saal 1 mahine 1 din", out)

    def test_umar_invalid_future(self):
        self.assertIn("aage ki hai", umar_command("2027-01-01", NOW))
        self.assertIn("aise likho", umar_command("15-08-2005", NOW))
        self.assertIn("aise likho", umar_command("2005-02-30", NOW))
        self.assertIn("aise likho", umar_command("", NOW))

    def test_din_between_dates(self):
        out = din_command("2026-12-21 2027-03-14", NOW)
        self.assertIn("83 din hain", out)
        self.assertIn("11 hafte 6 din", out)
        self.assertIn("antar 83 din",
                      din_command("2027-03-14 2026-12-21", NOW))
        self.assertIn("0 din", din_command("2026-12-21 2026-12-21", NOW))
        self.assertIn("Do tareekhein", din_command("2026-12-21", NOW))
        self.assertIn("samajh nahi", din_command("2026-13-01 2027-01-01", NOW))


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_budget_set_show_remaining(self):
        self.assertIn("koi budget set nahi", budget_command(self.ws, "", NOW))
        self.assertIn("₹10000", budget_command(self.ws, "10000", NOW))
        add_expense(self.ws, "2500 chai-pani", NOW)
        out = budget_command(self.ws, "", NOW)
        self.assertIn("₹2500 / ₹10000 (25%)", out)
        self.assertIn("₹7500 bacha", out)
        self.assertEqual("", budget_briefing_line(self.ws, NOW))

    def test_budget_warning_80_and_over_briefing(self):
        budget_command(self.ws, "10000", NOW)
        add_expense(self.ws, "8500 kiraya", NOW)
        self.assertIn("Chetaavni", budget_briefing_line(self.ws, NOW))
        self.assertIn("budget ka 85%", briefing(self.ws, NOW))
        add_expense(self.ws, "2000 aur kharcha", NOW)
        out = budget_command(self.ws, "", NOW)
        self.assertIn("Budget khatam", out)
        self.assertIn("₹500 zyada", out)
        self.assertIn("🚨", budget_briefing_line(self.ws, NOW))

    def test_budget_shared_with_kharcha_and_band(self):
        # /budget aur /kharcha budget ek hi budget hai.
        budget_command(self.ws, "5000", NOW)
        self.assertIn("₹5000", kharcha_command(self.ws, "budget", NOW))
        kharcha_command(self.ws, "budget 6000", NOW)
        self.assertIn("₹6000", budget_command(self.ws, "", NOW))
        self.assertIn("hata diya", budget_command(self.ws, "band", NOW))
        self.assertIn("samajh nahi", budget_command(self.ws, "abc", NOW))


class WazanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_wazan_log_report_change(self):
        self.assertIn("likha hi nahi", wazan_report(self.ws, NOW))
        self.assertIn("70 kg", wazan_command(self.ws, "70", NOW))
        out = wazan_command(self.ws, "69.5", NOW + timedelta(days=7))
        self.assertIn("-0.5 kg", out)
        report = wazan_command(self.ws, "report", NOW)
        self.assertIn("Sabse taaza: 69.5 kg", report)
        self.assertIn("kul badlav: -0.5 kg", report)
        self.assertIn("doctor ki salah nahi", report)

    def test_wazan_invalid(self):
        self.assertIn("10 se 400", wazan_command(self.ws, "700", NOW))
        self.assertIn("10 se 400", wazan_command(self.ws, "bahut", NOW))
        self.assertIn("likha hi nahi", wazan_report(self.ws, NOW))

    def test_bmi_categories_and_note(self):
        out = bmi(70, 175)
        self.assertIn("BMI 22.9", out)
        self.assertIn("aam range (normal)", out)
        self.assertIn("sirf hisaab hai, doctor ki salah nahi", out)
        self.assertIn("underweight", bmi(45, 175))
        self.assertIn("overweight", bmi(85, 175))
        self.assertIn("obese", bmi(100, 175))
        self.assertIn("aise likho", bmi(70, 20))
        self.assertIn("aise likho", bmi("abc", 175))

    def test_bmi_command_metre_and_last_wazan(self):
        self.assertIn("BMI 22.9", bmi_command(self.ws, "70 1.75", NOW))
        self.assertIn("aise likho", bmi_command(self.ws, "175", NOW))
        wazan_command(self.ws, "70", NOW)
        out = bmi_command(self.ws, "175", NOW)
        self.assertIn("aakhri entry se liya", out)
        self.assertIn("BMI 22.9", out)


class WiringTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_backup_roundtrip_countdown_wazan_budget(self):
        countdown_command(self.ws, "add 2026-12-22 Product Hunt launch", NOW)
        wazan_command(self.ws, "70", NOW)
        budget_command(self.ws, "10000", NOW)
        memory = self.ws / "MEMORY.md"
        memory.write_text("yaad", encoding="utf-8")
        export_backup(self.ws, memory)
        zip_path = next((self.ws / "backups").glob("*.zip"))
        import zipfile
        with zipfile.ZipFile(zip_path) as zf:
            names = zf.namelist()
        for name in ("countdown.json", "wazan.json", "expenses.json"):
            self.assertIn(name, names)
        for name in ("countdown.json", "wazan.json", "expenses.json"):
            (self.ws / name).unlink()
        import_backup(self.ws, memory, f"backups/{zip_path.name}")
        self.assertIn("Product Hunt", countdown_command(self.ws, "", NOW))
        self.assertIn("70 kg", wazan_report(self.ws, NOW))
        self.assertIn("₹10000", budget_command(self.ws, "", NOW))

    def test_intents_and_tools(self):
        self.assertIn("Product Hunt launch", route_intent(
            self.ws, "countdown jodo 2026-12-22 Product Hunt launch"))
        self.assertIn("Countdown list", route_intent(self.ws, "countdown dikhao"))
        self.assertIn("mile", route_intent(self.ws, "convert 5 km mile"))
        self.assertIn("Umar", route_intent(self.ws, "meri umar 2005-08-15"))
        self.assertIn("₹10000", route_intent(self.ws, "budget 10000 lagao"))
        self.assertIn("Wazan", route_intent(self.ws, "wazan 70 kilo"))
        self.assertIn("BMI", route_intent(self.ws, "bmi 70 175"))
        # Normal chat command nahi banti.
        self.assertIsNone(route_intent(
            self.ws, "budget banana hai paise bachana hai"))
        self.assertIsNone(route_intent(self.ws, "wazan bahut badh gaya hai"))
        box = ToolBox(self.ws, self.ws / "MEMORY.md")
        self.assertIn("Countdown", box.run(
            "countdown_add", {"date": "2026-12-25", "name": "Video"}))
        self.assertIn("mile", box.run("unit_convert", {"text": "5 km mile"}))
        self.assertIn("83 din", box.run(
            "days_between", {"from": "2026-12-21", "to": "2027-03-14"}))
        self.assertIn("BMI", box.run(
            "bmi_calc", {"kg": 70, "height_cm": 175}))

    def test_web_card_and_version(self):
        self.assertIn("Countdown · ⚖️ Wazan", PAGE)
        self.assertIn("/convert 5 km mile", PAGE)
        self.assertEqual(__version__, "3.10.0")


if __name__ == "__main__":
    unittest.main()
