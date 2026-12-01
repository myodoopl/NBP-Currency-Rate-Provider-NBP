==========================
Currency Rate Update - NBP
==========================

Exchange rates of the National Bank of Poland (Narodowy Bank Polski) for the OCA module
`Currency Rate Update <https://github.com/OCA/currency/tree/14.0>`_.

The module adds *National Bank of Poland* as a service of currency rate providers. It downloads the
average rates of NBP table A from the public NBP API (https://api.nbp.pl) and converts them to
the format Odoo expects when PLN is the company currency. Each rate is saved with the effective date of
its NBP table.

Currencies (35)
===============

* **Table A, working days:** THB, USD, AUD, HKD, CAD, NZD, SGD, EUR, HUF, CHF, GBP, UAH, JPY, CZK, DKK, ISK, NOK, SEK, HRK, RON, BGN, TRY, ILS, CLP, PHP, MXN, ZAR, BRL, MYR, RUB, IDR, INR, KRW, CNY, XDR

Currencies of table B can be selected on the provider, but this version does not download their rates.

NBP decides which currencies it publishes. A currency it no longer publishes (for example HRK
since Croatia adopted the euro) gets no new rates.

Installation
============

Copy ``currency_rate_update`` (OCA/currency, branch 14.0) and this module to your addons directory,
update the Apps list and install *Currency Rate Update - NBP*.

Usage
=====

#. Go to *Invoicing > Configuration > Currency Rates Providers* and create a provider.
#. Select *National Bank of Poland* as the service and choose the currencies to update.
#. Save. Rates are updated on schedule or on demand.

Bug reports and support
=======================

Write to kontakt@myodoo.pl.

Credits
=======

This module is developed and maintained by myOdoo.pl (https://myodoo.pl).
