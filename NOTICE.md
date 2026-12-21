# Data and third-party credits

- **Country reference data:** `data/countries_snapshot.json` is a trimmed copy (country code, names
  and alternative spellings) of `countriesV3.1.json` from the REST Countries project,
  https://gitlab.com/restcountries/restcountries, licensed under the Mozilla Public License 2.0
  (https://www.mozilla.org/MPL/2.0/). Downloaded on 21 December 2026. The product downloads the
  same file at run time.
- **Training addresses:** generated with Faker (https://github.com/joke2k/faker, MIT licence).
  They are invented; no real or personal data is used.
- **WireMock** (https://wiremock.org, Apache License 2.0) is used in tests only, from its official
  Docker image.
