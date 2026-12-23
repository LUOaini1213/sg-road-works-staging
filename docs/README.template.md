# sg-road-works-staging

Planning-stage staging, temporary traffic management (TTM), traffic impact and schedule for a hypothetical
resurfacing and utility-duct scheme at the Upper Thomson Road / Ang Mo Kio Avenue [[1]] junction, Singapore.

> **Personal desk study on public data.** This is not an LTA project, not a submitted traffic control plan and not
> engineering advice. The scope of works is invented for practice; the road layout comes from OpenStreetMap, the
> traffic calibration from LTA DataMall speed bands, and the TTM dimensions from LTA's published codes of practice.
> Results and design values in this README are filled in from files in `results/` by `scripts/render_readme.py`, and
> `tests/test_results.py` fails if they disagree; clause numbers, dates and stop codes are typed by hand.

**What was found** (one junction, simulated, with an assumed night demand):

- Four one-lane night closures and a marking phase: {{schedule.json:activities.P1.dur}} + {{schedule.json:activities.P2.dur}} + {{schedule.json:activities.P3.dur}} + {{schedule.json:activities.P4.dur}} + {{schedule.json:activities.P5.dur}} shifts on site, {{schedule.json:length_shifts}} working shifts with the approval lead times.
- At {{assumptions.json:night_fraction|pct}} of the AM peak demand, the closures add at most {{traffic_summary.json:night_max_delay_hi|.1f}} s per car (upper [[95%]] bound) and no run reaches the
  {{traffic_summary.json:trigger_m}} m tailback at which the code requires the lane to be reopened.
- The southbound fast-lane closure [[P1]] has the least margin: every run breaches the {{traffic_summary.json:trigger_m}} m trigger at {{traffic_summary.json:night_sweep.P1.first_breach_fraction|pct}} of AM demand, none at {{traffic_summary.json:night_sweep.P1.highest_ok_fraction|pct}} ({{traffic_summary.json:sweep_seeds}} seeds each).
- Main limits: the night demand is assumed, not counted; the AM demand is inferred from two speed-band links; signal
  timings are not the real ones; nothing was checked on site.

![site plan](figures/site_plan.png)

## Scheme and phasing

Assumed scope: mill and resurface the Upper Thomson Road (UTR) approaches and exits at the junction, lay a utility
duct across the southbound approach, renew the signal detector loops and re-mark. Speed limit {{assumptions.json:speed_limit_kmh}} km/h
(OSM). All carriageway work is **short-term, night-only, one lane at a time**, with the lane reopened at the end of
each shift ([[TTC cl. 3-9.1(2); WPS cl. 6.9.1]]). Slip roads always stay open ([[WPS cl. 6.9.2]]).

| Phase | Where | Lane closed (simulated stage) | Work area | Resurfacing | Shifts |
|---|---|---|---|---|---|
| [[P1]] | UTR southbound approach, at the stop line | fast lane (duct crossed one lane per stage) | {{ttm_layouts.json:phases.P1.work_area_m}} m | {{quantities.json:P1.resurfacing_m2|,.0f}} m² + {{quantities.json:P1.duct_trench_m|.1f}} m duct trench | {{schedule.json:activities.P1.dur}} |
| [[P2]] | UTR northbound approach, right-turn pocket | offside right-turn lane | {{ttm_layouts.json:phases.P2.work_area_m}} m | {{quantities.json:P2.resurfacing_m2|,.0f}} m² | {{schedule.json:activities.P2.dur}} |
| [[P3]] | UTR northbound exit, after the junction | kerb lane; stop [[56011]] moved past the end taper | {{ttm_layouts.json:phases.P3.work_area_m}} m | {{quantities.json:P3.resurfacing_m2|,.0f}} m² | {{schedule.json:activities.P3.dur}} |
| [[P4]] | UTR southbound exit, after the slip-road merge | kerb lane (a bus lane in peak hours); stop [[53099]] moved | {{ttm_layouts.json:phases.P4.work_area_m}} m | {{quantities.json:P4.resurfacing_m2|,.0f}} m² | {{schedule.json:activities.P4.dur}} |
| [[P5]] | all arms | mobile: markings, loop reinstatement and testing, close-out | – | – | {{schedule.json:activities.P5.dur}} |

