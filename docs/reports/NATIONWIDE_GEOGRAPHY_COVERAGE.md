# Nationwide Ethiopia and Kenya geography integration

Review date: 2026-11-13. Nationwide source coverage and installed dropdown coverage
were audited. All unambiguous records in the reviewed source manifest were
integrated. This is **not a claim of a complete, legally current 2026 kebele,
village, Addis woreda or Kenyan administrative register**. The remaining source
access and vintage gaps below prevent that stronger completion claim.

## Actual problems corrected

- The API returned at most 100 children with `has_more` but no usable pagination.
  The browser never loaded subsequent pages. Stable ordered pages, totals and
  next-page pointers are now implemented, and the browser consumes every page
  while discarding stale responses from a previous parent/search.
- Four hardcoded selector labels assumed all Ethiopian and Kenyan hierarchies
  followed the same four tiers. Six available controls now take their labels
  from the source divisions and can skip source-only groupings. Existing layout
  and styling are preserved; unused controls stay hidden.
- Kenya had 681 spatially accepted geoBoundaries wards. Its ADM3 source contains
  1,452 features rather than the official 1,450 electoral wards. Spatial fitting
  against cross-vintage ADM2 polygons rejected many wards and was not a reliable
  way to publish official electoral parentage.
- The 290 OCHA ADM2 entries were labelled subcounties. Their published codes and
  names cross-check against IEBC constituencies. Electoral constituencies/wards
  are now distinct from the KNBS administrative census hierarchy.
- Addis source ADM2 `Region 14` obscured the 11 subcities, which were incorrectly
  labelled woredas. Source P-code parents remain intact; verified selection
  parent overrides expose subcities directly below the city administration.
- Source alternate names were not searchable, and browser filtering discarded
  server-verified alias matches. Both layers now retain those matches. Spacing
  variants such as `Southwest` resolve `South West Ethiopia` within the selected
  parent; `Nairobi City` resolves the existing Nairobi county ID.
- Some capital/locality points retained retired lower-level codes. Forty-three
  additional unique localities were recovered using an existing, explicitly
  published broader ancestor; original unresolved codes remain in provenance.
  No replacement district, village, farm coordinate or default city was invented.

## Integrated coverage and dates

The final manifest contains **18,454 reviewed records**. **16,178 new geographic
records** were added and **2,276 existing IDs** reused. The geographic table grew
from 4,047 to 20,225 rows, including preserved historical/inactive and other-country
records. Subsequent imports reused the same IDs without creating more records.

| Country / source category | Reviewed records | Notes |
| --- | ---: | --- |
| Ethiopia regional states | 12 | Includes Central, South and South West Ethiopia; OCHA v04, valid 2025 |
| Ethiopia city administrations | 2 | Addis Ababa and Dire Dawa |
| Ethiopia contested reference category | 1 | Explicit reference category; never counted as a regional state |
| Ethiopia source ADM2 | 107 | 100 visible zones, 6 special administrative areas of unspecified precise legal type, 1 retained source grouping hidden from new selection |
| Ethiopia source ADM3 | 1,148 | 1,131 ordinary woredas, 6 special woredas and 11 Addis subcities; source layer depth does not determine every legal division type |
| Addis additional woredas | 120 | Exactly the published revised-number rows in Proclamation 72/2021; no missing numbers filled in |
| Ethiopia named capital/locality entries | 854 | 857 source point features consolidated by parent/name; 3 duplicates; 43 use a broader published ancestor because deeper codes are retired |
| Ethiopia kebeles | 0 imported | No complete verified nationwide kebele register in reviewed sources; not a claim that kebeles do not exist |
| Kenya counties | 47 | All represented and tested |
| Kenya electoral constituencies | 290 | Published IEBC parent codes, separate from administrative subcounties |
| Kenya electoral wards | 1,450 | Complete unique official code set 0001-1450 in the reviewed IEBC register |
| Kenya administrative subcounties | 334 | Official KNBS Volume II 2019 census list; explicitly a dated snapshot |
| Kenya additional census areas | 15 | Forest/park blocks not falsely called ordinary subcounties |
| Kenya divisions | 1,000 | KNBS 2019 parent hierarchy |
| Kenya locations | 3,837 retained | 3,836 selectable; one ambiguous repeated path quarantined |
| Kenya sublocations | 8,930 retained | 8,926 selectable; ambiguous paths and affected descendants quarantined |
| Kenya urban centres | 307 | KNBS 2019; 290 have one published county, 17 span counties |
| Kenya villages | 0 imported | No complete verified nationwide village register in reviewed sources |

