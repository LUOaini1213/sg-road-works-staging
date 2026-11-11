# Sources, rules used and what could not be verified

All retrieval dates are 2026-11-09 (Singapore time) unless stated. Page references give the printed page number
(`p`) and, where they differ, the page index in the PDF file (`pdf`). Only individual values are used, each with its
clause; no table from a government document is reproduced in this repository, and the PDFs are not committed.

## Documents

| Short name | Document | URL | Retrieved | SHA-256 of the file read |
|---|---|---|---|---|
| TTC | LTA, *Code of Practice for Traffic Control at Work Zone*, April 2026 Edition (in effect from 30 April 2026, supersedes previous editions) | https://www.lta.gov.sg/content/dam/ltagov/industry_innovations/industry_matters/development_construction_resources/Street_Work_Proposals/codes_of_practice/Code_of_Practice_for_Traffic_Control_at_Work_Zone_Apr_2026.pdf | 2026-11-09 | `b567e195122ac6fe960fc14e83c98a0c59bfb008e4bac5ad1d461e077d7f1689` |
| WPS | LTA, *Code of Practice for Works on Public Streets*, June 2025 Edition | https://www.lta.gov.sg/content/dam/ltagov/industry_innovations/industry_matters/development_construction_resources/Street_Work_Proposals/codes_of_practice/COP_for_Works_on_Public_Streets_Jun_2025_Ed.pdf | 2026-11-09 | `ad5bc1be9e771c1977cd2280ebabe72fb773f1f9d885d8a61b346c9847d6c34c` |
| DM-API | LTA DataMall, *API User Guide & Documentation*, Version 6.11 (30 Oct 2026) | https://datamall.lta.gov.sg/content/dam/datamall/datasets/LTA_DataMall_API_User_Guide.pdf | 2026-11-09 | `c66b262b04d8d40e179c192cc2343b491ffd8a2fb82a36c0dfe8e37c6bf8de87` |
| SODL | Singapore Open Data Licence version 1.0 (DataMall licence page) | https://datamall.lta.gov.sg/content/datamall/en/SingaporeOpenDataLicence.html | 2026-11-09 | page, not hashed |
| OSM | OpenStreetMap, Overpass API extract (primary roads and links, bbox 1.3615–1.3770 N, 103.8250–103.8312 E, `out body`, no user metadata) | https://overpass-api.de/api/interpreter | 2026-11-08 19:26 UTC (database state 2026-11-08 19:25 UTC) | committed as `data/osm/utr_amk1.osm` |
| MON | Repository `LUOaini1213/sg-bus-network-monitor`, main HEAD commit `afe1a35fc3b56e6cc36a5c9f71f5e9846de87b0c` (read from GitHub, not from a local clone) | https://github.com/LUOaini1213/sg-bus-network-monitor | 2026-11-09 | `outputs/priority_screen.csv` `d2e283e3…a6e3`, `outputs/corridor_links.csv` `503e8d4f…1220` (full hashes in `data/lta/provenance.json`) |

## Rules and values used

| Value used | Where it is used | Source |
|---|---|---|
| Merging taper 80 m at 60 km/h (also 20/40/120/150/200 m at 40/50/70/80/90 km/h) | taper length, start of closed lane in the model | TTC cl. 3-5.3, Table 3-3 (p15, pdf16) |
| Longitudinal safety buffer 20 m at 60 km/h | closed length, sketches | TTC cl. 3-5.2(3)(a), Table 3-1 (p13, pdf14) |
| Lateral safety buffer 0.5 m desirable, 0.3 m absolute at 60 km/h | layout output | TTC cl. 3-5.2(3)(b), Table 3-2 (p13, pdf14) |
| Advance signs at 320 / 240 / 160 m before the taper at 60 km/h | sign positions | TTC cl. 3-5.8, Table 3-6 (p16, pdf17) |
| Three advance warning signs per approach; arrow plates on approaches where the work is after a turn | sign counts for P3/P4 | TTC cl. 3-5.7, Tables 3-4 and 3-5 (p16, pdf17) |
| End taper: 1:10 or at least 30 m on a major arterial; 40 m for a 60 km/h major road | end taper = the larger of the two | TTC cl. 3-5.10, Table 3-7 (p17, pdf18); App. II Table 18, distance "e" (pdf47) |
| Cone spacing on major roads: 6 m in the activity zone, 3 m along tapers | cone counts | TTC "Summary – Delineation & Channelling Devices" (p30, pdf31) |
| Cones at least 700 mm tall | device note | TTC cl. 4-8.2 (p27, pdf28) |
| Advance warning signs at least 900 mm x 900 mm on roads other than expressways | device note | TTC cl. 4-2.1 (p24, pdf25) |
| "Coming your way" sign put up 7 days before work starts | schedule activity F, checklist | TTC App. II drawing notes (pdf47–48) |
| Short-term works: signs removed and lane reopened at the end of each workday | night-only phases | TTC cl. 3-9.1(2) (p22, pdf23) |
| Peak hours Mon–Sat 06:00–09:30 and 17:00–20:00; no lane occupation in peak hours | AM window is a counterfactual only | TTC cl. 1-5 definition (p6, pdf7); WPS cl. 6.10.1 (p36); WPS cl. 6.9.3 (p35) |
| Lane closure not allowed in peak hours where peak demand exceeds capacity ("Condition II") | interpretation of the AM results | TTC Summary of Design Considerations item 8 (p20, pdf21) |
| One traffic lane width at a time; no full closure of roads or slip roads | one closed lane per phase, slip roads open (tested) | WPS cl. 6.9.1, 6.9.2 (p35) |
| Occupation affecting two or more directions (e.g. junctions) needs a waiver with a traffic impact assessment | schedule activity C before P3/P4 | WPS cl. 6.9.4, 6.9.5 (p35) |
| No bus-lane occupation during bus-lane hours | P4 in the AM window | WPS cl. 6.10.1 (p36) |
| NEA permission and notice to residents and other stakeholders before works; NEA/LTA call centres for 19:00–07:00 or weekend work; no noisy night work in residential areas | checklist, schedule activity E | WPS cl. 6.10.2–6.10.4 (p36) |
| Reopen the lane if the tailback exceeds 200 m or traffic takes 3 or more cycles to clear the junction | acceptance test for each phase and window | WPS cl. 6.11.2 (p36) |
| In-principle pre-consultation for works affecting bus operation or a junction | schedule activity B | WPS cl. 3.1.2(e) (p13) |
| Liaise with bus operators where scheduled routes are affected | checklist | WPS cl. 4.6.3 (p19) |
| Alternative footpath of equivalent standard at all times | checklist | WPS cl. 6.14.4 (p39) |
| Notify affected residents of scheduled resurfacing | checklist | WPS cl. 8.1.6 (p45) |
| Mill-and-patch at least 50 mm (W3B), full width of the affected lane | asphalt volume | WPS cl. 8.2.2 (p47) |
| Road lines restored within 3 days; STOP lines, crossings and arrows before reopening | P5, checklist | WPS cl. 8.5.1 (p50) |
| Detector loops: notify 6 weeks ahead; reinstate within 24 hours | schedule activity D, P5 | WPS cl. 8.6.2, 8.6.5 (p50–51) |
| Bus frequency bands: AM peak 06:30–08:30, PM off-peak after 19:00 | bus rates in the AM and night runs | DM-API §2.2 Bus Services (p21–22, pdf22–23) |
| Speed bands: 10 km/h bands, band midpoints used by MON | calibration targets | DM-API §2.19 Traffic Speed Bands (pdf41); MON `src/priority.py` |

