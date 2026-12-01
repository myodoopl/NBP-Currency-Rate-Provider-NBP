v1.1.0
======
* The rate of a day comes from the last NBP table published before that day, as
  Polish tax law requires (VAT Act art. 31a); weekends and holidays get a rate too.
* Table B currencies are downloaded (before, only table A was).
* Periods longer than 93 days are downloaded in full.
* Correct rates for any company currency (cross rates through PLN).
* HTTPS requests with a timeout, readable API errors.
* Tests use recorded answers instead of the live NBP API.

v1.0.3
======
* Invert rates

v1.0.2
======
* Add security/res_currency_rate_provider_nbp.xml
* Changes in index.html

v1.0.1
======
* Add 'ondelete' to selection field 'service'

v1.0.0
======
* Module Creation.