For the 17 cross-county urban centres, the catalogue preserves the full published
county context and uses Kenya as the common selection ancestor. It does not
arbitrarily select one county, duplicate the settlement beneath both, or invent
an administrative subcounty relationship.

The three ambiguous KNBS paths are KAAGA, BONYAMATUTA and UMOJA, under their
specific source parents. Five KNBS rows including affected descendants are kept
but excluded from new selection, plus the Addis source-only grouping. Twelve
unmatched legacy geoBoundaries ward rows are also retained and excluded from new
selection. No existing farm is reassigned or deleted. Its original area remains
valid for editing that same record; new submissions cannot choose quarantined IDs.

## Provenance and preservation

`AdministrativeArea` now has aliases, source metadata, hierarchy kind,
selectability and a separate verified selection-parent FK. Original primary keys,
source-parent FKs, names, geometry, source URLs, source years, versions, licences,
and active flags are preserved. Division labels are corrected where warranted.
New namespaces identify IEBC ward codes, KNBS published subcounty codes, and
internal source-parent/name hashes when a source publishes no lower-level code.
Internal hashes are not represented as official administrative codes.

Only weather migration `0007_nationwide_geographic_provenance` was applied. It adds
geographic fields and does not migrate/reassign farm, crop, user or diagnosis rows.
The pre-change geography is recoverable from
`.artifacts/geography/nationwide/before-geography.json.gz`.

Integrity verification checked all 4,047 original geographic rows: original
fields were unchanged except the intentional division-label corrections.
All 28 non-geography application table fingerprints were unchanged. All 184
existing uploaded media files were unchanged; no new media files were produced.
The test runner now isolates uploaded fixtures in a temporary media directory,
as well as using a separate test database.

## Verified results

- Final full regression: **464 tests passed**, 122.959 seconds; separate test
  database and test-process-only fast password hashing.
- Nationwide catalogue audit: **6,449 parent lists / 6,449 API pages checked**;
  no missing manifest IDs, invalid-country parent links or child-list mismatches.
  Synthetic pagination tests additionally exercise a 251-child parent and a
  saved selection outside the first page.
- Five additional tests using the actual national manifest in a separate database
  passed. They cover farm POST/save/reload/My Farms for all 12 regional states,
  both city administrations, the contested reference category and all 47 counties;
  all 11 Addis subcities and 120 published woredas; every official ward; every
  published administrative subcounty; every Kenyan urban centre; and deep
  administrative paths in every county.
- Explicit English, Swahili and Amharic HTTP language cookies/headers were tested
  for national farm registration and My Farms, rather than relying only on an
  outer translation override. No map or coordinates were submitted.
- Node selector test passed: pagination, six controls, dynamic labels, stale
  response rejection, parent preservation, child clearing and remote alias matches.
- Existing Node map-picker test passed; its functionality was preserved.
- Django system checks passed (one existing silenced check).
- `makemigrations --check --dry-run`: no changes detected.
- Live alias/spacing API checks passed in all three languages for South West
  Ethiopia and Nairobi City, returning their original stable IDs.

Evidence is under `.artifacts/geography/nationwide/`: `verified-final-tests/`,
`nationwide-final-audit.json`, `multilingual-roundtrips.json`,
`multilingual-roundtrips.log`, `preservation-verification.json`,
`capital-source-review.json` and `verified-records.json`. Early investigation/test
failures are retained in earlier logs; the paths above are the final results.
The full regression result is newly measured, not the historical 447-test result.
The integration did not run live weather or ML inference; existing functionality
was covered by its existing regression tests.

## Remaining current-coverage limitations

1. Proclamation 72/2021 supplies 120 Addis woredas. Later Ministry of Health
   aggregate material reports a different total. Aggregate totals are insufficient
   to invent names or parent relationships. The city directory lists all 11
   subcities but its linked woreda pages returned no rows. The Ministry's MFR
   geographic API requires approved access; no key was requested or bypassed.
2. The KNBS administrative list is a 2019 snapshot, not a verified complete 2026
   register. Later administrative changes exist. Kenya Law's live source for
   Gazette Notice 15341/2024 presented robot verification and the downloaded file
   contained zero bytes; it was not parsed or treated as an empty gazette. The
   indexed notice is not sufficient to reconstruct every current parent link.
3. Reviewed sources do not support nationwide kebele or village completeness.
   Current names may be absent even though the place exists. Farmers can save at
   the most specific verified available level without a map or coordinates.