Total resurfacing {{quantities.json:total.resurfacing_m2|,.0f}} m², asphalt {{quantities.json:total.asphalt_m3|.0f}} m³ at the
minimum mill-and-patch thickness ([[WPS cl. 8.2.2]]), {{quantities.json:total.cones}} cones and {{quantities.json:total.advance_signs}}
advance warning signs over the four layouts. Lane width ({{assumptions.json:lane_width_m}} m) and the production rate
({{assumptions.json:resurfacing_rate}} m² per shift) are illustrative assumptions, not sourced; no costs are given.

## Temporary traffic management

![TTM layouts](figures/ttm_layouts.png)

Dimensions at {{ttm_layouts.json:speed_kmh}} km/h, each read from the April [[2026]] *Code of Practice for Traffic Control at
Work Zone* (TTC) or the June [[2025]] *Code of Practice for Works on Public Streets* (WPS); clauses, pages and the
retrieval record are in [docs/sources.md](docs/sources.md).

| Item | Value | Source |
|---|---|---|
| Merging taper | {{ttm_layouts.json:phases.P1.taper_m}} m | [[TTC Table 3-3]] |
| Longitudinal safety buffer | {{ttm_layouts.json:phases.P1.longitudinal_buffer_m}} m | [[TTC Table 3-1]] |
| Lateral safety buffer, desirable / absolute | {{ttm_layouts.json:phases.P1.lateral_buffer_desirable_m}} / {{ttm_layouts.json:phases.P1.lateral_buffer_absolute_m}} m | [[TTC Table 3-2]] |
| Advance signs before the taper ([[1st / 2nd / 3rd]]) | {{assumptions.json:rules.sign_distance_m.60.0}} / {{assumptions.json:rules.sign_distance_m.60.1}} / {{assumptions.json:rules.sign_distance_m.60.2}} m | [[TTC Table 3-6]] |
| End taper (larger of App. II Table [[18]] and the [[1:10]] / {{assumptions.json:rules.end_taper_min_m}} m rule) | {{ttm_layouts.json:phases.P1.end_taper_m}} m | [[TTC Table 3-7, App. II]] |
| Cone spacing, taper / activity zone | {{assumptions.json:rules.cone_spacing_m.taper}} / {{assumptions.json:rules.cone_spacing_m.activity}} m | [[TTC p30 summary]] |
| "Coming your way" sign before works | {{assumptions.json:rules.coming_your_way_days}} days | [[TTC App. II]] |
| No lane occupation in peak hours (Mon–Sat) | {{assumptions.json:rules.peak_hours.0}}, {{assumptions.json:rules.peak_hours.1}} | [[WPS cl. 6.10.1]] |
| Reopen the lane if the tailback exceeds | {{assumptions.json:rules.tailback_trigger_m}} m | [[WPS cl. 6.11.2]] |

In the model the merging taper stays open (vehicles merge along it) and the lane is closed over the buffer and the
work area. [[P3]] and [[P4]] start their taper after the junction, as in the TTC Appendix II "slow lane after a
T-junction" arrangement, and carry advance signs with arrow plates on both feeding approaches ([[TTC Table 3-5]]).

## Traffic impact (SUMO)

**Model.** SUMO [[1.28.0]] network built by netconvert from the OSM extract (left-hand traffic, junction cluster
joined, turn lanes from OSM `turn:lanes`, lane connections of three approach edges corrected by hand). Signals: netconvert's gap-actuated
plan. Kerbside bus lanes from OSM are bus-only in the AM window. Scheduled buses on all six turning movements use the
DataMall service frequencies; stops are modelled as bays with a {{assumptions.json:bus_dwell_s}} s dwell.

**Calibration (AM peak).** Approach flows were swept until the simulated stop-to-stop speed matched the median AM
speed-band speed from the public monitor repository (weekday mornings, [[16–23]] October [[2026]]):

