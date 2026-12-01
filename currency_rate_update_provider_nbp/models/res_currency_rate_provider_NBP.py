# Copyright 2020-2026 myOdoo.pl (https://myodoo.pl)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
"""National Bank of Poland (NBP) provider for OCA Currency Rate Update.

Polish tax law (art. 31a of the VAT Act, art. 15a of the CIT Act) converts amounts
at the average NBP rate of the last working day before the day of the transaction.
The rate saved for a day is therefore taken from the last NBP table published
before that day, separately for table A (working days) and table B (weekly).
"""
import logging
from datetime import timedelta

import requests

from odoo import _, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

NBP_URL = "https://api.nbp.pl/api/exchangerates/tables/%s/%s/%s/?format=json"
NBP_TABLES = ("A", "B")
# The API accepts at most 93 days per request.
NBP_MAX_DAYS = 90
NBP_TIMEOUT = 30
# Table B is published once a week; look back far enough to cover holidays.
NBP_LOOKBACK_DAYS = 14


class ResCurrencyRateProviderNBP(models.Model):
    _inherit = "res.currency.rate.provider"

    service = fields.Selection(
        selection_add=[("NBP", "National Bank of Poland")],
        ondelete={"NBP": "cascade"},
    )

    def _get_supported_currencies(self):
        self.ensure_one()
        if self.service != "NBP":
            return super()._get_supported_currencies()  # pragma: no cover

        return [
            # Table A
            "THB", "USD", "AUD", "HKD", "CAD", "NZD", "SGD", "EUR", "HUF", "CHF", "GBP", "UAH", "JPY",
            "CZK", "DKK", "ISK", "NOK", "SEK", "HRK", "RON", "BGN", "TRY", "ILS", "CLP", "PHP", "MXN",
            "ZAR", "BRL", "MYR", "RUB", "IDR", "INR", "KRW", "CNY", "XDR",
            # Table B
            "AFN", "MGA", "PAB", "ETB", "VES", "BOB", "CRC", "SVC", "NIO", "GMD", "MKD", "DZD", "BHD",
            "IQD", "JOD", "KWD", "LYD", "RSD", "TND", "MAD", "AED", "STN", "BSD", "BBD", "BZD", "BND",
            "FJD", "GYD", "JMD", "LRD", "NAD", "SRD", "TTD", "XCD", "SBD", "ZWL", "VND", "AMD", "CVE",
            "AWG", "BIF", "XOF", "XAF", "XPF", "DJF", "GNF", "KMF", "CDF", "RWF", "EGP", "GIP", "LBP",
            "SSP", "SDG", "SYP", "GHS", "HTG", "PYG", "ANG", "PGK", "LAK", "MWK", "ZMW", "GEL", "MDL",
            "ALL", "HNL", "SLL", "SZL", "LSL", "AZN", "MZN", "NGN", "ERN", "TWD", "TMT", "MRU", "TOP",
            "MOP", "ARS", "DOP", "COP", "CUP", "UYU", "BWP", "GTQ", "IRR", "YER", "QAR", "OMR", "SAR",
            "KHR", "BYN", "LKR", "MVR", "MUR", "NPR", "PKR", "SCR", "PEN", "KGS", "TJS", "UZS", "KES",
            "SOS", "TZS", "UGX", "BDT", "WST", "KZT", "MNT", "VUV", "BAM",
            # Base
            "PLN",
        ]

    def _obtain_rates(self, base_currency, currencies, date_from, date_to):
        self.ensure_one()
        if self.service != "NBP":
            return super()._obtain_rates(
                base_currency, currencies, date_from, date_to
            )  # pragma: no cover
        date_to = min(date_to, fields.Date.context_today(self))
        if date_from > date_to:
            return {}
        tables = self._nbp_fetch_tables(
            date_from - timedelta(days=NBP_LOOKBACK_DAYS), date_to - timedelta(days=1)
        )
        return self._nbp_rates_by_day(tables, base_currency, currencies, date_from, date_to)

    def _nbp_fetch_tables(self, start, end):
        """Return {table: {effective date: {currency code: mid rate in PLN}}}."""
        tables = {table: {} for table in NBP_TABLES}
        for table in NBP_TABLES:
            chunk_start = start
            while chunk_start <= end:
                chunk_end = min(chunk_start + timedelta(days=NBP_MAX_DAYS - 1), end)
                for item in self._nbp_request(table, chunk_start, chunk_end):
                    day = fields.Date.from_string(item["effectiveDate"])
                    tables[table][day] = {
                        rate["code"]: float(rate["mid"]) for rate in item["rates"]
                    }
                chunk_start = chunk_end + timedelta(days=1)
        return tables

    def _nbp_request(self, table, start, end):
        url = NBP_URL % (table, start.isoformat(), end.isoformat())
        response = requests.get(url, timeout=NBP_TIMEOUT)
        if response.status_code == 404:
            # No table of this type was published in the period.
            return []
        if response.status_code != 200:
            raise UserError(
                _("NBP API returned %s for %s: %s")
                % (response.status_code, url, response.text[:200])
            )
        return response.json()

    @staticmethod
    def _nbp_rates_by_day(tables, base_currency, currencies, date_from, date_to):
        """Rates per day as units of a currency for one unit of the base currency.

        Each day gets the last table A and the last table B published before it.
        """
        published = {table: sorted(days) for table, days in tables.items()}
        position = {table: 0 for table in tables}
        current = {table: {} for table in tables}
        result = {}
        day = date_from
        while day <= date_to:
            for table, days in published.items():
                while position[table] < len(days) and days[position[table]] < day:
                    current[table] = tables[table][days[position[table]]]
                    position[table] += 1
            mids = {"PLN": 1.0}
            for table in NBP_TABLES:
                mids.update(current[table])
            base_mid = mids.get(base_currency)
            if base_mid:
                rates = {
                    code: base_mid / mids[code] for code in currencies if mids.get(code)
                }
                if rates:
                    result[day.isoformat()] = rates
            day += timedelta(days=1)
        return result
