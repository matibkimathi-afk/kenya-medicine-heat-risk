# Climate data checks

Source: NASA POWER daily point data (MERRA-2 based), one grid point per county headquarters.

- Rows loaded: 446,359; counties: 47; dates 2000-01-01 to 2025-12-31.
- Duplicate county-date rows removed: 0.
- Missing `t2m_max_c` values (incl. -999 fill): 0.
- Missing `t2m_c` values (incl. -999 fill): 0.
- Missing `rh2m_pct` values (incl. -999 fill): 0.
- Counties with an incomplete daily series: 0 (expected 9,497 days each).
- Days where daily max < daily mean (physically impossible): 0.
- Out-of-range values (Tmax outside 0-50 °C: 0; RH outside 0-100 %: 0).
- Counties sharing one NASA POWER grid cell (identical series): Nakuru = Nyandarua; Bomet = Narok; Trans Nzoia = West Pokot; Embu = Kirinyaga = Tharaka-Nithi; Bungoma = Busia; Baringo = Elgeyo-Marakwet; Murang'a = Nyeri; Kwale = Mombasa; Kakamega = Uasin Gishu; Kericho = Kisii = Nyamira; Kisumu = Nandi = Vihiga.

Indoor estimate = outdoor daily maximum + 2.0 °C (assumption).