| Link | Observed AM speed | Calibrated approach flow | Simulated speed ({{assumptions.json:seeds}} seeds) |
|---|---|---|---|
| UTR southbound, stop [[56019]] → [[53099]] | {{assumptions.json:target_sb|.1f}} km/h | {{assumptions.json:q_sb|,.0f}} veh/h | {{assumptions.json:sim_sb|.1f}} km/h |
| UTR northbound, stop [[53091]] → [[56011]] | {{assumptions.json:target_nb|.1f}} km/h | {{assumptions.json:q_nb|,.0f}} veh/h | {{assumptions.json:sim_nb|.1f}} km/h |

Ang Mo Kio Avenue [[1]] was given the northbound flow per lane ({{assumptions.json:q_wb|,.0f}} veh/h); turning splits follow the
stop-line lane allocation. The flows were fitted in three passes (southbound, northbound, southbound again,
because the actuated signal shares green between them) with {{assumptions.json:calibration_seeds}} seeds per point. The southbound
speed is weakly identified: from about the calibrated flow upward the simulated speed stays near
{{assumptions.json:sb_plateau_kmh|.1f}} km/h because the queue leaves the model, so the observed speed only bounds the southbound
demand from below and the AM rows below describe an approach at or over capacity.

**Night window.** Car demand at night is not observed. The [[22:00–23:00]] hour (the busiest hour of a
[[22:00–05:00]] shift) is assumed to carry {{assumptions.json:night_fraction|pct}} of the calibrated AM demand, with a sweep
from {{assumptions.json:night_fraction_sweep.0|pct}} to {{assumptions.json:night_fraction_sweep.4|pct}}. Buses run at the after-[[19:00]] frequencies.

**Runs.** Each phase is compared with the baseline run that used the same seed (common random numbers);
{{traffic_summary.json:seeds}} paired seeds per phase and window, a {{assumptions.json:warmup_s}} s warm-up and a
{{assumptions.json:measure_min|.0f}}-minute measured period. Delay = time loss + waiting time before entering the network.
Tailback = longest queue on any approach in the measured period: from the downstream end of a lane back to the rear of
the last halted vehicle, followed only while the gap between vehicles is at most {{assumptions.json:queue_gap_m}} m, chained over full edges and
extended by the vehicles waiting at the model boundary. Buses standing in a bay do not count.

![impacts](figures/impacts.png)