4. Ambiguous source paths and unmatched legacy ward spellings need an authoritative
   crosswalk. Existing references are retained for correction rather than guessed.

These gaps prevent claiming the stronger completion condition of a fully current,
complete national lower-level register. They do not prevent selecting all verified
regions/counties or saving at the verified levels already integrated.

## Source references

- [OCHA Ethiopia COD-AB](https://data.humdata.org/dataset/cod-ab-eth): complete current downloadable archive reviewed; v04, valid 2025.
- [OCHA Kenya COD-AB](https://data.humdata.org/dataset/cod-ab-ken): complete county/ADM2 archive reviewed; valid 2019, reviewed 2025.
- [IEBC official county assembly ward register](https://www.iebc.or.ke/docs/rov_per_caw.pdf): 2022 official names, codes and constituency/county associations.
- [IEBC 2026 registration report](https://www.iebc.or.ke/uploads/resources/axHuo7uUCM.pdf): cross-check of 290 constituencies and 1,450 wards.
- [KNBS Volume II repository record](https://repository.knbs.or.ke/entities/publication/2695b688-8564-4610-9c0b-c50601411eeb/full): source PDF and public repository API, published 2019.
- [Addis proclamation 72/2021](https://fjli.gov.et/Tedocs/addisfile/a72.pdf): revised-name columns, pages 11-16. Published numeric gaps remain gaps.
- [Addis city land agency directory](https://addiscadaster.gov.et/subcities): all three directory pages cross-checked.
- [Yeka official site](https://www.yekasubcity.gov.et/): published woreda links independently cross-checked.
- [MoH current API access requirements](https://mfr-public-dev.dh.moh.gov.et/developers): approved key required for geographic integration.
- [Kenya Gazette 15341/2024](https://new.kenyalaw.org/akn/ke/officialGazette/2024-11-22/203/eng@2024-11-22/source): access limitation noted above; not silently integrated.

Downloaded public source bytes, metadata and SHA256 manifest are retained in the
ignored local geography directory. No third-party GitHub administrative lists were
imported. No TLS verification or access-control check was disabled.

## Files changed in this task

- `weather/models.py`
- `weather/migrations/0007_nationwide_geographic_provenance.py`
- `weather/nationwide.py`
- `weather/geography.py`
- `weather/geography_views.py`
- `weather/admin_forms.py`
- `weather/management/commands/import_nationwide_geography.py`
- `weather/management/commands/import_geography.py`
- `weather/management/commands/import_ocha_geography.py`
- `weather/management/commands/validate_geography.py`
- `weather/test_nationwide_geography.py`
- `weather/test_location_selectors.js`
- `static/js/location-selectors.js`
- `static/js/search-combobox.js`
- `scripts/maintenance/prepare_nationwide_geography.py`
- `scripts/maintenance/verify_nationwide_geography.py`
- `scripts/testing/run_regression.py`
- `scripts/maintenance/README.md`
- `scripts/testing/README.md`
- `locale/am/LC_MESSAGES/django.po` and `django.mo`
- `locale/sw/LC_MESSAGES/django.po` and `django.mo`
- This report.

Existing local modifications were preserved. No Git commit, branch, push, reset or
cleanup was performed. No UI stylesheet, trained model, advisory generator,
chatbot, worker or diagnosis logic was changed.

## Nationwide verification matrix

All rows below were checked against actual installed source records. Numbers
reflect selectable descendants; dated source coverage and quarantines above apply.


### Ethiopia

| State / city / reference area | Type | Direct choices | Woreda | Special woreda | Subcity | Localities |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Addis Ababa | City administration | 11 | 120 | 0 | 11 | 1 |
| Afar | Region | 6 | 49 | 0 | 0 | 31 |
| Amhara | Region | 14 | 225 | 0 | 0 | 157 |
| Benishangul-Gumuz | Region | 4 | 25 | 1 | 0 | 21 |
| Central Ethiopia | Region | 10 | 66 | 3 | 0 | 49 |
| Contested | Contested area | 3 | 18 | 0 | 0 | 0 |
| Dire Dawa | City administration | 2 | 13 | 0 | 0 | 1 |
| Gambela | Region | 4 | 15 | 0 | 0 | 14 |
| Harari | Region | 1 | 9 | 0 | 0 | 1 |
| Oromia | Region | 22 | 349 | 0 | 0 | 304 |
| Sidama | Region | 33 | 37 | 0 | 0 | 28 |
| Somali | Region | 11 | 100 | 0 | 0 | 79 |
| South Ethiopia | Region | 12 | 91 | 2 | 0 | 64 |
| South West Ethiopia | Region | 6 | 59 | 0 | 0 | 40 |
| Tigray | Region | 13 | 75 | 0 | 0 | 64 |

### Kenya

| County | Constituencies | Electoral wards | Administrative subcounties (2019) | Localities | Selectable sublocations |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baringo | 6 | 30 | 8 | 6 | 281 |
| Bomet | 5 | 25 | 5 | 3 | 177 |
| Bungoma | 9 | 45 | 11 | 7 | 199 |
| Busia | 7 | 35 | 7 | 6 | 194 |
| Elgeyo-Marakwet | 4 | 20 | 4 | 3 | 206 |
| Embu | 4 | 20 | 5 | 3 | 128 |
| Garissa | 6 | 30 | 7 | 4 | 154 |
| Homa Bay | 8 | 40 | 8 | 8 | 235 |
| Isiolo | 2 | 10 | 3 | 4 | 87 |
| Kajiado | 5 | 25 | 6 | 15 | 216 |
| Kakamega | 12 | 60 | 13 | 6 | 284 |
| Kericho | 6 | 30 | 6 | 7 | 219 |
| Kiambu | 12 | 60 | 13 | 16 | 269 |
| Kilifi | 7 | 35 | 9 | 9 | 181 |
| Kirinyaga | 4 | 20 | 5 | 8 | 130 |
| Kisii | 9 | 45 | 11 | 7 | 246 |
| Kisumu | 7 | 35 | 7 | 7 | 175 |
| Kitui | 8 | 40 | 18 | 3 | 431 |
| Kwale | 4 | 20 | 5 | 7 | 90 |
| Laikipia | 3 | 15 | 5 | 5 | 114 |
| Lamu | 2 | 10 | 2 | 4 | 48 |
| Machakos | 8 | 40 | 9 | 13 | 242 |
| Makueni | 6 | 30 | 9 | 7 | 245 |
| Mandera | 6 | 30 | 7 | 6 | 166 |
| Marsabit | 4 | 20 | 7 | 6 | 136 |
| Meru | 9 | 45 | 11 | 7 | 434 |
| Migori | 8 | 40 | 8 | 7 | 230 |
| Mombasa | 6 | 30 | 6 | 1 | 38 |
| Murang'a | 7 | 35 | 8 | 7 | 271 |
| Nairobi | 17 | 85 | 11 | 1 | 145 |
| Nakuru | 11 | 55 | 11 | 20 | 300 |
| Nandi | 6 | 30 | 6 | 4 | 306 |
| Narok | 6 | 30 | 6 | 6 | 186 |
| Nyamira | 4 | 20 | 5 | 3 | 111 |
| Nyandarua | 5 | 25 | 7 | 7 | 185 |
| Nyeri | 6 | 30 | 8 | 8 | 254 |
| Samburu | 3 | 15 | 3 | 5 | 108 |
| Siaya | 6 | 30 | 6 | 7 | 179 |
| Taita Taveta | 4 | 20 | 4 | 5 | 94 |
| Tana River | 3 | 15 | 3 | 4 | 112 |
| Tharaka-Nithi | 3 | 15 | 5 | 3 | 133 |
| Trans Nzoia | 5 | 25 | 5 | 2 | 65 |
| Turkana | 6 | 30 | 7 | 5 | 165 |
| Uasin Gishu | 6 | 30 | 6 | 6 | 107 |
| Vihiga | 5 | 25 | 5 | 4 | 134 |
| Wajir | 6 | 30 | 8 | 6 | 255 |
| West Pokot | 4 | 20 | 5 | 2 | 261 |

Seventeen cross-county towns are stored beneath their verified common country ancestor and are not incorrectly counted as belonging to only one county.

### Exact Addis woreda numbers retained from the gazette

| Subcity | Published numbers |
| --- | --- |
| Addis Ketema Sub City | 1, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14 |
| Akaki Kality Sub City | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13 |
| Arada Sub City | 1, 2, 4, 5, 6, 7, 8, 9 |
| Bole Sub City | 1, 2, 3, 4, 5, 6, 7, 11, 12, 13, 14 |
| Gulele Sub City | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 |
| Kirkos Sub City | 1, 2, 3, 4, 5, 7, 8, 9, 10, 11 |
| Kolfe Keraniyo Sub City | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11 |
| Lemi Kura Sub City | 2, 3, 4, 5, 6, 8, 9, 10, 13, 14 |
| Lideta Sub City | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 |
| Nifas Silk Lafto Sub City | 1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15 |
| Yeka Sub City | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12 |
