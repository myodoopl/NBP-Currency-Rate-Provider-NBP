# Copyright 2020-2026 myOdoo.pl (https://myodoo.pl)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
import re
from datetime import date, timedelta
from unittest import mock

from odoo.exceptions import UserError
from odoo.tests.common import SavepointCase, tagged

REQUESTS_GET = (
    "odoo.addons.currency_rate_update_provider_nbp.models."
    "res_currency_rate_provider_NBP.requests.get"
)
HOLIDAYS = {date(2026, 1, 1), date(2026, 1, 6), date(2026, 11, 11)}
URL_RE = re.compile(r"/tables/([ABC])/(\d{4}-\d{2}-\d{2})/(\d{4}-\d{2}-\d{2})")


def _day(text):
    return date(*[int(part) for part in text.split("-")])


def table_published(table, day):
    """Table A: every working day; table B: Wednesdays (synthetic calendar)."""
    if day.weekday() > 4 or day in HOLIDAYS:
        return False
    return table == "A" or day.weekday() == 2


def mid(code, day):
    """Deterministic mid rate (PLN for one unit) of a currency on a day."""
    base = {"USD": 3.6, "EUR": 4.2, "AED": 0.98}[code]
    return round(base + day.toordinal() % 97 / 1000.0, 4)


def last_table_before(table, day):
    day -= timedelta(days=1)
    while not table_published(table, day):
        day -= timedelta(days=1)
    return day


