# sg-road-works-staging

Planning-stage staging, temporary traffic management (TTM), traffic impact and schedule for a hypothetical
resurfacing and utility-duct scheme at the Upper Thomson Road / Ang Mo Kio Avenue 1 junction, Singapore.

> **Personal desk study on public data.** This is not an LTA project, not a submitted traffic control plan and not
> engineering advice. The scope of works is invented for practice; the road layout comes from OpenStreetMap, the
> traffic calibration from LTA DataMall speed bands, and the TTM dimensions from LTA's published codes of practice.
> Results and design values in this README are filled in from files in `results/` by `scripts/render_readme.py`, and
> `tests/test_results.py` fails if they disagree; clause numbers, dates and stop codes are typed by hand.

**What was found** (one junction, simulated, with an assumed night demand):

- Four one-lane night closures and a marking phase: 5 + 2 + 3 + 3 + 6 shifts on site, 59 working shifts with the approval lead times.
- At 30% of the AM peak demand, the closures add at most 1.4 s per car (upper 95% bound) and no run reaches the
  200 m tailback at which the code requires the lane to be reopened.
- The southbound fast-lane closure P1 has the least margin: every run breaches the 200 m trigger at 80% of AM demand, none at 60% (10 seeds each).
- Main limits: the night demand is assumed, not counted; the AM demand is inferred from two speed-band links; signal
  timings are not the real ones; nothing was checked on site.

![site plan](figures/site_plan.png)

## Scheme and phasing

Assumed scope: mill and resurface the Upper Thomson Road (UTR) approaches and exits at the junction, lay a utility
duct across the southbound approach, renew the signal detector loops and re-mark. Speed limit 60 km/h
(OSM). All carriageway work is **short-term, night-only, one lane at a time**, with the lane reopened at the end of
each shift (TTC cl. 3-9.1(2); WPS cl. 6.9.1). Slip roads always stay open (WPS cl. 6.9.2).

| Phase | Where | Lane closed (simulated stage) | Work area | Resurfacing | Shifts |
|---|---|---|---|---|---|
| P1 | UTR southbound approach, at the stop line | fast lane (duct crossed one lane per stage) | 30 m | 525 m² + 10.5 m duct trench | 5 |
| P2 | UTR northbound approach, right-turn pocket | offside right-turn lane | 35 m | 612 m² | 2 |
| P3 | UTR northbound exit, after the junction | kerb lane; stop 56011 moved past the end taper | 100 m | 1,050 m² | 3 |
| P4 | UTR southbound exit, after the slip-road merge | kerb lane (a bus lane in peak hours); stop 53099 moved | 100 m | 1,050 m² | 3 |
| P5 | all arms | mobile: markings, loop reinstatement and testing, close-out | – | – | 6 |

Total resurfacing 3,238 m², asphalt 162 m³ at the
minimum mill-and-patch thickness (WPS cl. 8.2.2), 225 cones and 18
advance warning signs over the four layouts. Lane width (3.5 m) and the production rate
(450 m² per shift) are illustrative assumptions, not sourced; no costs are given.

## Temporary traffic management

![TTM layouts](figures/ttm_layouts.png)

Dimensions at 60 km/h, each read from the April 2026 *Code of Practice for Traffic Control at
Work Zone* (TTC) or the June 2025 *Code of Practice for Works on Public Streets* (WPS); clauses, pages and the
retrieval record are in [docs/sources.md](docs/sources.md).

| Item | Value | Source |
|---|---|---|
| Merging taper | 80 m | TTC Table 3-3 |
| Longitudinal safety buffer | 20 m | TTC Table 3-1 |
| Lateral safety buffer, desirable / absolute | 0.5 / 0.3 m | TTC Table 3-2 |
| Advance signs before the taper (1st / 2nd / 3rd) | 320 / 240 / 160 m | TTC Table 3-6 |
| End taper (larger of App. II Table 18 and the 1:10 / 30 m rule) | 40 m | TTC Table 3-7, App. II |
| Cone spacing, taper / activity zone | 3 / 6 m | TTC p30 summary |
| "Coming your way" sign before works | 7 days | TTC App. II |
| No lane occupation in peak hours (Mon–Sat) | 06:00-09:30, 17:00-20:00 | WPS cl. 6.10.1 |
| Reopen the lane if the tailback exceeds | 200 m | WPS cl. 6.11.2 |

In the model the merging taper stays open (vehicles merge along it) and the lane is closed over the buffer and the
work area. P3 and P4 start their taper after the junction, as in the TTC Appendix II "slow lane after a
T-junction" arrangement, and carry advance signs with arrow plates on both feeding approaches (TTC Table 3-5).

## Traffic impact (SUMO)

**Model.** SUMO 1.28.0 network built by netconvert from the OSM extract (left-hand traffic, junction cluster
joined, turn lanes from OSM `turn:lanes`, lane connections of three approach edges corrected by hand). Signals: netconvert's gap-actuated
plan. Kerbside bus lanes from OSM are bus-only in the AM window. Scheduled buses on all six turning movements use the
DataMall service frequencies; stops are modelled as bays with a 20 s dwell.