| Phase | Window | Change in car delay, s/veh ([[95%]] CI) | Change in bus travel time, s | Max tailback, m | Runs over {{traffic_summary.json:trigger_m}} m |
|---|---|---|---|---|---|
| baseline | night | {{traffic_summary.json:night.baseline.car_delay_s|.1f}} s/veh | – | {{traffic_summary.json:night.baseline.max_tailback_m|.0f}} | {{traffic_summary.json:night.baseline.share_over_trigger|pct}} |
| [[P1]] | night | {{traffic_summary.json:night.P1.car_delay_s.mean|signed1}} ({{traffic_summary.json:night.P1.car_delay_s.lo|.1f}} to {{traffic_summary.json:night.P1.car_delay_s.hi|.1f}}) | {{traffic_summary.json:night.P1.bus_travel_time_s.mean|signed1}} | {{traffic_summary.json:night.P1.max_tailback_m_mean|.0f}} | {{traffic_summary.json:night.P1.share_over_trigger|pct}} |
| [[P2]] | night | {{traffic_summary.json:night.P2.car_delay_s.mean|signed1}} ({{traffic_summary.json:night.P2.car_delay_s.lo|.1f}} to {{traffic_summary.json:night.P2.car_delay_s.hi|.1f}}) | {{traffic_summary.json:night.P2.bus_travel_time_s.mean|signed1}} | {{traffic_summary.json:night.P2.max_tailback_m_mean|.0f}} | {{traffic_summary.json:night.P2.share_over_trigger|pct}} |
| [[P3]] | night | {{traffic_summary.json:night.P3.car_delay_s.mean|signed1}} ({{traffic_summary.json:night.P3.car_delay_s.lo|.1f}} to {{traffic_summary.json:night.P3.car_delay_s.hi|.1f}}) | {{traffic_summary.json:night.P3.bus_travel_time_s.mean|signed1}} | {{traffic_summary.json:night.P3.max_tailback_m_mean|.0f}} | {{traffic_summary.json:night.P3.share_over_trigger|pct}} |
| [[P4]] | night | {{traffic_summary.json:night.P4.car_delay_s.mean|signed1}} ({{traffic_summary.json:night.P4.car_delay_s.lo|.1f}} to {{traffic_summary.json:night.P4.car_delay_s.hi|.1f}}) | {{traffic_summary.json:night.P4.bus_travel_time_s.mean|signed1}} | {{traffic_summary.json:night.P4.max_tailback_m_mean|.0f}} | {{traffic_summary.json:night.P4.share_over_trigger|pct}} |
| baseline | AM peak | {{traffic_summary.json:am.baseline.car_delay_s|.1f}} s/veh | – | {{traffic_summary.json:am.baseline.max_tailback_m|.0f}} | {{traffic_summary.json:am.baseline.share_over_trigger|pct}} |
| [[P1]] | AM peak* | {{traffic_summary.json:am.P1.car_delay_s.mean|signed1}} ({{traffic_summary.json:am.P1.car_delay_s.lo|.1f}} to {{traffic_summary.json:am.P1.car_delay_s.hi|.1f}}) | {{traffic_summary.json:am.P1.bus_travel_time_s.mean|signed1}} | {{traffic_summary.json:am.P1.max_tailback_m_mean|,.0f}} | {{traffic_summary.json:am.P1.share_over_trigger|pct}} |
| [[P2]] | AM peak* | {{traffic_summary.json:am.P2.car_delay_s.mean|signed1}} ({{traffic_summary.json:am.P2.car_delay_s.lo|.1f}} to {{traffic_summary.json:am.P2.car_delay_s.hi|.1f}}) | {{traffic_summary.json:am.P2.bus_travel_time_s.mean|signed1}} | {{traffic_summary.json:am.P2.max_tailback_m_mean|.0f}} | {{traffic_summary.json:am.P2.share_over_trigger|pct}} |
| [[P3]] | AM peak* | {{traffic_summary.json:am.P3.car_delay_s.mean|signed1}} ({{traffic_summary.json:am.P3.car_delay_s.lo|.1f}} to {{traffic_summary.json:am.P3.car_delay_s.hi|.1f}}) | {{traffic_summary.json:am.P3.bus_travel_time_s.mean|signed1}} | {{traffic_summary.json:am.P3.max_tailback_m_mean|.0f}} | {{traffic_summary.json:am.P3.share_over_trigger|pct}} |
| [[P4]] | AM peak* | {{traffic_summary.json:am.P4.car_delay_s.mean|signed1}} ({{traffic_summary.json:am.P4.car_delay_s.lo|.1f}} to {{traffic_summary.json:am.P4.car_delay_s.hi|.1f}}) | {{traffic_summary.json:am.P4.bus_travel_time_s.mean|signed1}} | {{traffic_summary.json:am.P4.max_tailback_m_mean|.0f}} | {{traffic_summary.json:am.P4.share_over_trigger|pct}} |

\* Counterfactual: lane occupation in peak hours is not permitted ([[WPS cl. 6.10.1]]); these rows show why.

**Recommended windows.**
- All four closures are planned for night shifts only. At the assumed night demand no run of any phase exceeded the
  {{traffic_summary.json:trigger_m}} m trigger, and the upper [[95%]] bound of the extra delay is at most {{traffic_summary.json:night_max_delay_hi|.1f}} s per car.
