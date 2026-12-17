"""Unit tests for extract_contacts.py. Run: python3 -m unittest -v"""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skills", "hr-club-contacts", "scripts"))

import extract_contacts as ec  # noqa: E402


def cf_encode(email, key=0x42):
    return "%02x" % key + "".join("%02x" % (ord(c) ^ key) for c in email)


class TestEmailDecoding(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(ec.deobfuscate_emails("Pišite na info@nk-primjer.hr."),
                         ["info@nk-primjer.hr"])

    def test_obfuscations(self):
        cases = [
            "info[at]klub.hr",
            "info (at) klub (dot) hr",
            "info at klub dot hr",
            "info(et)klub.hr",
            "info [at] klub [točka] hr",
            "info{at}klub[.]hr",
            "info&#64;klub&#46;hr",
            "INFO@KLUB.HR",
        ]
        for c in cases:
            with self.subTest(c=c):
                self.assertEqual(ec.deobfuscate_emails(c), ["info@klub.hr"])

    def test_subdomain_and_dots(self):
        self.assertEqual(ec.deobfuscate_emails("tajnik.kluba [at] mail.t-com.hr"),
                         ["tajnik.kluba@mail.t-com.hr"])

    def test_rejects_junk(self):
        self.assertEqual(ec.deobfuscate_emails("logo@2x.png user@example.com"), [])
        self.assertEqual(ec.deobfuscate_emails("meet at the club dot"), [])

    def test_cloudflare(self):
        hexs = cf_encode("ured@savez.hr")
        self.assertEqual(ec.cf_decode(hexs), "ured@savez.hr")
        html = ('<a href="/cdn-cgi/l/email-protection#%s">[email&#160;protected]</a>'
                '<span class="__cf_email__" data-cfemail="%s"></span>' % (hexs, cf_encode("a@b.hr", 0x13)))
        found = dict(ec.emails_from_html(html))
        self.assertEqual(found.get("ured@savez.hr"), "cloudflare")
        self.assertEqual(found.get("a@b.hr"), "cloudflare")

    def test_cloudflare_bad_hex(self):
        self.assertIsNone(ec.cf_decode("zz"))

    def test_mailto_encoded(self):
        html = '<a href="mailto:info%40klub.hr?subject=Upit">pišite</a>'
        self.assertIn(("info@klub.hr", "mailto"), ec.emails_from_html(html))

    def test_js_concat(self):
        html = "<script>document.write('info' + '@' + 'udruga.hr');</script>"
        self.assertIn(("info@udruga.hr", "javascript"), ec.emails_from_html(html))

    def test_reversed(self):
        html = '<span style="unicode-bidi:bidi-override; direction: rtl;">rh.bulk@ofni</span>'
        self.assertIn(("info@klub.hr", "reversed"), ec.emails_from_html(html))


class TestPhones(unittest.TestCase):
    def test_valid(self):
        cases = {
            "091/234-5678": "+385 91 234 5678",
            "098 123 456": "+385 98 123 456",
            "+385 (0)1 234 5678": "+385 1 234 5678",
            "00385 21 123 456": "+385 21 123 456",
            "385 91 234 5678": "+385 91 234 5678",
            "+385915551234": "+385 91 555 1234",
            "01/4567-890": "+385 1 456 7890",
            "042 300 100": "+385 42 300 100",
            "(051) 212-345": "+385 51 212 345",
            "+385 (0)99 1234 567": "+385 99 123 4567",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(ec.normalize_phone(raw), expected)

    def test_rejected(self):
        for raw in [
            "12.03.2024", "01.03.2024.", "1. 3. 2024", "2023-2024",
            "12345678901",            # OIB
            "01234567890",            # OIB starting with 0
            "HR1210010051863000160",  # IBAN
            "10000", "21000",         # postal codes
            "2024", "+44 20 7946 0958",
            "38512345678",            # bare 11 digits (OIB-like)
            "061 234 567",            # unknown area code
            "091 23",                 # too short
        ]:
            with self.subTest(raw=raw):
                self.assertIsNone(ec.normalize_phone(raw))

    def test_types(self):
        self.assertEqual(ec.phone_type("+385 91 234 5678"), "mobile")
        self.assertEqual(ec.phone_type("+385 1 234 5678"), "landline")

    def test_text_extraction(self):
        text = ("Tel: 01/2345-678, mob: 091 234 5678 098 765 4321\n"
                "OIB: 12345678901, IBAN: HR1210010051863000160, "
                "osnovan 12.05.1998., 10000 Zagreb")
        found = [n for n, _ in ec.phones_from_text(text)]
        self.assertEqual(found, ["+385 1 234 5678", "+385 91 234 5678", "+385 98 765 4321"])


class TestRobotsAndHtml(unittest.TestCase):
    def test_robots(self):
        rules = ec.parse_robots("User-agent: *\nDisallow: /admin\nAllow: /admin/kontakt\n",
                                "hr-club-contacts")
        self.assertFalse(ec.robots_allows(rules, "/admin/x"))
        self.assertTrue(ec.robots_allows(rules, "/admin/kontakt"))
        self.assertTrue(ec.robots_allows(rules, "/kontakt"))

    def test_robots_disallow_all(self):
        rules = ec.parse_robots("User-agent: *\nDisallow: /\n", "hr-club-contacts")
        self.assertFalse(ec.robots_allows(rules, "/"))

    def test_scan_html(self):
        html = """<html><head><title>NK Primjer</title>
        <script>var id = "0912345678";</script></head><body>
        <a href="/kontakt">Kontakt</a> <a href="tel:+385912345678">Nazovi</a>
        <footer>info [at] nk-primjer [dot] hr | 021 123 456</footer>
        <a href="https://www.facebook.com/nkprimjer/?ref=x">FB</a></body></html>"""
        res = ec.Result("https://nk-primjer.hr")
        parser = ec.scan_html(res, "https://nk-primjer.hr", html)
        self.assertEqual(parser.title, "NK Primjer")
        self.assertIn("info@nk-primjer.hr", res.emails)
        self.assertEqual(sorted(res.phones), ["+385 21 123 456", "+385 91 234 5678"])
        self.assertEqual(res.social, ["https://www.facebook.com/nkprimjer"])

    def test_adjacent_inline_elements(self):
        html = ("<html><head><title>Klub</title></head><body>"
                "<svg><title>icon</title></svg><p><span>Tel: 01 655 6382</span><span>Email</span>"
                "<a>ured@klub.hr</a><b>Press</b></p></body></html>")
        res = ec.Result("https://klub.hr")
        parser = ec.scan_html(res, "https://klub.hr", html)
        self.assertEqual(parser.title, "Klub")
        self.assertEqual(list(res.emails), ["ured@klub.hr"])
        self.assertEqual(list(res.phones), ["+385 1 655 6382"])

    def test_email_kind(self):
        self.assertEqual(ec.email_kind("info@klub.hr"), "generic")
        self.assertEqual(ec.email_kind("nklokomotiva@nklokomotiva.hr"), "generic")
        self.assertEqual(ec.email_kind("ivo.ivic@klub.hr"), "named")

    def test_same_site(self):
        self.assertTrue(ec.same_site("https://www.klub.hr/a", "http://klub.hr"))
        self.assertFalse(ec.same_site("https://klub.hr", "https://facebook.com"))


if __name__ == "__main__":
    unittest.main()
