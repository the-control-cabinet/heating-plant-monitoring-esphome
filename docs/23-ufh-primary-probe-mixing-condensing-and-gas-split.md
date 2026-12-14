# 23 UFH primary probe, mixing, condensing by circuit and gas split

[← Back to README](../README.md)

**11-13 Dec 2026.** A probe on the underfloor primary flow (boiler water before the mixing valve) turned several guesses into measurements: how much the mixing valve lets in, how much heat the run from the control room loses, whether the underfloor zone valve passes, how hard the hub actually fires the underfloor, and which circuit keeps the boiler condensing. The same week added a per-circuit gas split in kWh and £, a cylinder pasteurisation check, a pump-without-heat measure and a top-up detector.

## 1. The point

| Point | Hardware | Firmware |
|---|---|---|
| `sensor.understairs_ufh_primary_flow_temperature` | TT0P 10K B3977 strap-on NTC on the vertical primary flow pipe just below the thermostatic mixing valve's compression nut, paste + strap + lagging | understairs v4.4: ADC on **GPIO7**, 10k pull-up fed from **GPIO15 held high** as its own 3.3 V source (`IO15 → 10k → IO7 → NTC → GND`), same open-circuit and 0-90 °C guards as the flow/return probes |

Two corrections on the way, both worth recording: the planned IO4 turned out to have **no pull-up fitted** (the "10k fitted 4 Dec" note was wrong), and the 3V3 terminals were full, so the pull-up got its own GPIO source, the same trick IO16 already uses. The first "primary flow" pipe identified from a photo was wrong; the hand test (the vertical pipe into the mixer is hotter) was right.

## 2. What it showed in the first evening

