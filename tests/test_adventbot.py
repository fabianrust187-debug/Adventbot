import datetime
import unittest
import adventbot as bot

class SafetyTests(unittest.TestCase):
    def setUp(self):
        self.day = datetime.date(2026, 12, 1)
        self.row = {"status":"allowed","url":"https://example.com/form","terms_url":"https://example.com/terms"}
        self.approval = {"explicit_permission":True,"review_date":"2026-12-01","terms_url":self.row["terms_url"],"terms_sha256":"a"*64}

    def test_calendar_window(self):
        self.assertTrue(bot.active(self.day))
        self.assertFalse(bot.active(datetime.date(2026,12,25)))
        self.assertFalse(bot.active(datetime.date(2027,12,1)))

    def test_blocked_never_approved(self):
        for status in ("blocked", "manual", "pending"):
            self.assertFalse(bot.approved(dict(self.row,status=status), self.approval,self.day))

    def test_no_local_approval(self):
        self.assertFalse(bot.approved(self.row,{},self.day))

    def test_stale_approval(self):
        self.assertFalse(bot.approved(self.row,self.approval,datetime.date(2026,12,2)))

    def test_catalog(self):
        rows = bot.validate_catalog(bot.load_json(bot.ROOT / "calendars.json"))
        self.assertGreaterEqual(len(rows),50)
        self.assertFalse(any(r["status"]=="allowed" for r in rows))

    def test_url(self):
        self.assertFalse(bot.https_url("javascript:alert(1)"))
        self.assertFalse(bot.https_url("https://user:pw@example.com"))
        self.assertTrue(bot.https_url("https://example.com"))

if __name__ == "__main__":
    unittest.main()
