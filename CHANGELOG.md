# Changelog

## [0.30.1] - 2026-12-18 (batch 41b)
- Photos: control room after the trunking (doc 05) and the flue gas analyser at the service (doc 16); EXIF/GPS stripped.

## [0.30.0] - 2026-12-18 (batch 41)
- Gauge box clamp order recorded (doc 04, understairs YAML comment). `heating_plant_alerts.yaml`: short-cycling alert names a **phantom call (F23)** when the underfloor is calling with its pump off; manifold temperatures to 1 dp; the boiler cold point ignores readings below 0.3 bar (a boiler drained for a service no longer fires "pressure falling").
- `cylinder_inlet_floor_trend.yaml`: a night only counts if the inlet is back within 0.5 bar of expected at 05:00 (a held-up night no longer fires the drift alert).
- Understairs firmware **v4.8** (`config/esphome/understairs-monitor.yaml`): clamp on two turns (scale 2.5), flow-bar transducer (GPIO4) and cooker clamp (GPIO2) enabled; wiring notes for the 6 m USB supply and the flow-bar zero.
- Tools: tundish, tundish2, floor, proxy2 (pump-hour stand-in validated: relay + 1.8 h), fga2 (service afternoon timeline), bleed, now16, fri18b.
- Docs: 04 (vents ruled out, service drain, sensor zero offset, bleed, flow-bar transducer, gauge box layout, pump-hour backup, halves test A-B-B-A), 05 (relief valve timeline, plumber's view, two inlet false alerts fixed, mains sensor checked), 10 (board moved, v4.8), 15 (three alerts corrected, orphaned automations removed), 16 §14 (annual service and flue gas, phantom calls measured), 24 §8 (a silent radiator valve, an overshooting room, Play room evenings). Journal 16-18 Dec. README status and short version.

## [0.29.0] - 2026-12-15 (batch 40)
- New packages: `fdd_f24_f25.yaml` v1.2 (F24/F25 live), `boiler_cycling.yaml` v1.1 (burn classes), `data_quality.yaml` v1.2 (plausibility monitor); cards for both. `plant_use_cases.yaml` v8.4 (radiator zones at or above setpoint excluded; the one-off 13 Dec reseed removed from the repo copy). `heating_plant_alerts.yaml`: hot water alerts on IN5/IN6, not the RAMSES relay state.
- Tools: tue15, relaylag, relayrf2, f26b, playtrial, playroom_air, cylloss2.
- Docs: 04 (vent-cap nights 1-2, air check retired), 05 (standing loss by a quiet window, hot water relay radio), 15 (alerts off the radio, F24/F25, data-quality monitor), 24 (Lounge weekday, a genuine radiator share, zones at setpoint sized, Play room trial), 25 (baseline live). README status and config map.

## [0.28.0] - 2026-12-14 (batch 39)
- `plant_use_cases.yaml` **v8.3**: gas from the smart meter's actual kWh (v6), shared minutes split per minute between the circuits calling (v7, checked against a half-hourly regression), underfloor zones scaled to actual underfloor gas, radiator zones by TRV demand with hub names at runtime (v8), midnight carry-over fix (v8.3). Cards v4 (radiator zones table, meter-based totals).
- `leak_tracking.yaml` **v5**: UFH pump hours 24 h, expected loss from pump hours and the residual; report puts weather and heating hours first; duplicate change-weighted outside-mean sensor removed. New `leak-card.yaml`.
- `tools/test0.py` **v2**: the 1.2 bar basis now scales the difference (v1 scaled absolute pressures; verdict unchanged). New tools: `splitfit.py`, `singlezone.py`, `burnend.py`, `relaycost.py`, `leakfix.py`, `dose2.py`, `zonefp2.py`, `vessel.py`.
- Docs: 04 addendum (method error, leak vs underfloor hot flow, zone fingerprint, elimination order), 23 §6 (gas split v6-v8.3), 24 (recovery corrected to ~0.8-0.9 K/h, who uses the underfloor gas, recommendations under revision), **new 25** (boiler cycling baseline, relay trial reopened). README findings, status (14 Dec), maps.

## [0.27.0] - 2026-12-13 (batch 38)
- Understairs firmware **v4.4**: + "UFH Primary Flow Temperature" (GPIO7, 10k pull-up fed from GPIO15 held high); live copy in `config/esphome/understairs-monitor.yaml`.
- New packages: `plant_ufh_primary.yaml` (v4: mixing fraction, primary pipe loss, primary hot, 10-min slope, UFH zone valve suspect; radiators from the RAMSES relay, not IN8), `plant_use_cases.yaml` (v5: gas by circuit and underfloor zone in kWh and £ with week/month/quarter totals, pasteurisation, UFH pump without heat, top-up detector), `plant_fdd_f23.yaml` (phantom underfloor call, FDD F23 / A051).
- `heating_plant_alerts.yaml`: "zone calling but not warming" held for 6 h after a controller returns to Auto (new `input_datetime.heating_mode_restored` + recorder automation).
- Dashboards: `ufh-manifold-card.yaml` v3 (primary, mixing fraction, pipe loss, zone valve suspect); new `plant-use-cases-cards.yaml`.
- New docs 23 (primary probe, mixing, condensing by circuit, gas split) and 24 (room thermal performance and heating strategy). Addenda: doc 04 (two sealed-manifold runs, passing isolating valve proven, cold-day test: leak only when the underfloor runs, leak vs heating hours, vent-cap test), doc 05 (left zone valve passing since at least 2 Dec), doc 15 (recovery hold).
- `tools/`: ten read-only analysis scripts (sealtest, primary, condense, usecases, insight, lagcheck, test0, cooldown, heatloss3, schedinfer).
- README: short version, status (13 Dec), points badge 31, repository map.

## [0.26.1] - 2026-12-10 (batch 36, photos)
- 14 photos and screenshots (location data stripped, resized): transducer commissioning (7 Dec), drain cock and reducer, magnetite, manifold joints and air vents (doc 04); left zone valve label and head off (doc 05); loft lagging (doc 20, new addendum: lagging completed).

## [0.26.0] - 2026-12-10 (batch 35)
- **Doc 04:** block 2 verdict (Hall not singled out; correction of the 9 Dec "2×"), method lesson, gauge joint fix and first live readings, magnetite.
- **Doc 05:** left zone valve head-off test: body passes at its closed stop; rate vs reheats; safety (can't exceed the primary flow); inlet lagging first look.
- **Doc 10:** blocks ended; decision item moved to 11 Dec; card update. Journal 10 Dec.
- Config: `understairs-monitor.yaml` v4.3; `ufh-manifold-card.yaml` v2 (pressure rows + 48 h graph).

## [0.25.1] - 2026-12-09 (batch 34, repo review)
- Config: new package `plant_fdd_f21_f22.yaml` (FDD F21 zone valve letting by, per cylinder, alarm A048; F22 single-zone manifold overshoot, A049; UFH zones-calling count; daily on-time sensors).
- Review fixes: README short version (leak ~0.02-0.07 on a 1.2 bar basis, not heat-driven; starts per degree-day on cold vs mild days; flow 65 closed; Hall share not heat-driven); io-schedule valve abbreviation written in full; 0.23.0 cylinder entry marked as corrected.

## [0.25.0] - 2026-12-09 (batch 32, includes batch 31)
- **Doc 04:** Hall dose didn't scale (regression Hall term → 0); 1.2 bar pressure basis (Boyle) with table; the top-up can't be backed out; joint test and mains night checks; transducer commissioning (zero, noise, +0.0022 bar/K, sealed test must be cold and steady).
- **Doc 05:** standing-loss CORRECTION (both cylinders ~0.4-0.5 K/h, not right 3× faster); left zone valve letting by; tundish 12 days.
- **Doc 10:** single-zone rule table; Dining alone 54-153 min every morning; condensing cost; decision item.
- **Doc 20:** flow 65 °C closed (pass); KPIs since 3 Dec; control-room lagging return cool-down.
- Config: `understairs-monitor.yaml` v4.2 (transducer), `leak_tracking.yaml` v4 (1.2 bar basis). Tools: tue8, sweep8, cylloss, leftnight, wed9, wed9b, trials9, now9, jointloss; coolpts updated. README, journal.

## [0.24.0] - 2026-12-07 (batch 31)
- **Doc 10:** a one-zone day proves the low-flow overshoot (189 min above 60 °C, peak 65.8 °C within 1-2 K of boiler flow; control returns when other zones join); calling vs relay vs pump; boiler on a one-zone call; the room's response. Tools `mon7.py`, `hallcurve.py`.
- **Doc 04:** the Hall dose delivered. Journal and README.

## [0.23.0] - 2026-12-07 (batch 30)
- **Leak (doc 04):** block 1 first reading (Hall on, 0.053 bar/day vs 0.018-0.028 shut); quiet-spell regression (`tools/coolpts.py`): ~7× more loss per UFH hour with the Hall calling, not yet firm, artefact terms explained; Hall dose 7 Dec; transducer pin GPIO1.
- **Cylinders (doc 05):** standing loss left 0.15-0.17 vs right 0.43-0.51 K/h; reheat pressures hold flat (check valves fine); right expansion relief valve lifts at ~3.6 bar; inlet heat creep is convection; plumber brief revised (relief valve, lagging both sides, vessel pre-charge vs working pressure). Tools `rightcyl.py`, `reheatp.py`. *(standing-loss comparison corrected in 0.25.0: both ~0.4-0.5 K/h)*
- **Underfloor (doc 10):** pump 10 s after the actuators, RAMSES update rates, overlap 57 % with the Hall on, overshoot share 5.5 → 1.6 %, IO7 note corrected. Tool `sun6eve.py`.
- **Gas (doc 20):** condensing share baseline 62-73 %, gas during the Hall test, °F statistics housekeeping. Tool `sun6late.py`.
- README (where it stands, status rows), journal.

## [0.22.0] - 2026-12-06 (batch 29)
- **Leak (doc 04):** Hall test verdict "part" (0.018 bar/day shut, ~60 % less per UFH relay hour); an actuator override is not isolation (the Hall share needs heat or flow); look-back to 25 Nov (isolated day 0.001, weather r −0.64, weather-matched halving); night 3 0.028; Hall on/off blocks 6-10 Dec; manifold transducer and sealed test; plumber loop test hot and cold. New package `leak_tracking.yaml` (daily leak rate as a long-term statistic, morning report, reload-safe, rounded). Tools `lossnorm.py`, `leakhist.py`, `sun6.py`.
- **Underfloor (doc 10, 18):** overshoot causes (low flow on single-zone calls, restart slug), current bands, the pump follows the HCC80R, Saturday's relay/pump mismatch and the hub's run-on (Stage 3 baseline), the Evohome coupling research, no manifold bypass, what each bypass fixes, CP1 trial withdrawn, Utility open-loop trial parked, annotated manifold photo. Firmware `understairs-monitor.yaml` v3 (flashed 6 Dec). Tools `overshoot.py`, `bands.py`, `slug.py`, `whyfire.py`.
- **Alerts (doc 15):** digest split into two notifications (iOS payload limit; `heating_plant_alerts.yaml` updated, `tools/digest_split.py`); leak report.
- **Hot water (doc 05):** weekend windows to 11:30 on both hubs; a 32-minute right tundish discharge (11 events).
- README (status, where it stands, three findings), journal, commissioning tracker.

## [0.21.0] - 2026-12-04 (batch 28)
- **Understairs board commissioned:** firmware as flashed (manifold flow GPIO6 / return GPIO5, clamp on the whole HCC80R supply renamed "UFH Controller Supply Current" with a state text sensor, IO16 as a 3.3 V terminal, cooker and primary flow blocks disabled until fitted). New package `ufh_manifold.yaml` (5 alerts, while-pumping temperatures, pump hours/duty, flow max), card `ufh-manifold-card.yaml`, tools `ufhan.py` and `understairs_entity_rename.py`. Doc 10 rewritten (status, points, 4 Dec addendum), doc 08 row 12.
- **Alerts package:** manifold readings in the short-cycling and "zone not warming" alerts; digest Hot water and UFH lines (doc 15). 30 alerts.
- **plant_trends v7:** 24 h outside mean time-weighted (`average_step`); no "none" text states. `tools/fix_stats_outdoor_mean.py` recomputed the past statistics (doc 20).
- **Hot water:** cold feed helper step 0.1 and set from the measured mains; card shows measured mains, energy stored, last shower heat/cost; doc 14: 60 °C review and the 10:30 morning window.
- **Doc 05:** vessels fine, right tundish not over-pressure. **Doc 04:** Hall test night 1 and the Hall thermostat offset. **Doc 20:** biased mean, time-weighted condensing, balancing first; doc 16 note. README (status, points, findings, files) and journal.

## [0.20.1] - 2026-12-03 (batch 27)
- **Doc 20 addendum:** what the November changes did (gas in m³ against a 23.5 + 11.5 kWh/DD baseline: no measurable change, +3 % ± 4 %; flow 65 °C return peaks −3 K; loft lagging; the time-weighting lesson; the midnight carry-over in "today" counters); next no-cost steps (radiator balancing, stepped towel rail trim, flow 60 °C on hold because of the cylinders).
- **Doc 18:** next steps renumbered with balancing and the towel rail trim. Journal updated.

## [0.20.0] - 2026-12-03 (batch 26)
- **Understairs firmware rebuilt** from the live file for commissioning on 4 Dec: NTC open/short guards, clamp noise floors, "UFH Manifold Flow Too Hot" plausibility sensor, delta filters, debug removed, primary flow/return pre-wired on GPIO6/7.
- **Doc 10:** pump clamp moved to the pump's live core in the HCC80R (the pump shares a circuit at the consumer unit); cooker clamp at the CU by the electrician; primary flow probe added, primary return dropped as redundant (return-pipe loss = manifold return − boiler return); probe order (B3977, C3 curve); commissioning steps.
- **Doc 08:** understairs row updated. **Doc 20:** lagging part 2 and the tape on fittings logged as change points. README and journal updated.

## [0.19.1] - 2026-12-03 (batch 24)
- Doc 04 addendum: control night 0.044 bar/day (off/on confirms the underfloor side); Hall loop test started on the actuator alone (flow meter collar is a sleeve, not a valve); how it will be read; lesson on what a flow meter is. README status and journal updated.

## [0.19.0] - 2026-12-02 (batch 23)
- **Leak verdict:** the underfloor isolation test (30 Nov-2 Dec) stopped the loss, so the leak is on the underfloor side. Doc 04 addendum: the result, what the test clears and doesn't (zone valve, underfloor primary, pump group, manifold and loops), the reopening with no contraction drop (PE-X lesson), dark flow meter glasses, and the Hall loop test plan. README, findings table and project journal updated. Doc 20: 30 Nov-2 Dec excluded from gas judging.
- `.gitattributes`: YAML counted in the language bar, OpenSCAD marked vendored.

## [0.18.0] - 2026-12-01 (batch 22)
- **README restructured:** the short version now gives five headline results and where the project stands; the dated story moved to the new [docs/00 project journal](docs/00-project-journal.md).
- **Corrections:** points list brought up to date (opto inputs commissioned 17 Nov, spans verified, v3 states, IN8 role, retired diagnostics); 30 points and 25 alerts used consistently; boiler current and leak method descriptions; hot water estimate v4; the relief valve finding now notes the passing seat from 22 Nov; config table (superseded proposed file, new leak and gas card); doc 04 link to the removed pressure-peak package; doc 08 alert count.
- **Doc 09 Safety:** open safety items, including the boiler supply flex with no earth core.
- **Privacy:** the Octopus gas entity ID carried the meter serial and MPRN; replaced with a placeholder (`gas_meter_mprn`) in the YAML and in the repository history.
- Spelling: Centerstore (Center's cylinder range).

## [0.17.0] - 2026-12-01
- **Doc 19 verdict:** fixed (~96 % fewer drops); tidy build flashed 30 Nov (diagnostics retired, `flash_chip: mxic`, timestamped network log of API/Wi-Fi events); one reconnect since ("Buffer full"), logged.
- **Doc 04 addendum:**
  - leak tracker v4 (03:45 fallback, always corrected to 26 °C) and v6 (once-a-night guard via `recorded_at`);
  - 12-29 Nov backfill (data/night-pressure-2026-11-12_29.csv); water per top-up and leak volume;
  - zone correlation (Hall r 0.87) and why the circuits can't be split from data;
  - the underfloor isolation test (result 2 Dec); MagnaClean and the gas-pipe staining ruled out; the 1 Dec sensor dropout.
- **Doc 05 addendum:** inlet pattern; vessels idle below the manufacturer's 3.5 bar pre-charge with the supply at ~2.5; the meter blind spot; transmitters on pattress boxes; junction boxes closed and contact-checked.
- **Doc 20 addendum:** refit 16 Oct-29 Nov (11.4 kWh/DD + 24), wind rejected, the 23:00 bucket method, starts per degree-day (6.8 → 3.6-3.8 with pump P1), gas vs expected sensor, evaluation plan.
- **New doc 21:** eaves pipework and insulation plan. **New doc 22:** system volume (~225 L), radiator and underfloor schedule, the 8 L vessel check, inhibitor dose.
- **Config:** control-room tidy build; plant_trends.yaml v6; new dashboards/leak-and-gas-card.yaml.
- **Images:** summary and schedule graphics; transmitters, junction boxes and eaves photos (metadata stripped).

## [0.16.0] - 2026-11-29
- **Doc 19, test 2 result and test 3:** the heartbeat wasn't the fix; a 1 s heartbeat showed Home Assistant freezing 10-11 s every ~10 min (Android TV/ADB integration, disabled 29 Nov) and this board's own stalls overfilling its send queue; traffic-cut build (≈7 → ≈1.7 messages/s, same logic and entity names) on trial, first result 1 drop in 3.5 h; database 6.7 → 5.6 GB. Lessons.
- **Doc 16 §13:** pump P1 kept (one burn per radiator call); flow 65 °C kept (cylinders 60 °C, evening overshoot gone, condensing share 55 → ~67 %); UFH-only short calls left for HA control.
- **Doc 04 addendum:** relief valve ruled out (45 h dry tissue), UFH manifold dry (47 h), two nights at ~1.2 bar (~0.06 bar/day, not pressure-sensitive), coils and filling loop ruled out, remaining zones and tests, nightly leak tracker.
- **Doc 05 addendum:** tundish event 8 (end of a reheat, 3.56 bar steady).
- **New doc 20:** gas per degree-day baseline from long-term statistics; the energy integration's calorific value (76.6 vs 40.1 on the bill) corrected; condensing share. Data: data/gas-degree-days-2026-10-16_11-28.csv.
- **Doc 15 / config:** digest gains outside temperature, gas day, leak tracker, gas per degree-day; new package plant_trends.yaml; boiler_pressure_peak.yaml removed; recorder exclusions. Firmware: the 29 Nov traffic-cut build.

## [0.15.0] - 2026-11-27
- **Doc 04 addendum:** leak rate night to night at a fixed water temperature (~0.06 bar/day, apparently faster at higher pressure), why a within-night fit fails, 27 Nov top-up/bleed, full leak round (all dry), the shared discharge to the soil stack, next steps (copper tip, 3 nights at 1.3 bar, UFH isolation test).
- **Doc 05 addendum:** event 7 (idle, low pressure), the 7-event map, burner timing and backflow ruled out, kept separate from the heating leak.
- **Doc 19:** test 2, heartbeat vs sampling (from 27 Nov 09:13), with the 2026.11.1 caveat.
- **Doc 15 / alerts package:** "n/a" for unavailable sensors (short-cycling alert and digest), boiler-relay wording, UFH-only note.
- **Config:** control-room heartbeat build; alerts package 27 Nov.

## [0.14.0] - 2026-11-26
- **Doc 05 addendum:** six right tundish events; water hammer tested with temporary 20 ms peak-pressure sensors and ruled out; condensation ruled out; working theory a passing expansion relief valve seat (G3); right inlet falls to 0.75 bar under draw (strainer / pressure reducing valve for the plumber).
- **Doc 04 addendum:** leak rate after the 22 Nov top-up, nights 1-4 (0.05-0.07 bar/day; night 1 includes air release); top-up plan.
- **Doc 16 §12:** where the short burns come from: one-room radiator calls and relights, 48 s UFH pulses (no minimum on time on a zone valve relay), the upstairs radiator relay proved to be the boiler relay (26 Nov test), the hot water overrun firing through the end switch, the pump minimum speed trial (P7 → P1) and its first result.
- **Doc 15 (changes):** relay-commanded rule retired, reheat-cut-short and cold-minimum fixes; next revision queued (n/a when unavailable, longer UFH allowance, radiators-or-left-cylinder wording).
- **Doc 18 §10-11:** towel rail open-load trial, first result (radiators-only median 6.0 min, 27 % under 3 min; provisional); next steps.
- **Doc 15:** failed-ignitions alert re-enabled 22 Nov.
- **New doc 19:** control-room connection drops: evidence, what was ruled out, the steady-traffic lead.
- Firmware updated to the running diagnostic build (peak-pressure sensors, connection counters, power saving off: all flagged for removal); alerts package updated to the live version.

## [0.13.0] - 2026-11-22
- **Signal truth table** (doc 16 §11): IN8 is the boiler switched live from any circuit until Stage 2; radiators from the RAMSES relay; radiator zone valves latched open. Doc 18 method corrected; README findings.
- **v3 fix** (doc 16 §11): no light-off by a current jump for 120 s after the call drops, unless it returns (flashed 20 Nov ~20:25; 11+ call drops clean).
- **Boiler manual findings** (doc 16 §11): installer menu has no anti-cycle setting or range rating; minimum output 6.1 kW; pump minimum speed P1/P7 the only free setting.
- **Doc 18 §6-9:** corrected radiators-only figures (median 1.8 → 2.8 min with the Landing radiator open), Lounge loop A/B test (both hours one continuous burn), 19-22 Nov data check, open loop closed as a cure, next steps (towel rail from 22 Nov, pump speed trial).
- **Doc 04 addendum:** cold point with water temperature; temperature-corrected leak rate 0.04-0.055 bar/day (~0.2 L/day); low alert on long pump runs; top-up 22 Nov; fault history F1, FU, F1; limits of single-sensor leak location.
- **Doc 05 addendum:** right relief valve weeping (two drips 22 Nov, idle, steady 3.7-4.0 bar, below pressures held dry); what sets the held pressure; interim draw; vessel watch; tundish "running" note.
- **Alerts** (doc 15): short-cycling "Calling" from named signals (no IN8); cold point; hub faults only on real changes, logged; card IN8 footnote.
- Firmware, alerts package and boiler-and-demand card updated to the live versions.

## [0.12.0] - 2026-11-19
- **Boiler states v3, go-live fixes** (doc 16 §10): the boiler call (IN1) dropping now ends a burn at once (18 Nov 21:22 false Firing Without Call during a 4-minute overrun with the valves shut) and Firing Without Call needs 5 s; the mid-band flow-falling rule also needs flow − return < 12 °C (19 Nov 06:45 false lockout: a cold return made the boiler modulate up). Off gap checked: 86-97 s. 19 Nov: first day with no false alerts.
- **Alerts** (doc 15): short-cycling message built from the data (flow − return at the triggering start, what's calling from IN5-IN8, a verdict); new **Evohome hub faults** sensor and alert (every hub-reported fault from the cloud integration, one message per change), after a hot water relay left off its backplate went unreported for 4 hours.
- **New doc 18:** short cycling: automatic bypass (flow) vs open loads (heat), the TPI floor on starts, flow temperature not a cure, two open-load trials (Lounge UFH loop from 14:41, Landing radiator from ~19:15) with method, excluded windows and the first evening's result (an open UFH loop doesn't stop UFH-only cycling).
- Firmware and alerts package updated to the live versions (flashed 19 Nov 10:24; alerts applied 22:15).
- Tracker and README: latest, status, findings, documents.

## [0.11.0] - 2026-11-18
- **Boiler states v3 live** (doc 16 sections 5-9): two videos of the boiler display as ground truth (radiators only: cut-out at 72-73 °C, fixed ~120 s anti-cycle wait; all zones: one full-fire burn); v2 found inverted; v3 rules (light-off jump, flow slope and flow-return to decide burning, IN1 to split anti-cycle wait from pump overrun), validation and replays 15-18 Nov; Burner On, Last Burn, Last Gap, Failed Ignitions on the board; flow/return/ΔT to HA on 0.5 °C or 30 s. Clamp 2 turns, multiply 7.5; light-off threshold 0.38 → 0.42 A after the turns moved pump-only to 0.38 A. Debug component and heap/loop sensors removed.
- **Opto board installed and commissioned** (doc 11 section 6): cable cores as wired, all 8 inputs proven on and off; IN8 live via W8 built early; opto alerts on.
- **Cylinder inlet gap closed** (doc 17 section 6): height 5.87 m (0.576 bar); mains sensor calibrated (+0.025 bar) and span confirmed overnight; the daytime gap = inlet check valves holding peaks; height and tolerance slider helpers, tolerance 0; left gain 1.028 confirmed.
- **10 µF on every pressure input** (doc 02 addendum), including GPIO6 with GPIO7 held low as the filter ground.
- **Pressure** (doc 04 addendum): new boiler_pressure_peak.yaml; the cold minimum made robust in three steps (15-min median; only while v3 is Off for 20 min; held value so it never reads 0).
- **Alerts** (doc 15): starts/firing time from v3 (new boiler_kpis.yaml), failed ignitions from the board, "boiler called, flow cold" on IN1 with relay fallback, morning UFH shortfall and calls-without-heat digest lines, shortfall sensors empty outside their window.
- Docs 03, 08, 10 (UFH pump mode III, mixing valve 50 °C, manifold gauge, HCC80R broadcast, Lounge loop), 13 (clamp turns, boiler flex earth), 14 (low probe after two showers) updated.
- New card: boiler-and-demand-card.yaml (v3 + relays vs optos). cylinder-inlet-head card updated.
- README: short version, latest, status and findings.

## [0.10.0] - 2026-11-16
- 12-13 Nov detail: docs 02/03/04/05/08/13 addenda (NTC offset, clamp AC check, GPIO6 boiler gauge and gauge boxes, long-term statistics and the daily cold-minimum decay check, inlet span checks with a tyre gauge, ADC-pin filtering lesson, 5 V decoupling, outlet NTC position, mains and inlet-group losses, tundish counter history, GPIO21); hardware/gauge-box; hot water card v4.
- New doc 16: boiler states from the clamp: v2 (15 Nov) and why it fails at low fire (low-fire burning 0.13-0.18 A vs pump overrun 0.30-0.40 A, flow-temperature burn detector as reference, fan spike before only 47 of 152 burns); failed-ignition alert disabled; short cycling with radiators only (~50 s every ~2.6 min); v3 design (flow-temperature burning, clamp for high/low fire, lockout check).
- New doc 17: cylinder inlets: effective height offset 0.37 bar (0.15 bar gap open), why inlets sit at 3.7-3.8 bar after reheats (3.5 bar pre-charge on a ~2.5 bar supply; Boyle's law), kick tests, Test 1 (valid only on a drawn side), inlet group losses and the part-closed isolating valve, the overnight floor-trend alert.
- Doc 14 addendum: hot water estimate v4; card wording; 60 °C on both hubs. Doc 15 addendum: alerts changes 12-16 Nov.
- Packages: heating_plant_alerts.yaml (hot water alerts on BDR91 relay states; failed ignition = no burn within 3 min; weekly 60 °C on the CS92 probes), dhw_hot_water_available.yaml (v4), cylinder_inlet_head.yaml, cylinder_inlet_floor_trend.yaml (new); cylinder inlet card; control-room firmware v2 (boiler gauge GPIO6, left span gain, state v2).
- Valve names written in full throughout (pressure reducing valve, expansion relief valve, boiler pressure relief valve).
- README: status, findings, files and documents.

## [0.9.0] - 2026-11-11 (evening)
- New doc 15 and config/homeassistant/packages/heating_plant_alerts.yaml: 23 alerts with commissioning gates, FDD mapping and lessons (heat demand, not relay demand, for hot water; notify action name; RAMSES lag); replaces plant-alerts.example.yaml. ESP32 chip temperature sensor added.
- Doc 05: plumber visit (24 L vessels at 3.5 bar, gauges between pressure reducing valve and vessel), a false 5 bar from a loose divider leg, pressure reducing valves settling at ~2.5 bar, the vessels' knee and 3.8 bar peak, tundish water test and lingering water.
- Left/right corrections: inlet gauges (IO1 left, IO2 right) and outlet NTCs (IO9 left, IO8 right), verified by a draw; YAML, I/O schedule, pin table and schematic updated.
- Doc 14 and the hot water package v3: cold feed helper (14 °C), per-cylinder draw capture from each outlet's own cooling, stratification from the top used, the low probe pocket assessed, limits and next steps. New hot water and boiler plant cards.
- Tracker and README status updated.
- Alert "reheat finished below 55 °C" replaced by "reheat cut short (window closed)": bottom probe vs the hub's setpoint, 30 min after the reheat ends (the outlet NTC lags at rest).
- Graphs: pressure reducing valve settle (flow meter at 18:31), the vessel's knee during the reheat, the inlet dip that identified the left draw, hot water cards v3; pressure reducing valve photo.
- Photos: new vessels and their label (factory 2.7 bar, maximum 3.5 bar gas charge), inlet gauges and gauge box, tundish plates in place, the opto enclosure installed.

## [0.8.0] - 2026-11-11
- Off-board rework of the control-room board: pressure dividers and filters moved into a junction box at each gauge; bus strip (5 V / GND); NTC resistors bridged between neighbouring terminals with IO10 as a 3V3 post; clamp bias on its own strip in the standard topology (doc 13).
- New doc 12: full as-built schematic (SVG), pin table and power-up checks; new opto enclosure schematic (doc 11 §5).
- Faults found: clamp cable screen joined to the white conductor (shorted the new bias node; screen insulated); flow/return swapped in re-wiring (YAML corrected); a meter-probe slip onto the neighbouring 1.65 V terminal.
- Pins: boiler pressure → GPIO6, right inlet → GPIO1, left inlet GPIO2; tundish sense pins swapped to match the re-terminated plates; both inlet gauges zeroed (0.487 / 0.482 V).
- New doc 14: cylinder stratification, a "hot water available" estimate (HA package and card), CS92 paste, Centerstore settings (3.5 bar pressure reducing valve and pre-charge, 6 bar expansion relief valve).
- NTC meter checks (IO4/5/8/9 within 0.6 °C of HA); YAML, I/O schedule, tracker and README updated; photos.

## [0.7.0] - 2026-11-06
- Doc 02: flow/return noise traced to 330 kΩ top resistors (should be 3.3 kΩ), found by a powered voltage test; before/after graphs; NTC circuit corrected to 3.3 kΩ; standing-offset check (no offset applied yet).
- Doc 04: ADC calibrated against a meter; pressure calibrated to the boiler gauge (3 points, linear fit); noise diagnosed as bursts on the sensor's 5 V supply; fast (diagnostic) and 1-minute main pressure sensors; graphs.
- Doc 05: left outlet NTC installed and the first reheat (~12 kW, ~1 h); tundish sensors as built, commissioning faults (missing GND, swapped cables), droplet issue, two-sensitivity wet/running sensing with test switches; in-service detection of the weeping relief valve; photos.
- Doc 01: as-built allocation, posts, ADC1 budget with the two inlet pressure sensors, board health.
- Control-room YAML updated to the flashed version (3.3k NTCs, outlet NTCs, pressure calibration and filtering, tundish wet/running and test switches); I/O schedule, tracker and README status updated.

## [0.6.0] - 2026-11-02
- Doc 11: opto board re-scoped to all eight inputs at the planned Wagos (W1-W8); IN8 (radiator relay) waits for the TF/MF re-wire after the bypass; radiator demand inferred as IN1 on with IN5-IN7 off until then; interposing relay considered and rejected.
- Printed tray v2 (STL + OpenSCAD) in hardware/opto-tray, with the v1 lessons; enclosure neutrals now three linked 221-415s in a 4-slot mount.
- Control-room YAML: median + moving-average filters on the flow and return NTCs (100 nF capacitors still to fit).
- I/O schedule: IN1-IN8 rows.

## [0.5.1] - 2026-10-31
- Doc 11: enclosure internals (neutral distribution and earth Wagos in a printed mount).

## [0.5.0] - 2026-10-29
- Doc 11: opto board installation from the junction box survey (four tap points, own clear-lid ABS enclosure, 3095Y tails, Wago taps, segregation, commissioning tests).
- Opto inputs re-scoped: boiler call, timer output, cylinder L/R stat passing (relay states from RAMSES-II); I/O schedule, README points list and doc 06 updated. YAML entity names to follow at install.
- Safety: cylinder high-limit cut-outs verified in series; isolation points (B6 boiler, B16 water heater) and induced-voltage note added.

## [0.4.2] - 2026-10-28
- Published YAMLs brought in line with the live boards (unused MQTT removed, INFO logging, debug sensors); OpenTherm node status corrected (orientation proven, soldering pending).

## [0.4.1] - 2026-10-28
- Doc 07: delivery sequence A-F with links to the supervisory layer, optimum start/stop, PID rig and OpenTherm repos.

## [0.4.0] - 2026-10-27
- OpenTherm/PID design moved to its own repo (opentherm-boiler-control-esphome); doc 07 now a summary, roadmap and link; README status updated.

## [0.3.2] - 2026-10-27
- OpenTherm host moved to a dedicated diymore ESP8266 D1 mini (control-room ESP32-S3 is full; control kept separate from monitoring); D2/D1 shield pins; 3D-printed enclosure; config skeleton updated.

## [0.3.1] - 2026-10-27
- OpenTherm decision history (vacant OT terminals; no traffic to listen to with BDR91s; a master shield is a thermostat; risk of fighting the switched live; single-controller bridge limit; chosen design), hardware/wiring, ESPHome config skeleton and verification points.

## [0.3.0] - 2026-10-27
- Understairs board fully documented (doc 10): status corrected to flashed with sensors to connect; UFH pump and cooker clamps; mixed-side probe placement; HCC80R data via RAMSES-II; proposed manifold pressure for split-system leak isolation; floating-input lesson and guards. Points list now 26.

## [0.2.1] - 2026-10-27
- Pressure calibration in place: single-point offset against the mechanical gauge (known 0.8 V/bar slope), span check at top-up, baseline statistics; no draining. Statistics sensor example added.

## [0.2.0] - 2026-10-27
- Clamp on the boiler permanent live (decision); Hailege 8-ch opto on 3.3 V logic; pressure-zero procedure using the filling loop and boiler/filter isolation; Ausla 0-150 psi cylinder sensors with 5.0/5.5 bar alerts (6 bar relief); leak baseline ≈0.035 bar/day; OpenTherm design rationale (single-controller bridge limit, switched lives disconnected, interlocked changeover); R9H removed (researched, not bought).

## [0.1.0] - 2026-10-27 (draft, work in progress)
- Points list (24), I/O schedule (current and proposed), signal conditioning and noise fixes, boiler current state banding, pressure and leak-diagnosis plan, cylinders/expansion/tundish, opto demand monitoring, OpenTherm + PID plan, commissioning tracker, safety.
- Current and proposed ESPHome YAML (secrets as !secret); HA alert examples.