- The margin depends on the night demand. In the night sweep ({{traffic_summary.json:sweep_seeds}} seeds per point) the
  southbound fast-lane closure [[P1]] stays under the trigger up to {{traffic_summary.json:night_sweep.P1.highest_ok_fraction|pct}} of AM demand and
  breaches it at {{traffic_summary.json:night_sweep.P1.first_breach_fraction|pct}} ({{traffic_summary.json:night_sweep.P1.first_breach_share|pct}} of runs); [[P2]], [[P3]] and [[P4]] did not breach up to
  {{assumptions.json:night_fraction_sweep.4|pct}}, but the largest single run came to {{traffic_summary.json:sweep_unbreached.largest_run_m|.0f}} m. A night count before [[P1]] is needed to check the assumed {{assumptions.json:night_fraction|pct}}.
- In the AM peak the junction is already over the trigger without works ({{traffic_summary.json:am.baseline.share_over_trigger|pct}} of runs, mean
  maximum tailback {{traffic_summary.json:am.baseline.max_tailback_m|.0f}} m), so it is a "demand at peak > capacity" case
  ([[TTC Summary of Design Considerations]]): no peak-hour occupation, and no long-term closure without temporary
  widening. Holding [[P1]] into the peak would add {{traffic_summary.json:am.P1.car_delay_s.mean|.0f}} s per car and {{traffic_summary.json:am.P1.max_tailback_m.mean|,.0f}} m of
  tailback (paired means); [[P2]] would add {{traffic_summary.json:am.P2.car_delay_s.mean|.0f}} s per car and {{traffic_summary.json:am.P2.bus_travel_time_s.mean|.0f}} s per bus.
- [[P4]] closes the bus lane: at night it lengthens the longest queue by {{traffic_summary.json:night.P4.max_tailback_m.mean|.0f}} m on
  average (paired; [[P1]]: {{traffic_summary.json:night.P1.max_tailback_m.mean|.0f}} m), and stop [[53099]] must move past the end taper; bus operators need notice ([[WPS cl. 4.6.3]]).
- Milling and breaking are noisy; residential streets join the modelled roads (OSM: Jalan Leban, Jalan Tambur), and [[WPS cl. 6.10.4]] bars noisy night work in
  residential areas. The noisy activities need NEA's decision before the night plan is fixed; if they are moved to the
  day, the off-peak demand must first be counted, because this study has no off-peak data.

## Schedule

![Gantt](figures/gantt.png)

Critical path: {{schedule.json:critical_path_str}}, **{{schedule.json:length_shifts}} working shifts** from the start of design to
close-out, of which {{schedule.json:site_shifts}} are on site. Zero-float activities: {{schedule.json:zero_float_str}}; the consultation
chain and the loop notice end on the same shift. The pre-works lead times dominate: in-principle consultation
([[WPS cl. 3.1.2]]), the six-week detector-loop notice ([[WPS cl. 8.6.2]], taken as {{schedule.json:activities.D.dur}} shifts at five per week) and
the "coming your way" notice. The waiver for occupation that affects two directions ([[WPS cl. 6.9.5]]) has
{{schedule.json:activities.C.float}} shifts of float. Durations of the works phases come from the quantities and the illustrative
production rate.

## Stakeholder and public-relations checklist

- [ ] In-principle consultation with LTA (bus operation and a junction are affected) — [[WPS cl. 3.1.2(e)]]
- [ ] Waiver request with a traffic impact assessment for [[P3]]/[[P4]] (two directions affected) — [[WPS cl. 6.9.4–6.9.5]]
- [ ] NEA permission; notify residents, grassroots organisations and other stakeholders before works — [[WPS cl. 6.10.2]]
- [ ] Notify NEA and LTA call centres for work between [[7 pm and 7 am]] on weekdays, or at weekends and public holidays — [[WPS cl. 6.10.3]]
- [ ] Notify residents of the resurfacing dates — [[WPS cl. 8.1.6]]
- [ ] "Coming your way" signs on site at least {{assumptions.json:rules.coming_your_way_days}} days before each phase — [[TTC App. II]]
- [ ] Bus operators for services on the six movements; temporary positions for stops [[56011]] ([[P3]]) and [[53099]] ([[P4]]) — [[WPS cl. 4.6.3]]
- [ ] Detector loops: notice to LTA six weeks ahead, reinstatement within [[24]] hours — [[WPS cl. 8.6.2, 8.6.5]]
- [ ] Footpaths kept open or replaced by an equivalent temporary path — [[WPS cl. 6.14.4]]
- [ ] Access to premises: OSM shows a service road and a driveway joining the northbound exit inside the [[P3]] zone (ways [[987083322]] and [[1271855860]]) and a service road on the kerb side of the [[P2]] taper (way [[633202452]]). Keep them usable (gap in the cones, escort) and confirm on site; neither code read here has a clause on driveway access, so this item is unsourced
- [ ] Reopen the lane at once if the tailback passes {{traffic_summary.json:trigger_m}} m or traffic needs three cycles to clear — [[WPS cl. 6.11.2]]