| Question | Measured (11 Dec, 19:06-22:24, 10 underfloor firings) |
|---|---|
| Does the mixing valve mix? | Yes, mostly: fresh-primary share **0.58-0.66** (primary 58-68 °C → loops 48-52 °C) |
| Does it overshoot? | **Yes, at times: share up to 0.94, loop flow 59.6 °C** with the dial at ~55. The thermostatic mixer passes nearly all primary on some firings: the first direct evidence for the 59-63 °C manifold overshoots |
| Heat lost on the run from the control room | **~2 K** once a call settles (≈ 240 W at ~1.7 L/min, consistent with mostly lagged 22 mm; up to ~1 K of it may be probe-to-probe offset) |
| Does the UFH zone valve pass? | No sign: through ~5 h of radiator/hot-water firing on 12 Dec (boiler return 49-62 °C) the UFH primary kept cooling with the floor (24.3 → 22.4 °C) |
| How hard does the hub fire the underfloor? | Zone demand 58-73 % for 44 minutes, but the UFH relay fired ~2 × 5 min (**~12 %**); between pulses the pump circulated the floor with the primary cooling to 35-45 °C. Hub moderation, measured directly ([Evohome B9](https://github.com/the-control-cabinet/evohome-heating-controls-ramses-integration/blob/main/docs/B9-ufh-and-radiator-behaviour.md)) |

Package `plant_ufh_primary.yaml` (v4) derives: primary minus mixed flow, **mixing fraction** (pump on, primary ≥ 5 K above return), **primary pipe loss** (UFH relay and burner on), **UFH primary hot**, a 10-minute **primary slope** (trigger-based template, so it reloads without a restart; the Trend integration needs one), and **UFH zone valve suspect passing** (primary rising ≥ 0.1 K/min while another circuit fires and the UFH relay has been off 3 min+). v1 of that last check used "primary hot" and would have flagged every post-call cool-down; the first evening's data caught it before it went live.

## 3. Condensing by circuit (3-12 Dec)

Boiler return below 54 °C counted as condensing (natural gas dew point ~55 °C). Radiators come from the RAMSES radiator relay (`binary_sensor.bdr_13_258561_active`) minus left-cylinder reheats; **opto IN8 is the boiler switched live for any circuit** until Stage 2 (established 21 Nov) and must not be used as "radiators". A first pass that did so put every underfloor minute under "shared"; it was caught and corrected the same evening.

| Circuit | Condensing share | Range | Driver |
|---|---|---|---|
| Underfloor | **66 %** of 28.4 h | 64-95 % most days (38 % on a Hall boost day) | low return from the mixed loops |
| Radiators | **41 %** of 19.7 h | **97 % on mild days (~11 °C), 20 % at ~0 °C** | the weather: at ~65 °C flow they return near the dew point when they work hard |
| Hot water | 27 % of 13.3 h | 18-55 % | expected: the coil return climbs as the cylinder heats |
| Shared calls | 58 % of 23.5 h | | mix |

Daily totals ran 56-65 % on normal days and **22 % on 12 Dec, with the underfloor off all day** (a leak test): the underfloor carries the boiler's condensing, and the radiators stop condensing exactly when they run most. The lever is radiator flow temperature in cold weather (weather compensation / OpenTherm, [doc 07](07-opentherm-and-pid-plan.md)); turning the boiler knob down would also cut the hot-water flow, which shares the setting.

## 4. Starts per firing hour (2-12 Dec)

26-56 starts a day, 4-17 under 3 min, median ~5 min, **4.6-7.5 starts per firing hour on normal days vs 3.7 on 12 Dec** (underfloor off, median burn 7.7 min). One day, but it fits the underfloor's 1-5 minute relay pulses being a main driver of short cycling (Stage 3 case).

## 5. Gas split, £, hygiene and plant checks (`plant_use_cases.yaml` v5)

| Use case | Points |
|---|---|
| Gas by circuit | exclusive burner buckets (UFH only / radiators only / left / right / shared) as history_stats, × `input_number.boiler_firing_rate_kw` (15.5 kW from gas ÷ firing hours) = kWh today per circuit; £ from the Octopus current gas rate (found by pattern, so no meter number in the file); standing charge not allocated |
| Gas by underfloor zone | each minute of UFH-only firing shared across the six zones by their demand; kWh today + £ attribute |
| Week / month / quarter | trigger sensors add each day's figures at 23:59:50 (ISO week, month, quarter; reset at a new period); reload with Template entities, no utility_meter restart |
| Pasteurisation | hours each cylinder spent at ≥ 60 °C in 7 days; Sunday push only if < 1 h (held until a full week of history: 20 Dec) |
| UFH pump without heat | pump on, UFH relay off, primary not hot: hours today |
| Top-up detector | pressure +0.10 bar within 10 min, return warmed < 2 K, burner off → time and size, so a top-up is never read as the leak stopping |

Cards: [`plant-use-cases-cards.yaml`](../config/homeassistant/dashboards/plant-use-cases-cards.yaml) (uses × Today/Week/Month/Quarter £ table, zones table, daily £ bar chart, hygiene table) and [`ufh-manifold-card.yaml`](../config/homeassistant/dashboards/ufh-manifold-card.yaml) v3 (primary, mixing fraction, pipe loss, zone valve suspect). All kWh are estimates until the firing rate is calibrated against the supplier's daily figures.

## 6. Gas split v6-v8.3 (13-14 Dec): actual meter gas, measured check, radiator zones

- **v6: the smart meter's actual gas today** (Octopus current accumulative, found by pattern) replaces burner hours × an assumed firing rate; circuits are shares of it, so they always sum to the meter (13 Dec 17:22: 164.7 kWh metered, 164.8 split). The firing rate (14 kW, calibrated from aligned daily supplier data 3-11 Dec: 11.8-16.2 kW) is now only a fallback.
- **Is a time split good enough? Checked against measurement.** `tools/splitfit.py` fits each supplier half-hour (576, 1-12 Dec; timestamps verified, best burner correlation r 0.73 at zero offset) as underfloor heat (manifold flow-return × minutes, split by 1 zone / 2+ zones open) + radiator and hot-water burner minutes. Per half-hour it is noisy (R² 0.18: pipework stores heat across the boundaries), but **daily totals came within 2-10 % of the meter on 5-11 Dec**, and the measured split agreed with a simple **1/n per-minute split** (each shared minute divided equally between the circuits calling) to within ~4 kWh a day. Fitted rates: radiators ~9 kW, hot water ~11 kW while calling; the underfloor takes about half the gas per K·min with one zone open.
- **v7: per-minute split**, 'Shared' retired (shown as overlap time only); underfloor zones scaled to the actual underfloor gas including their share of overlap minutes.
- **v8: radiator zones** by TRV-reported demand while the radiator relay fires (12 zones found by pattern, de-duplicated, named from the hub's zone climate entities at runtime). A TRV reporting demand while its room is above setpoint takes more than its fair share: the case behind planned F26.
- **v8.3: midnight fix.** For ~30 min after midnight the meter still holds yesterday's total while the split hours have reset, so the first circuit to fire took a whole day's gas and the daily-max bar chart showed it. The actual is now ignored until the meter has reset (`last_changed` ≥ today 00:00).

## 7. Tools

Read-only analysis scripts in [`tools/`](../tools/) (they print to the terminal and write nothing): `primary.py`, `condense.py`, `usecases.py`, `insight.py`, `lagcheck.py`, `sealtest.py`, `test0.py`, `cooldown.py`, `heatloss3.py`, `schedinfer.py`; 13-14 Dec: `splitfit.py` (measured check of the split), `singlezone.py`, `burnend.py`, `relaycost.py` ([doc 25](25-boiler-cycling-baseline-and-relay-trial.md)), `leakfix.py`, `dose2.py`, `zonefp2.py`, `vessel.py` ([doc 04](04-pressure-and-leak-diagnosis.md)). Run from the Home Assistant SSH add-on with `bash -c 'python3 /tmp/<name>.py'`.
