==========================
Currency Rate Update - NBP
==========================

Exchange rates of the National Bank of Poland (Narodowy Bank Polski) for the OCA module
`Currency Rate Update <https://github.com/OCA/currency/tree/12.0>`_.

The module adds *National Bank of Poland* as a service of currency rate providers. It downloads the
average rates of NBP tables A and B from the public NBP API (https://api.nbp.pl).

The rate of a day is the NBP rate of the last working day before it, as Polish tax law requires
(VAT Act art. 31a). Weekends and holidays get a rate too. With another company currency than PLN the
rates are recalculated through PLN.

Supported currencies (148)
==========================

* **Table A, working days:** THB, USD, AUD, HKD, CAD, NZD, SGD, EUR, HUF, CHF, GBP, UAH, JPY, CZK, DKK, ISK, NOK, SEK, HRK, RON, BGN, TRY, ILS, CLP, PHP, MXN, ZAR, BRL, MYR, RUB, IDR, INR, KRW, CNY, XDR
* **Table B, weekly:** AFN, MGA, PAB, ETB, VES, BOB, CRC, SVC, NIO, GMD, MKD, DZD, BHD, IQD, JOD, KWD, LYD, RSD, TND, MAD, AED, STN, BSD, BBD, BZD, BND, FJD, GYD, JMD, LRD, NAD, SRD, TTD, XCD, SBD, ZWL, VND, AMD, CVE, AWG, BIF, XOF, XAF, XPF, DJF, GNF, KMF, CDF, RWF, EGP, GIP, LBP, SSP, SDG, SYP, GHS, HTG, PYG, ANG, PGK, LAK, MWK, ZMW, GEL, MDL, ALL, HNL, SLL, SZL, LSL, AZN, MZN, NGN, ERN, TWD, TMT, MRU, TOP, MOP, ARS, DOP, COP, CUP, UYU, BWP, GTQ, IRR, YER, QAR, OMR, SAR, KHR, BYN, LKR, MVR, MUR, NPR, PKR, SCR, PEN, KGS, TJS, UZS, KES, SOS, TZS, UGX, BDT, WST, KZT, MNT, VUV, BAM

NBP decides which currencies it publishes. A currency it no longer publishes (for example HRK
since Croatia adopted the euro) gets no new rates.

Installation
============

Copy ``currency_rate_update`` (OCA/currency, branch 12.0) and this module to your addons directory,
update the Apps list and install *Currency Rate Update - NBP*.

Usage
=====

#. Go to *Invoicing > Configuration > Currency Rates Providers* and create a provider.
#. Select *National Bank of Poland* as the service and choose the currencies to update.
#. Save. Rates are updated on schedule; you can also update them for a chosen period.

Bug reports and support
=======================

Write to kontakt@myodoo.pl.

Credits
=======

This module is developed and maintained by myOdoo.pl (https://myodoo.pl).