**Calibration (AM peak).** Approach flows were swept until the simulated stop-to-stop speed matched the median AM
speed-band speed from the public monitor repository (weekday mornings, 16–23 October 2026):

| Link | Observed AM speed | Calibrated approach flow | Simulated speed (20 seeds) |
|---|---|---|---|
| UTR southbound, stop 56019 → 53099 | 30.2 km/h | 2,821 veh/h | 30.1 km/h |
| UTR northbound, stop 53091 → 56011 | 48.7 km/h | 1,314 veh/h | 48.8 km/h |

Ang Mo Kio Avenue 1 was given the northbound flow per lane (789 veh/h); turning splits follow the
stop-line lane allocation. The flows were fitted in three passes (southbound, northbound, southbound again,
because the actuated signal shares green between them) with 10 seeds per point. The southbound
speed is weakly identified: from about the calibrated flow upward the simulated speed stays near
29.8 km/h because the queue leaves the model, so the observed speed only bounds the southbound
demand from below and the AM rows below describe an approach at or over capacity.

**Night window.** Car demand at night is not observed. The 22:00–23:00 hour (the busiest hour of a
22:00–05:00 shift) is assumed to carry 30% of the calibrated AM demand, with a sweep
from 20% to 80%. Buses run at the after-19:00 frequencies.

**Runs.** Each phase is compared with the baseline run that used the same seed (common random numbers);
20 paired seeds per phase and window, a 300 s warm-up and a
30-minute measured period. Delay = time loss + waiting time before entering the network.
Tailback = longest queue on any approach in the measured period: from the downstream end of a lane back to the rear of
the last halted vehicle, followed only while the gap between vehicles is at most 20 m, chained over full edges and
extended by the vehicles waiting at the model boundary. Buses standing in a bay do not count.

![impacts](figures/impacts.png)

| Phase | Window | Change in car delay, s/veh (95% CI) | Change in bus travel time, s | Max tailback, m | Runs over 200 m |
|---|---|---|---|---|---|
| baseline | night | 14.1 s/veh | – | 28 | 0% |
| P1 | night | +1.0 (0.7 to 1.2) | +0.2 | 41 | 0% |
| P2 | night | +0.1 (-0.2 to 0.3) | -0.2 | 27 | 0% |
| P3 | night | -0.0 (-0.2 to 0.1) | -0.7 | 28 | 0% |
| P4 | night | +1.1 (0.8 to 1.4) | -0.6 | 40 | 0% |
| baseline | AM peak | 99.0 s/veh | – | 627 | 100% |
| P1 | AM peak* | +565.0 (548.6 to 581.3) | +2.2 | 2,012 | 100% |
| P2 | AM peak* | +107.4 (98.9 to 115.9) | +31.8 | 953 | 100% |
| P3 | AM peak* | -0.6 (-6.2 to 5.0) | -0.5 | 618 | 100% |
| P4 | AM peak* | +12.6 (7.9 to 17.3) | +2.4 | 678 | 100% |

\* Counterfactual: lane occupation in peak hours is not permitted (WPS cl. 6.10.1); these rows show why.

**Recommended windows.**
- All four closures are planned for night shifts only. At the assumed night demand no run of any phase exceeded the
  200 m trigger, and the upper 95% bound of the extra delay is at most 1.4 s per car.
- The margin depends on the night demand. In the night sweep (10 seeds per point) the
  southbound fast-lane closure P1 stays under the trigger up to 60% of AM demand and
  breaches it at 80% (100% of runs); P2, P3 and P4 did not breach up to
  80%, but the largest single run came to 178 m. A night count before P1 is needed to check the assumed 30%.
- In the AM peak the junction is already over the trigger without works (100% of runs, mean
  maximum tailback 627 m), so it is a "demand at peak > capacity" case
  (TTC Summary of Design Considerations): no peak-hour occupation, and no long-term closure without temporary
  widening. Holding P1 into the peak would add 565 s per car and 1,385 m of
  tailback (paired means); P2 would add 107 s per car and 32 s per bus.
- P4 closes the bus lane: at night it lengthens the longest queue by 12 m on
  average (paired; P1: 13 m), and stop 53099 must move past the end taper; bus operators need notice (WPS cl. 4.6.3).
- Milling and breaking are noisy; residential streets join the modelled roads (OSM: Jalan Leban, Jalan Tambur), and WPS cl. 6.10.4 bars noisy night work in
  residential areas. The noisy activities need NEA's decision before the night plan is fixed; if they are moved to the
  day, the off-peak demand must first be counted, because this study has no off-peak data.

## Schedule

![Gantt](figures/gantt.png)