## Data and licences

- `data/osm/utr_amk1.osm` and everything in `network/`: © OpenStreetMap contributors, Open Database Licence 1.0
  (https://www.openstreetmap.org/copyright). The network is a derived database and stays under ODbL.
- `data/lta/speed_targets.csv` and `data/lta/bus_movements.csv`: rows copied from MON outputs that are derived
  from LTA DataMall. Attribution: *Contains information from LTA DataMall Traffic Speed Bands, Bus Services, Bus
  Routes and Bus Stops accessed by MON between 16 and 23 October 2026 (speed bands) and for its September 2026
  network (bus data) from LTA DataMall, which is made available under the terms of the Singapore Open Data Licence version 1.0
  (https://datamall.lta.gov.sg/content/datamall/en/SingaporeOpenDataLicence.html).* Access dates are those
  recorded by MON (`priority_screen_metadata.json` and its README).
- The LTA codes of practice are copyright LTA and are not redistributed; only clause references and single values
  are used.

## Committed vs fetched

Committed: the OSM extract, the network built from it, the DataMall-derived rows, all configuration, the
simulation run tables (`results/runs_*.csv`) and every summary file. Fetched once and not committed: the three
PDFs above and the MON files (re-fetched by `scripts/extract_lta.py` at the pinned commit). CI uses only
committed files.

## Not verified / known gaps

- **Speed limit.** 60 km/h is the OSM `maxspeed` tag. It was not checked against LTA's gazetted limit; every TTC
  dimension above changes if the limit differs.
- **Lane width.** 3.5 m is an assumption for quantities and sketches. The road chapters of LTA's Civil Design
  Criteria are not publicly downloadable.
- **Road-specific peak hours.** TTC and WPS point to a list of roads with different peak hours on LTA.PROMPT,
  which needs a login; the general peak hours were used.
- **Bus-lane hours** come from OSM (`lanes:bus:conditional`), not from an LTA source.
- **Signal timings** are not public. The model uses netconvert's gap-actuated plan for the junction layout,
  including a permissive (filter) northbound right turn in the main phase; the real controller is adaptive.
- **Turning counts and night demand** are not public (see README assumptions).
- **Bus-stop layout** (bay or kerbside) was not checked; stops are modelled as bays.
- **Document inconsistencies noticed, not resolved:** the April 2026 TTC preface says "Caution" signs were removed
  from advance warnings, but the App. II drawings still show them (three signs per Table 3-4 were used); TTC
  App. II Table 18 gives an end taper of 20 m at 50 km/h while Table 3-7 asks for at least 30 m on major arterials
  (the larger value governs here; at 60 km/h Table 18 gives 40 m); the water-filled barricade height for other
  roads differs between cl. 4-10.1 and the p30 summary (not used).
- **Side roads and driveways** were checked once against a separate OSM extract (all highway types, fetched from
  the same Overpass endpoint on 2026-11-08 UTC, not committed); the README lists the accesses found inside the work zones.
- **The 3-cycle trigger** of WPS cl. 6.11.2(2) was not evaluated; only the 200 m tailback trigger was.
- Appendix II pages carry no printed page number in the copy read; they are cited by PDF page.