class FakeResponse:
    def __init__(self, status_code, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload
        self.text = text

    def json(self):
        return self._payload


class FakeNBP:
    """Answers like api.nbp.pl for synthetic tables A (USD, EUR) and B (AED)."""

    def __init__(self, tables=("A", "B"), status=None):
        self.tables = tables
        self.status = status
        self.calls = []

    def __call__(self, url, *args, **kwargs):
        self.calls.append(url)
        if self.status:
            return FakeResponse(self.status, text="Internal error")
        table, start, end = URL_RE.search(url).groups()
        start, end = _day(start), _day(end)
        if (end - start).days > 92:
            return FakeResponse(400, text="400 BadRequest - Przekroczony limit 93 dni")
        codes = {"A": ["USD", "EUR"], "B": ["AED"]}.get(table, [])
        items = []
        day = start
        while day <= end:
            if table in self.tables and table_published(table, day):
                items.append({
                    "table": table,
                    "effectiveDate": day.isoformat(),
                    "rates": [{"code": code, "mid": mid(code, day)} for code in codes],
                })
            day += timedelta(days=1)
        if not items:
            return FakeResponse(404, text="404 NotFound - Not Found - Brak danych")
        return FakeResponse(200, items)


@tagged("post_install", "-at_install")
class TestCurrencyRateUpdateNBP(SavepointCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pln = cls.env.ref("base.PLN")
        cls.usd = cls.env.ref("base.USD")
        cls.eur = cls.env.ref("base.EUR")
        cls.aed = cls.env.ref("base.AED")
        (cls.pln | cls.usd | cls.eur | cls.aed).write({"active": True})
        cls.company = cls.env["res.company"].create({
            "name": "NBP test company",
            "currency_id": cls.pln.id,
        })
        cls.provider = cls.env["res.currency.rate.provider"].create({
            "service": "NBP",
            "company_id": cls.company.id,
            "currency_ids": [(6, 0, (cls.usd | cls.eur | cls.aed).ids)],
        })

    def _obtain(self, date_from, date_to, base="PLN", currencies=("USD", "EUR", "AED"), fake=None):
        fake = fake or FakeNBP()
        with mock.patch(REQUESTS_GET, side_effect=fake):
            rates = self.provider._obtain_rates(base, list(currencies), date_from, date_to)
        return rates, fake

    def test_rate_comes_from_previous_working_day(self):
        """Rate of a day = table A of the last working day before it (VAT Act art. 31a)."""
        rates, _fake = self._obtain(date(2026, 11, 9), date(2026, 11, 30))
        for day in (date(2026, 11, 24), date(2026, 11, 28), date(2026, 11, 29),
                    date(2026, 11, 30), date(2026, 11, 12)):
            source = last_table_before("A", day)
            self.assertAlmostEqual(
                rates[day.isoformat()]["USD"], 1 / mid("USD", source), places=9,
                msg="%s must use the table of %s" % (day, source))
        self.assertEqual(last_table_before("A", date(2026, 11, 12)), date(2026, 11, 10))

    def test_every_day_has_rates(self):
        """Weekends and holidays get the rate too, so scheduled updates never stall."""
        rates, _fake = self._obtain(date(2026, 11, 21), date(2026, 11, 30))
        self.assertEqual(len(rates), 10)

    def test_table_b_currency(self):
        """Table B currencies are downloaded and use the last weekly table before the day."""
        rates, fake = self._obtain(date(2026, 11, 25), date(2026, 11, 26))
        self.assertTrue(any("/tables/B/" in url for url in fake.calls))
        self.assertAlmostEqual(
            rates["2026-11-26"]["AED"], 1 / mid("AED", date(2026, 11, 25)), places=9)
        self.assertAlmostEqual(
            rates["2026-11-25"]["AED"], 1 / mid("AED", date(2026, 11, 18)), places=9)

    def test_long_period_is_split(self):
        """A period longer than 93 days is downloaded in parts and fully returned."""
        rates, fake = self._obtain(date(2026, 1, 1), date(2026, 11, 30))
        self.assertEqual(len(rates), (date(2026, 11, 30) - date(2026, 1, 1)).days + 1)
        self.assertGreaterEqual(len([url for url in fake.calls if "/tables/A/" in url]), 4)
        self.assertAlmostEqual(
            rates["2026-02-03"]["USD"], 1 / mid("USD", date(2026, 2, 2)), places=9)

    def test_other_company_currency(self):
        """With EUR as company currency the rates are cross rates through PLN."""
        rates, _fake = self._obtain(
            date(2026, 11, 24), date(2026, 11, 24), base="EUR", currencies=("USD", "PLN"))
        source = date(2026, 11, 23)
        self.assertAlmostEqual(
            rates["2026-11-24"]["USD"], mid("EUR", source) / mid("USD", source), places=9)
        self.assertAlmostEqual(rates["2026-11-24"]["PLN"], mid("EUR", source), places=9)

    def test_missing_table_b_keeps_table_a(self):
        """No table B in the period does not drop the table A rates."""
        rates, _fake = self._obtain(
            date(2026, 11, 24), date(2026, 11, 24), fake=FakeNBP(tables=("A",)))
        self.assertIn("USD", rates["2026-11-24"])
        self.assertNotIn("AED", rates["2026-11-24"])

    def test_api_error_is_reported(self):
        """An unexpected API answer raises a readable error."""
        with self.assertRaises(UserError):
            self._obtain(date(2026, 11, 24), date(2026, 11, 24), fake=FakeNBP(status=500))

    def test_update_writes_company_rates(self):
        """OCA update saves one rate per day for the company."""
        with mock.patch(REQUESTS_GET, side_effect=FakeNBP()):
            self.provider._update(date(2026, 11, 27), date(2026, 11, 30))
        rates = self.env["res.currency.rate"].search([
            ("company_id", "=", self.company.id), ("currency_id", "=", self.usd.id)])
        self.assertEqual(len(rates), 4)
        monday = rates.filtered(lambda r: r.name == date(2026, 11, 30))
        self.assertAlmostEqual(monday.rate, 1 / mid("USD", date(2026, 11, 27)), places=5)

    def test_scheduled_update_has_no_gaps(self):
        """Scheduled update goes through a weekend and leaves a rate for every day."""
        self.env["res.currency.rate.provider"].search(
            [("id", "!=", self.provider.id)]).write({"active": False})
        self.company.currency_rates_autoupdate = True
        self.provider.write({
            "interval_type": "days",
            "interval_number": 1,
            "next_run": date(2026, 11, 26),
            "last_successful_run": False,
        })
        with mock.patch(REQUESTS_GET, side_effect=FakeNBP()):
            for _run in range(5):
                self.provider._scheduled_update()
        # OCA 12 moves one day per run; OCA 13+ ("daily") catches up to today at once.
        self.assertGreaterEqual(self.provider.last_successful_run, date(2026, 11, 30))
        days = set(self.env["res.currency.rate"].search([
            ("company_id", "=", self.company.id), ("currency_id", "=", self.usd.id),
        ]).mapped("name"))
        for offset in range(5):
            self.assertIn(date(2026, 11, 26) + timedelta(days=offset), days)