## Reproduce

```
python -m venv .venv                           # Python [[3.11]]
source .venv/bin/activate                      # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python scripts/build_network.py                # OSM extract -> network/ (committed)
python scripts/run_study.py all --workers [[6]]    # calibration, paired runs, night sweep -> results/
python scripts/analyse.py && python scripts/figures.py && python scripts/count_tests.py && python scripts/render_readme.py
python -m pytest -q && python tests/mutate.py
```

`scripts/extract_lta.py` re-downloads the DataMall-derived rows from the monitor repository at the pinned commit;
CI does not need the network and runs the tests on the committed files only.

## Tests

{{tests.json:collected}} tests (TTM rule values and layout arithmetic, phase invariants such as one closed lane and open slip roads,
CPM against a hand-worked network, metric arithmetic, seed pairing, README and results regeneration, a SUMO smoke run).
Mutation test of the suite (`tests/mutate.py`, single-substitution mutants that compile): first run
{{mutation_first_run.json:killed}}/{{mutation_first_run.json:mutants}} killed; after strengthening the tests and adding mutants for the queue measure {{mutation.json:killed}}/{{mutation.json:mutants}} killed.

## Limitations

- One junction, short runs: {{assumptions.json:measure_min|.0f}} measured minutes after a {{assumptions.json:warmup_s}} s warm-up, {{traffic_summary.json:seeds}}
  paired seeds per case, {{traffic_summary.json:sweep_seeds}} per sweep point and {{assumptions.json:calibration_seeds}} per calibration point.
- Calibration uses two speed-band links only; speed bands are coarse ([[10]] km/h) and the southbound target is only a
  lower bound on demand. Turning splits, the Ang Mo Kio Avenue [[1]] flow, the night demand and the dwell time are
  assumptions. Downstream junctions are outside the model, so queues leaving it are counted as boundary backlog.
- Signal timings are not public; the actuated plan adapts to the closures, which a fixed plan would not.
- The three-cycle trigger of [[WPS cl. 6.11.2]] was not evaluated; PM peak and day off-peak were not modelled (no data).
- Speed limit, bus-lane hours and lane widths come from OSM or assumptions; see [docs/sources.md](docs/sources.md).
- The simulated speeds in the calibration table are a fit check on the two links used for fitting, not an independent
  validation.
- [[P1]] and [[P2]] end at the stop line, so the standard end taper in the layouts and the cone count would fall inside the
  junction; a real plan needs a site-specific arrangement there. The model closes the lane up to the stop line only.
- The waiver of [[WPS cl. 6.9.5]] is planned for [[P3]] and [[P4]] only, because two approaches feed those closures. [[Cl. 6.9.4]] names
  traffic junctions as its example, and [[P1]] and [[P2]] end at the stop line, so LTA could ask for the waiver there too. The
  request is planned to finish on shift {{schedule.json:activities.C.ef}} and [[P1]] starts after shift {{schedule.json:activities.P1.es}}, so the total length would not change.
- Only the representative stage of each phase was simulated (for example the fast-lane stage of the duct crossing);
  the mobile phase [[P5]] was not simulated.

## Data and licences

Code: MIT; data terms are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Road data © OpenStreetMap contributors, ODbL; `network/` is a derived database under ODbL. DataMall-derived
values: Singapore Open Data Licence v[[1.0]] (attribution in [docs/sources.md](docs/sources.md)). The LTA codes of
practice are not redistributed.