Critical path: A > D > P1 > P2 > P3 > P4 > P5, **59 working shifts** from the start of design to
close-out, of which 19 are on site. Zero-float activities: A, B, D, E, F, P1, P2, P3, P4, P5; the consultation
chain and the loop notice end on the same shift. The pre-works lead times dominate: in-principle consultation
(WPS cl. 3.1.2), the six-week detector-loop notice (WPS cl. 8.6.2, taken as 30 shifts at five per week) and
the "coming your way" notice. The waiver for occupation that affects two directions (WPS cl. 6.9.5) has
22 shifts of float. Durations of the works phases come from the quantities and the illustrative
production rate.

## Stakeholder and public-relations checklist

- [ ] In-principle consultation with LTA (bus operation and a junction are affected) — WPS cl. 3.1.2(e)
- [ ] Waiver request with a traffic impact assessment for P3/P4 (two directions affected) — WPS cl. 6.9.4–6.9.5
- [ ] NEA permission; notify residents, grassroots organisations and other stakeholders before works — WPS cl. 6.10.2
- [ ] Notify NEA and LTA call centres for work between 7 pm and 7 am on weekdays, or at weekends and public holidays — WPS cl. 6.10.3
- [ ] Notify residents of the resurfacing dates — WPS cl. 8.1.6
- [ ] "Coming your way" signs on site at least 7 days before each phase — TTC App. II
- [ ] Bus operators for services on the six movements; temporary positions for stops 56011 (P3) and 53099 (P4) — WPS cl. 4.6.3
- [ ] Detector loops: notice to LTA six weeks ahead, reinstatement within 24 hours — WPS cl. 8.6.2, 8.6.5
- [ ] Footpaths kept open or replaced by an equivalent temporary path — WPS cl. 6.14.4
- [ ] Access to premises: OSM shows a service road and a driveway joining the northbound exit inside the P3 zone (ways 987083322 and 1271855860) and a service road on the kerb side of the P2 taper (way 633202452). Keep them usable (gap in the cones, escort) and confirm on site; neither code read here has a clause on driveway access, so this item is unsourced
- [ ] Reopen the lane at once if the tailback passes 200 m or traffic needs three cycles to clear — WPS cl. 6.11.2

## Reproduce

```
python -m venv .venv                           # Python 3.11
source .venv/bin/activate                      # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python scripts/build_network.py                # OSM extract -> network/ (committed)
python scripts/run_study.py all --workers 6    # calibration, paired runs, night sweep -> results/
python scripts/analyse.py && python scripts/figures.py && python scripts/count_tests.py && python scripts/render_readme.py
python -m pytest -q && python tests/mutate.py
```

`scripts/extract_lta.py` re-downloads the DataMall-derived rows from the monitor repository at the pinned commit;
CI does not need the network and runs the tests on the committed files only.

## Tests

63 tests (TTM rule values and layout arithmetic, phase invariants such as one closed lane and open slip roads,
CPM against a hand-worked network, metric arithmetic, seed pairing, README and results regeneration, a SUMO smoke run).
Mutation test of the suite (`tests/mutate.py`, single-substitution mutants that compile): first run
24/28 killed; after strengthening the tests and adding mutants for the queue measure 31/31 killed.

## Limitations

- One junction, short runs: 30 measured minutes after a 300 s warm-up, 20
  paired seeds per case, 10 per sweep point and 10 per calibration point.
- Calibration uses two speed-band links only; speed bands are coarse (10 km/h) and the southbound target is only a
  lower bound on demand. Turning splits, the Ang Mo Kio Avenue 1 flow, the night demand and the dwell time are
  assumptions. Downstream junctions are outside the model, so queues leaving it are counted as boundary backlog.
- Signal timings are not public; the actuated plan adapts to the closures, which a fixed plan would not.
- The three-cycle trigger of WPS cl. 6.11.2 was not evaluated; PM peak and day off-peak were not modelled (no data).
- Speed limit, bus-lane hours and lane widths come from OSM or assumptions; see [docs/sources.md](docs/sources.md).
- The simulated speeds in the calibration table are a fit check on the two links used for fitting, not an independent
  validation.
- P1 and P2 end at the stop line, so the standard end taper in the layouts and the cone count would fall inside the
  junction; a real plan needs a site-specific arrangement there. The model closes the lane up to the stop line only.
- The waiver of WPS cl. 6.9.5 is planned for P3 and P4 only, because two approaches feed those closures. Cl. 6.9.4 names
  traffic junctions as its example, and P1 and P2 end at the stop line, so LTA could ask for the waiver there too. The
  request is planned to finish on shift 25 and P1 starts after shift 40, so the total length would not change.
- Only the representative stage of each phase was simulated (for example the fast-lane stage of the duct crossing);
  the mobile phase P5 was not simulated.

## Data and licences

Code: MIT; data terms are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Road data © OpenStreetMap contributors, ODbL; `network/` is a derived database under ODbL. DataMall-derived
values: Singapore Open Data Licence v1.0 (attribution in [docs/sources.md](docs/sources.md)). The LTA codes of
practice are not redistributed.
