# 04 · Boiler Pressure and Slow-Leak Diagnosis

[← Back to README](../README.md)

## Sensor status
- 0-80 psi (0-5.5 bar) transducer (0.5-4.5 V, G1/4, 5 V ratiometric) **installed** on the primary circuit; 10k/20k divider (measured ratio 0.664) to GPIO1, 100 nF at the pin.
- **Calibrated to the boiler gauge** (3 points, 3-4 Nov 2026) and **filtered** (5 Nov). Next: the zero at the next drain-down, a test gauge, the 10 µF supply capacitor, then leak diagnosis.

## Calibration done (3-4 Nov 2026)

**ADC first:** a two-point calibration of the pin voltage against a meter (16 samples, 100 nF fitted). Rechecked hot: HA 0.972 V = meter 0.972 V.

**Then pressure against the boiler's gauge:**

| Gauge | HA (before) | Difference |
|---|---|---|
| 1.10 bar (cold) | 1.00 bar | 0.10 |
| 1.60 bar (cold, after a top-up) | 1.42 bar | 0.18 |
| 1.65 bar (hot) | 1.46 bar | 0.19 |

A **straight line**: the first two points predicted 1.648 bar for the third. Best fit: gauge = 1.193 × HA − 0.093, all points within 0.002 bar, applied as a least-squares `calibrate_linear`. **Valid range checked: 1.0-1.65 bar only** (the zero waits for a drain-down; the gauge itself is unverified).

## Zero and span calibration (no draining needed)

Venting the sensor to 0 bar would mean draining down again, so calibration uses readings in place.

**Why the zero matters less than it seems:** leak diagnosis uses **changes** in pressure (bar/day). A fixed zero offset cancels out of every difference, so the decay rate is unaffected by it.

**1. Single-point offset against the mechanical gauge**

The sensor's slope is fixed by its specification: 0.5-4.5 V over 0-5 bar = **0.8 V/bar** at the sensor (0.533 V/bar at the ADC after the 2/3 divider). One reference reading is enough to fix the zero:
1. Choose a **stable, cold** moment (heating off, e.g. early morning).
2. Note the boiler's **mechanical gauge** reading, *P_gauge*.
3. Take the **median sensor voltage** over that minute (ADC voltage ÷ 0.667), *V*.
4. `boiler_p_zero_v = V − 0.8 × P_gauge`. *Example:* V = 1.43 V at 1.2 bar → 1.43 − 0.96 = **0.47 V**.

**2. Span check at the next top-up**

Record both the sensor and the gauge **before and after** a filling-loop top-up. The sensor's change should match the gauge's (e.g. +0.5 bar ≈ +0.40 V at the sensor). If it doesn't, the two before/after pairs give a two-point calibration (`calibrate_linear`).

**3. Baseline statistics**

Log the filtered pressure (and raw voltage) with a statistics sensor ([example](../config/homeassistant/pressure-statistics.example.yaml)) over an hour at steady conditions. The **standard deviation** is the real noise floor. Use it to confirm the noise fixes, and to set alert margins above it.

**Accuracy statement:** absolute pressure is "good to the mechanical gauge" (about ±0.1 bar). The **decay rate** used to find the leak is much more precise, because it's a difference.

**Supply check:** these sensors are ratiometric to their **5 V supply**. Measure the 5 V at the sensor; if it's low or noisy, the reading shifts. Use a clean, decoupled 5 V.

## Noise (5-6 Nov 2026)

**Two kinds of variation, only one of them noise:** with the heating running, swings of 0.05-0.2 bar follow the heating cycles (real expansion). Overnight, with everything off, there was **±0.02 bar fuzz** and occasional single dips of 0.05-0.1 bar.

**Where it comes from:** the noise arrives in **bursts** (e.g. 02:00, 03:30, 05:00-05:35) while the flow/return NTCs, on the same ADC, stay smooth, and with all relays off and flow/return flat (no pump runs). So it isn't the ADC and it isn't real pressure: it enters through the sensor's own path, most likely **ripple on its 5 V supply** (the unregulated USB 5 V, passed straight through to a ratiometric sensor), from something switching elsewhere at night.

![Pressure noise in bursts while the NTCs stay smooth](images/pressure-noise-bursts-vs-ntc-2026-11-05.png)

**Filtering:** a fast path and a slow path, because noise that varies over seconds can only be averaged out over time:
- **Boiler System Pressure (fast)**, diagnostic: 1 s readings, 7-reading sliding median (removes single-sample glitches), 5-reading average: responds in ~5-8 s, for pump and valve events.
- **Boiler System Pressure**, main: a 1-minute average of the fast one, published every 10 s, for dashboards and alerts. (The `copy` platform inherits the source's diagnostic category; `entity_category: ""` keeps it in the main list.)

A first attempt with oversampling and short windows gave **no visible improvement**, which is what led to the two-path design. Result: the overnight line roughly **three times tighter**.

![Smoothing applied at 02:00](images/pressure-smoothing-applied-0200.png)

![24 hours after: slow overnight cooling drift visible, heating swings real](images/pressure-24h-after-smoothing.png)

**Still to do, one change at a time:** 10 µF (+100 nF) across the sensor's 5 V and GND at the sensor end; then, if needed, 1 µF instead of 100 nF at GPIO1; then a better USB supply for the ESP32.

## Slow-leak diagnosis plan

**What's known:** the system loses pressure slowly, **about 1.5 bar → 1.0 bar over roughly two weeks**, which is about **0.25 bar/week (≈0.035 bar/day)**. That's slow enough to point to a small weep rather than a burst, and fast enough to need finding. The **boiler's own expansion vessel was recharged and its diaphragm isn't leaking**, so the loss is elsewhere.

**Step 1: measure it properly**
- Pressure varies with water temperature (expansion), so compare readings **at the same condition**: e.g. **05:00 daily, heating off, system cold**.
- Record the **bar/day decay rate** over 5-7 days (the template example in `config/homeassistant/`).
- Plot pressure against flow temperature to separate thermal swings from real loss.

**Step 2: find it**

| Check | How | What it tells you |
|---|---|---|
| Boiler pressure relief valve discharge | Check the boiler pressure relief valve discharge pipe outlet (outside) for drips or staining | A passing pressure reducing valve loses water silently |
| Auto air vents | Pump/boiler AAV and any manifold vents: look for damp or crusting | Vents can weep |
| Visible joints, valves | Radiator valves, TRV bodies, manifold, cylinder primary connections, under floors where accessible | Tide marks or corrosion |
| **Circuit isolation** | Isolate one circuit at a time (radiator flow/return, UFH manifold, each cylinder primary) for 24-48 h, cold, and compare decay rates | The circuit whose isolation stops the decay holds the leak |
| Cylinder coil | A leaking coil normally **raises** primary pressure (mains pressure pushes in), so a falling pressure points away from the coils | Rules a fault in or out |

**Step 3: alarm**
- Low pressure (< 1.0 bar for 10 min) and abnormal 24 h decay go to phone alerts.
- **Baseline decay** ≈ 0.035 bar/day. After a fix, success means the cold-condition reading holding steady for 2+ weeks.

## Dashboard
Pressure with 7-day history, the daily 05:00 reading, decay rate, and the boiler flow temperature overlaid.

## Addendum (12-16 Nov 2026)

- **Boiler gauge commissioned on GPIO6** (12 Nov): 3-core + screen backhaul (red 5 V, black GND, yellow signal; screen grounded at the ESP32 end only); 0.83 V at ~1.15 bar; HA matches the boiler dial cold (~1.15-1.27 bar) and hot (1.49 vs ~1.48): no recalibration. 10 µF at the pin still to fit. Printed gauge boxes: [hardware/gauge-box](../hardware/gauge-box/).
- **Long-term statistics:** `state_class: measurement` added to the boiler and both inlet pressures (daily min/mean/max cards from 12 Nov ~23:00); two orphaned statistics (old plant-room and voltage versions) to delete.
- **Decay check changed to daily cold minimums:** a 05:00 snapshot was invalid whenever optimum start fired from ~02:00-03:00 (hot vs yesterday's cold). Now the daily cold minimum is taken at 06:00 and compared at 06:01: **1.05 bar on 15 and 16 Nov**: no loss this week. Earlier (on GPIO1, 4-9 Nov) daily swings were 0.3-0.4 bar with an inconclusive ~0.02-0.03 bar/day drift.
- **First evening baseline (12 Nov):** ~1.2 bar cold → 1.62 peak → 1.36 bar.
- **Boiler pressure relief valve:** its discharge runs internally, so it can't be watched for weeping; instead, watch for pressure ever exceeding ~2 bar (alert).

## Addendum (16-18 Nov 2026): peak alert and a robust cold minimum

- **Pressure peak:** new package `boiler_pressure_peak.yaml` (removed 29 Nov, see below): 24 h maximum, the day's peak recorded at 23:59:30 with 14 days of history, and one phone message a day if the pressure stays above a threshold helper (2.0 bar) for 2 minutes. Watches for the boiler pressure relief valve's lift point being approached (its discharge runs internally and can't be seen). First peaks: 1.47 bar.
- **Cold minimum, three fixes in three days.** The daily 06:00 cold minimum is the slow-leak watch, so it must reflect a cold, still system:
  1. *17 Nov:* the raw 24 h minimum picked up a single-sample dip (0.99 bar on 16 Nov at 15:31, during the GPIO6 capacitor work). Now taken from a **15-minute median**.
  2. *17 Nov evening:* a **pump start** on a cold system dips the reading by ~0.1 bar for ~14 minutes (0.98 bar at 12:05), which a 15-minute median doesn't remove. Now the median only counts **while boiler state v3 has been Off for 20 minutes** (new sensor "Boiler pressure pump off").
  3. *18 Nov:* that sensor went unavailable when the boiler started at 03:01, taking the 24 h minimum with it, so the 06:00 cold minimum read **0.0**. Now the pump-off sensor **holds** its last value while the boiler runs, the 24 h minimum keeps its last sample, and the cold minimum keeps the previous value if its source isn't a number.
- **Readings:** true cold static pressure 1.08-1.14 bar on 16-18 Nov (≥ the 1.05 recorded earlier, which noise had depressed): **no sign of the slow leak getting worse this week**. The leak itself stays on the plumber list.

## Addendum (19-22 Nov 2026): cold point, the real leak rate, top-up, fault codes

- **Cold point with water temperature.** New sensor "Boiler cold point": the lowest pump-off pressure since 06:00 and the water temperature at that moment (mean of flow and return). The daily cold minimum now carries `water_temperature`, `at` and `previous_water_temperature`, and the digest prints them, so days can be compared at like temperatures. First: 0.93 bar at 27.8 °C, 22 Nov 02:49. It reads *unknown* in the daytime until the pump has been off for 20 minutes; that's expected.
- **Leak rate, temperature-corrected (22 Nov).** 1,255 quiet overnight minutes (17-22 Nov, pump off, flow not rising) fitted to pressure = a + b·(water temperature) + c·(days): **c = −0.042 bar/day**, b = 0.005 bar/°C, residual 0.025 bar. Per night, corrected to 30 °C: 1.12, 1.15, 1.06, 1.05, 0.98, 0.93 bar. The water at each night's minimum was 25-32 °C, frost or not, so **the loss is real and steady (0.04-0.055 bar/day)**, not the cold weather. With the boiler's 8 L / 0.75 bar vessel the only one, that's roughly **0.15-0.2 L/day**: too little to leave a puddle on a warm surface.
- **The low alert fires on pump runs first.** A running pump pulls this sensor ~0.1 bar low. On 22 Nov the static level was ~0.87 bar but every afternoon burn dipped to 0.73-0.78, and a long run (Test B) held it under 0.8 bar for 10 minutes: alert at 14:54 (0.77 bar). No step change that day.
- **Top-up:** to 1.3 bar at 18:12 on 22 Nov. At this rate the next is due in ~9-12 days. The rate at the higher pressure is being compared over the following nights (a seat or gland weep should speed up with pressure; a vent spitting on heat-up should follow the heating hours instead). The first night or two may include air released from the fresh water.
- **Boiler fault history (installer mode, undated): F1, FU, F1.** F1 = low water pressure (twice); FU = flow-return difference above 50 °C. The HA sensor has never gone near the cut-out since it was fitted, so both F1s predate the monitoring: the leak has run the system low before. FU fits a cold-return start (03:00 on 22 Nov reached 67/20 °C) or poor flow after low pressure (air).
- **What the data can't do:** one pressure sensor sees the sealed system as one volume, so the rate says nothing about *where*. Next: a look-and-tissue round of vents, valve glands and manifold fittings; the plumber (inside the boiler casing is Gas Safe work; a section pressure test needs his kit). Isolating the boiler with the house's own gauges isn't a useful DIY test: the system side, with no vessel, swings with fractions of a degree and can go negative and draw air through the automatic air vents. A UFH isolation needs 2-3 alternated nights or ~24 h on a mild day.

## Addendum (23-26 Nov 2026): the leak rate after the top-up

Topped up to 1.3 bar on 22 Nov at 18:12. Cold minimum each night (pump off, water near room temperature):

| Night | Cold minimum | Water temperature | Drop since the night before |
|---|---|---|---|
| 1 (23 Nov) | ~1.17 bar | ~26 °C | (first night) |
| 2 (24 Nov) | 1.08 bar | 25.2 °C | 0.09 bar |
| 3 (25 Nov) | 1.03 bar | 25.3 °C | 0.05 bar |
| 4 (26 Nov) | 0.96 bar | 25.5 °C | 0.07 bar |

The first night's larger drop is most likely air coming out of solution after the top-up. Since then the loss is **0.05-0.07 bar a day**, back in the range measured before the top-up (0.042-0.055 bar/day, temperature-corrected). At this rate the cold minimum will pass 0.9 bar around 28 Nov: the plan is to top up to 1.3 bar then, and keep logging. The pressure data gives the rate, not the location; the tissue round and the boiler casing (Gas Safe) are still the ways to find it.

## Addendum (26-27 Nov 2026): measuring the leak from data, and where it isn't

### Night-to-night at the same water temperature
Pressure falls overnight from the leak and from the water cooling. Reading the pressure each night at the **same return temperature** (28-30 °C, around 02:00) cancels the cooling:

| Night to night | System level | Loss |
|---|---|---|
| 18 → 19 Nov | ~1.10-1.15 bar | 0.085 bar |
| 19 → 21 Nov | ~1.0-1.05 | 0.038 / day |
| 21 → 22 Nov | ~0.93-0.98 | 0.053 |
| *(22 Nov top-up)* | | |
| 23 → 24 Nov | ~1.11-1.20 | 0.090 |
| 24 → 25 Nov | ~1.05-1.11 | 0.064 |
| 25 → 26 Nov | ~0.97-1.04 | 0.076 |
| 26 → 27 Nov | ~0.91-0.97 | 0.054 |

- Steady at **~0.04-0.09 bar/day (mean ~0.06)**, not worsening.
- **Apparently faster at higher pressure** (~0.08/day at 1.1-1.2 bar vs ~0.05 at 0.93-1.0): fits a seat that weeps more as pressure rises (a relief valve). Suggestive only: the first day after a top-up also loses dissolved air, and heating hours vary. The 27 Nov top-up to ~1.3 bar is the clean repeat (3 nights).
- **What doesn't work:** separating leak from cooling *within* one night. The boiler's NTCs reach room temperature long before the radiators and UFH screed do, so the fit swings. Manifold NTCs would fix that.
- The owner recalls the loss continuing through the summer with the heating off, possibly slower: a **static** component, plus perhaps a pressure/temperature-dependent one.

### 27 Nov: top-up, bleed, and a full leak round (all dry)
- Topped up 11:18 (0.89 bar, system cool); all radiators bled (air only in the fully open towel rail: fresh-water degassing), UFH pump and the vent above it bled (no air); small top-up ~12:45.
- **Checked dry, by tissue and torch:** under the boiler, the filling loop, the magnetic filter; every pipe and joint in the eaves around the control room (boiler flow/return, flows to top floor, middle floor and UFH, the DHW outlet, condensate and discharge pipes, plastic joints); the **whole UFH manifold and pump group** (isolators, mixing valve, gauge, pump unions and vent, flow meters, actuator bases, every loop connection, end pieces, drains) and the floor below. Radiators: evening round with the heating on.
- **Discharge arrangement:** the boiler pressure relief valve discharge, the boiler condensate and both cylinders' tundish discharges join one pipe into the house's main waste/soil stack. Nothing ends outside. The boiler relief valve's copper tip is visible where it drops into the plastic pipe: the one place its leak would show (tissue wrap, checked over the following days).
- Not reachable without the boiler cover (plumber): the relief valve itself, the boiler's pump and automatic air vent.

### Next
1. Copper tip check; 3 nights at ~1.3 bar.
2. If the tip stays dry: **UFH isolation test** in a daytime lull (close the manifold's flow and return ball valves ~4 h; a pressure **step down when reopened** = the leak is in the UFH; no step = elsewhere).
3. Plumber: the relief valve and the parts under the cover.

## Addendum (28-29 Nov 2026): the relief valve ruled out, two nights at ~1.2 bar, what the data rules out

### Two tissue tests, both dry
- **Boiler pressure relief valve discharge:** a tissue sat inside the plastic pipe just below the copper tip from **27 Nov 14:55 to 29 Nov 11:50 (~45 h)**, through heating cycles at up to ~1.4 bar. **Dry.** The relief valve is not the leak.
- **UFH manifold and pump group:** tissue at the top-left joint and kitchen roll at floor level from 27 Nov ~14:00 to 29 Nov ~13:18 (~47 h). **Dry.**

### Nights at ~1.2 bar (after the 27 Nov top-up)
| Night | Pressure at a return of 26.5 °C | at 25.5 °C |
|---|---|---|
| 28 Nov | ~1.239 bar | ~1.229 bar |
| 29 Nov | 1.174 bar | 1.165 bar |

**Loss ~0.06 bar/day at ~1.2 bar**, the same as the long-run mean at 0.9-1.1 bar. The earlier hint that it ran faster at higher pressure doesn't hold: the loss is **not pressure-sensitive**, which also argues against a relief-valve seat (a seat weeps more as pressure approaches its setting).

### What the data rules out
- **Cylinder coils:** the hot water side runs at 2.4-3.5 bar, above the heating's ~1.2 bar. A coil leak would push water *into* the heating and **raise** its pressure.
- **Filling loop passing:** would also raise the pressure.
- **The relief valve:** tissue test above, and the steady rate.

### Where it can still be
| Zone | How it gets checked |
|---|---|
| UFH pipework in the screed | **Isolation test**: close the manifold's flow and return ball valves for ≥5 h in a window with no UFH call (09:30-15:30), then reopen; a step down of ~0.01-0.015 bar at reopening means the UFH. 2 h is too short: it would lose ~0.005 bar, inside the sensor's noise. |
| Radiators and their fittings | Tissue round with the heating on (bleed valves, blanking plugs, tails, glands, lockshields) |
| Inside the boiler | Plumber with the cover off: the boiler's automatic air vent (a classic slow loss whose drips evaporate on hot parts), pump and heat exchanger seals |

A steady weep of this size fits a joint, a gland or an automatic air vent.

### Nightly leak tracker (from 29 Nov)
[`config/homeassistant/packages/plant_trends.yaml`](../config/homeassistant/packages/plant_trends.yaml) records the boiler pressure **the first time the return falls below 26 °C each night** (boiler off), keeps 30 nights and works out the loss per day. The same water temperature every night means the difference is the leak, without a manual read of the history. The 21:30 digest reports it. If a night never cools below 26 °C (the new loft lagging keeps the pipes warmer), the mark moves to 27 °C.

The `boiler_pressure_peak` package (16 Nov) was built to test the relief-valve theory and was removed on 29 Nov; the urgent >2.5 bar alert stays in the alerts package.

## Addendum (29 Nov-1 Dec 2026): a tracker that always records, the backfill, which zone, and the underfloor isolation test

**Nightly tracker made robust** (`config/homeassistant/packages/plant_trends.yaml`):
- **v4 (30 Nov):** on a mild night the return never fell below 26 °C before the morning start, so nothing was recorded. A 03:45 fallback now records if the burner is off, the return is below 33 °C and flow and return are within 3 °C. Every reading is corrected to 26 °C (0.0027 bar/°C, from the nights' own cooling slopes).
- **v6 (1 Dec):** it recorded three times on 30 Nov/1 Dec (03:45, 05:11, 05:17). The once-a-night guard used `this` in a trigger condition, where it isn't available. The guard now reads the sensor's own `recorded_at` attribute (more than 12 h ago, or never).
- **Card:** `config/homeassistant/dashboards/leak-and-gas-card.yaml` shows the last 7 nights, a 30-day statistics graph and gas vs expected.

**Backfill from long-term statistics, 12-29 Nov** (`data/night-pressure-2026-11-12_29.csv`, hourly 00:00-07:00, cooling hours only):

| Period | Loss at 26 °C |
|---|---|
| 13-17 Nov | ~0.025-0.03 bar/day |
| From 18 Nov | ~0.055-0.07 bar/day |

The step is real: the same pressure range was lost twice as fast. The loss follows heating hours, not pressure.

**How much water:**
- The two top-ups (22 Nov, 0.71 L on the meter; 27 Nov, 0.34 L) give about 2.3 L per bar above the vessel pre-charge.
- So the leak is about **0.15-0.3 L/day**. That's small enough to evaporate off hot pipework, so look for crust or staining, not drips.

**Which zone:**
- Daily loss against each zone's demand (11 clean day-intervals): the Hall underfloor gives the strongest link (r = 0.87; firing hours 0.59, degree-days 0.61).
- But underfloor and radiator hours rise and fall together (r 0.92-0.94), so the data alone can't name a circuit.
- A daytime split by circuit failed: the boiler sensors only see the system's water temperature while the pump runs.

**Ruled out since 29 Nov:**
- the MagnaClean filter (dry, 1 Dec);
- green staining on a nearby pipe: it's the gas supply, with no water source above it (old flux residue);
- the 1 Dec pressure-sensor dropout. Disturbing the junction box gave 0 bar for ~5 min at 14:07. It doesn't touch the night window, the cold minimum or the tracker. Daytime statistics for 1 Dec are excluded.

**Underfloor isolation test.** The manifold's red (mixed flow) and blue (return) valves were closed from 30 Nov 09:25 to the morning of 2 Dec. The six downstairs zones were held at 12 °C, and an automation watched for the underfloor relay.

| Reading | bar @26 °C |
|---|---|
| Baseline, 30 Nov 02:00-03:00 | 1.139 |
| Night 1, 1 Dec 05:17 | 1.115 (−0.024 in ~26 h, mild day, ~6.5 firing hours: inconclusive) |
| Night 2, 2 Dec 03:45 | 1.117 (−0.002 to +0.002 over the first full isolated day, ~5 firing hours) |

- **How to read it:** near zero means the leak is in the underfloor; about 0.02-0.03 on a mild day means the radiator side.
- **Extended to Wednesday morning:** if the test ended at 22:00, the reopening and the overnight underfloor firing would mix the circuits into the reading.
- **Why the reopening step can't decide it alone:** the isolated underfloor water cooled as the floors went cold, which would show a pressure step of ~0.02-0.04 bar even with no leak. The step is subtracted, not read alone.

**System volume:** about 225 L in total, and the boiler's 8 L vessel is short on paper. See [doc 22](22-system-volume-and-expansion.md). That isn't the leak: the pressure never passes ~1.5 bar, and the relief valve opens at 3 bar.


## Addendum (2 Dec 2026): isolation verdict, the leak is on the underfloor side

**Result.** The tracker read 1.117 bar at 26 °C on 2 Dec (raw 1.123 at a 28.2 °C return, 10.7 °C outside), against 1.115-1.119 on 1 Dec. Over the first full day with the underfloor shut off, the change was −0.002 to +0.002 bar. A radiator-side leak would have shown ~0.025-0.035 on a day like that, and the normal rate is 0.05-0.07 bar/day. **With the underfloor isolated the loss stopped (at least 10× lower), so the leak is on the underfloor side.** The cold minimum agreed (1.11 at 27.7 °C, the same as the day before at 27.0 °C).

**What the test clears and what it doesn't.** It clears only what was hot and flowing during the test without any loss. The underfloor relay never called while the valves were shut, so everything on the underfloor side was cold and still:

| Cleared (hot during the test, no loss) | Not cleared (cold and still during the test) |
|---|---|
| Boiler and its internals | Underfloor zone valve in the control room: body, and the spindle seal under the actuator head |
| Shared primary up to the zone valve | Underfloor flow and return pipes from the zone valve to the pump group, all joints including hidden ones |
| Radiator circuits, including the eaves | Pump group: pump unions, blending valve, gauge and air vent, copper joints |
| Cylinder coils | Manifold: flow meters, air vents, fill/drain valves, loop unions, actuator inserts, and the loops in the screed |

A leak that only needs pressure would have carried on in the isolated section (it stayed pressurised). So whatever is leaking there needs heat or flow, which matches the loss following heating hours.

**Reopening (2 Dec 09:10-09:14).** The blue (return) valve was opened first, then the red (mixed flow). The pressure dipped only ~0.004 bar (1.3025 → 1.2985) and recovered. A drop of 0.1-0.2 bar had been expected from the isolated water cooling. It didn't happen because **PE-X pipe shrinks with temperature about as much as the water does** (volumetric ~4.5 × 10⁻⁴/K against water's ~3.5 × 10⁻⁴/K), so the cold section kept close to system pressure. **Lesson: a plastic-pipe section doesn't show a contraction drop when it's reopened**, and the reopening step is no evidence either way.

**Annotated manifold:** markers 1-14 on the manifold and pump group, plus the zone valve and underfloor primary run off the photo (kept with the plumber brief, not published).

**Flow meter sight glasses are dark** and can't be read. That suggests dirty system water (sludge or magnetite), so the meters are no use for balancing until the system is cleaned or they're replaced. The Hall loop's closure is therefore checked by feel.

**Next: Hall loop test (from 3 Dec).** The Hall/W.C. loop is the 6th port and has the strongest link to the loss (r = 0.87).
- Wednesday 2 Dec is the control night, with the underfloor fully in.
- Thursday morning, during a Hall call: mark the Hall flow meter's red collar with a pen dot and turn it clockwise to the stop, counting the turns. After 15-20 minutes, check by feel that the 6th return pipe stays cool. Then set a permanent 12 °C Hall override.
- Read Thursday and Friday nights against Wednesday. If the loss stops, it's the Hall loop or its unions, and the plumber pressure-tests it. If it carries on, it's the zone valve, the underfloor primary, the pump group or another loop.
- Meanwhile, while the floor is warm: tissue checks at the zone valve, the underfloor primary joints, the manifold air vents and fill/drain valves, the actuator inserts and the pump group.


## Addendum (3 Dec 2026): control night confirms it; Hall loop test started

**Control night (2 to 3 Dec, all loops open).** The tracker read **1.073 bar** at 26 °C (raw 1.074 at a 26.3 °C return, so almost no correction), against 1.117 the morning before: a loss of **0.044 bar/day**, on a mild day with one long underfloor recovery run (5.1 h). The sequence is now on, off, on:

| Night | Underfloor | Loss (bar/day) |
|---|---|---|
| to 2 Dec | isolated | −0.002 (none) |
| to 3 Dec | open | **0.044** |

The loss came back the day the underfloor was reopened, which settles that the leak is on the underfloor side. 0.044 is the baseline for the Hall test.

**Hall loop test, started 3 Dec ~09:22.** The plan was to close the Hall loop at its flow meter. On this manifold the red "collar" is only a **pull-off plastic sleeve**; under it is a tight black nut that holds the meter into the manifold, not an adjuster, so it was left alone (forcing it under pressure risks a new leak). The test runs on the **actuator alone**: the Hall zone held at a permanent 12 °C, so its actuator stays shut. With the Kitchen calling, the 6th return pipe went cool while the Kitchen's stayed warm, which confirmed the Hall actuator closes. The loop is therefore cold, with no flow, but still under pressure, which is a fair test because the leak needs heat or flow.

**Reading:** 4 and 5 Dec mornings against 0.044. Near zero (≤ 0.01) points to the Hall loop or its unions; still about 0.04 clears it and moves the search to the zone valve, underfloor primary, pump group or another loop. The Hall room temperature drifting down over the test is a second check that the actuator stayed shut.

**Lesson:** a manifold's flow meters are not necessarily shut-off valves; check what turns before putting a tool on it. Closing one loop fully is normally done on the return side (actuator off and a manual cap), or by a plumber.

## Addendum (4 Dec 2026): Hall loop test, night 1 and the day after

**Night 1 (3 to 4 Dec):** the tracker read **1.046 bar** (03:45 fallback, return 26.5 °C) against 1.073: **−0.027 bar**.
- The interval includes ~5.6 h before the test began (≈ −0.010 at the old rate) and probably a one-off ≈ −0.005 as the shut Hall loop's ~13 L cooled and contracted.
- Expected if the Hall loop were the whole leak ≈ −0.015; if not involved ≈ −0.049. **−0.027 leans towards the Hall loop being involved, possibly only part of the loss.**
- **The day after:** same-hour pairs with similar loads (12:00 and 13:00) read ~0.013 bar lower on 4 Dec than 3 Dec with slightly *warmer* water, i.e. loss continuing at roughly 0.015-0.025 bar/day. Single readings during temperature changes: a hint only.
- The test is intact: Hall demand 0 throughout, 12 °C override holding. The Hall air stays ~19.5 °C because the zones around it heat it, so room temperature is weak evidence.
- **Night 2 (to 5 Dec) decides:** about 0 to −0.005 → the Hall loop; about −0.02 → part of it; about −0.044 → not the Hall loop. Other loops' tails cross under the hall from the manifold, so a "part" result keeps those in play.

**The Hall's two thermostats differ by ~1 K, and it isn't a fault.** The Sonoff display (further in) reads +0.98 K above the Evohome sensor by the front door (mean over 254 h, sd 0.21; +0.95 not heating, +1.08 heating). Wind has no effect; outdoor temperature only a little (+0.15 K per 4 °C colder); 141 front-door openings made no measurable change 15 min later. Conclusion: **position** (cool door end, warm manifold end, confirmed by hand on the floor), with a small conduction loss through the door. Draught-proofing the door is a comfort job, not an energy one. Evohome controls the Hall on the cooler reading.

## Addendum (5-6 Dec 2026): Hall test verdict "part", what an override really tests, and the next design

**Night 2 (4 to 5 Dec, Hall shut all day):** 1.046 → **1.028 bar** = **0.018 bar/day**, against 0.035-0.044 with every loop in use. **Verdict: part.** Normalised by hours of underfloor running (the UFH relay), so a quieter Hall can't explain it:

| Interval | Loss (bar) | UFH relay h | Loss per relay hour | Note |
|---|---|---|---|---|
| 29 → 30 Nov | 0.035 | 6.1 | 0.0058 | full underfloor |
| 2 → 3 Dec | 0.044 | 5.2 | 0.0085 | full underfloor (control) |
| 3 → 4 Dec | 0.027 | 6.7 | 0.0040 | Hall shut from 09:22 |
| 4 → 5 Dec | 0.018 | 6.3 | 0.0028 | Hall shut all day |

Running hours didn't fall, yet the loss per hour fell by about 60 % ([`tools/lossnorm.py`](../tools/lossnorm.py)).

**What the Hall test actually tested (corrected 5 Dec).** The flow meters can't shut a loop, so the Hall was closed by its **actuator alone** (a permanent 12 °C override). That closes the return end only: the loop stays **connected at system pressure, just cold and still**. So the Hall's share of the loss is a leak that needs **heat or flow** (a joint or seal that weeps when hot, or the valve insert under the actuator). A leak **at rest** in any loop can't be found with actuator overrides, which is why a Dining/Family override test was dropped.

**Looking back ([`tools/leakhist.py`](../tools/leakhist.py)).** Home Assistant keeps ~10 days of state history, so the look-back starts on 25 Nov with only five clean full-underfloor days:
- The fully isolated day (1 → 2 Dec) lost **0.001 bar**: nothing outside the manifold and loops leaks at rest (zone valve, primary pipes, pump group, boiler side).
- **Outside temperature is the strongest driver** (r −0.64): colder days, more heating, more loss. Weather-matched, full-underfloor days at 5.7-7.1 °C lost 0.031-0.054; the Hall-off day at 6.2 °C lost 0.020, about half.
- Within the five days Hall hours didn't explain the spread (r ≈ 0); 25 → 26 Nov (0.129) is an outlier (the boiler pump change that night).
- **Night 3 (5 → 6 Dec, Hall shut, mild day ~9 °C):** 1.028 → 1.000 = **0.028**. Three Hall-off days average ~0.024 against ~0.044.

**Working picture:** an older leak **at rest** of about 0.02 bar/day in the manifold or loops (it was there in summer with the heating off; 13-17 Nov ran at 0.025-0.03), plus a **heat-related Hall share** that roughly doubled the loss from 18 Nov (advanced load scaling was switched off on 17 Nov, giving the Hall more hours).

**Next design (from 6 Dec):**
1. **Hall on/off blocks**, two days each so the second morning is clean: Hall normal Sun 6 + Mon 7 (override cancelled 6 Dec 10:18), Hall 12 °C Tue 8 + Wed 9; readings Tue 8 and Thu 10 at 03:45; decide on a second pair on 10 Dec. Same-week on/off days cancel most of the weather.
2. **A daily data point that outlives the 10-day history:** [`leak_tracking.yaml`](../config/homeassistant/packages/leak_tracking.yaml) stores the daily leak rate as a long-term statistic with Hall calling hours, UFH relay hours, burner hours and the outside mean, and sends a morning report. v2: the report fires only within 10 min of a new nightly reading (a Template entities reload restored the trigger sensor and sent a false report); v3: hours rounded.
3. **A manifold pressure transducer** (0.5-4.5 V, 0-80 psi, G1/4, as the boiler one) on the **return-bar drain cock**, inside the main valves ([photo](images/manifold-transducer-location.jpg)), wired to the understairs board (GPIO7, 20k/20k divider, 10 µF + 100 nF at the sensor, 100 nF at the pin). With both main valves shut, the manifold and loops are a sealed volume with **no expansion vessel**, so a leak at rest shows in hours, not days. Never seal it through a heating call. Fitting: the drain cock outlet is a parallel hose-union thread sealed on a flat washer (measured 27.7 mm over the crests); a 3/4" female × 1/4" female coupling with a flat seat, a hose washer at the drain cock, and a bonded seal at the transducer face. A tapered thread wedges after a turn or two and can't reach the washer, so the test fit is "4+ turns by hand". The permanent home is a 1/4" BSP tapping in the new end fitting when the plumber fits the manifold bypass.
4. **Plumber:** drain the manifold, pressure-test the Hall loop off the manifold (test caps, hand pump, ~6 bar, settle and re-pump), **hot as well as cold**, and the other loops while drained.
5. **Look and measure:** pin moisture meter along the Hall and W.C. grout; the W.C. floor and pan boxing (a leak near the soil pipe could drain away unseen); a thermal camera during a Hall call; at the end of the blocks, the Hall valve insert pin under its actuator (O-ring seals weep with movement).

**Lessons.**
- An actuator override is not isolation: it stops heat and flow, not pressure.
- Keep the evidence in long-term statistics; the state history is only ~10 days.
- One night is noise (±0.01 bar); design tests that compare like days, or buy sensitivity (a sealed volume with no vessel).

## Addendum (6-7 Dec 2026): block 1, the first Hall-on reading, a quiet-spell regression and a Hall dose

**Block 1 (Hall back on from 6 Dec 10:18).** The first reading after reopening the Hall, a partial day:

| Night ending | Hall | Loss (bar/day, 26 °C-corrected) | Outside mean |
|---|---|---|---|
| Sat 5 Dec 03:45 | 12 °C override | 0.018 | ~6 °C |
| Sun 6 Dec 03:45 | 12 °C override | 0.028 | ~9 °C |
| **Mon 7 Dec 03:45** | **On from 10:18** (calling 5.1 h) | **0.053** | 8.4 °C |

The highest of the series, on a mild day, within a day of reopening the Hall: the Hall share is back. One partial day; Tue 8 Dec is the first clean full Hall-on day, then block 2 (Hall 12 °C) from Tue 09:00.

**Quiet-spell regression ([`tools/coolpts.py`](../tools/coolpts.py)).** Instead of one reading at 03:45, it takes a 26 °C-corrected pressure in every spell where the system is cool and idle (burner and UFH relay off ≥ 45 min, return 18-34 °C), then splits the drop between spells over four causes: time passing, UFH relay hours with the Hall calling, UFH relay hours without it, and burner hours with the UFH off. Checked first on synthetic data with known rates (recovered them). On 14 days (n = 14):

| Cause | bar per hour | ± 1 s.e. | t |
|---|---|---|---|
| UFH relay hour **with the Hall calling** | 0.0068 | 0.0039 | 1.8 |
| UFH relay hour, **Hall not calling** | 0.0010 | 0.0030 | 0.3 |

About 7× more loss per hour with the Hall calling: the same direction as the blocks, but **not yet statistically firm** (only 9.4 Hall relay-hours in 14 days). Two terms are artefacts: the burner-only term came out **negative** (−0.0145 bar/h, physically impossible: water is still warm after radiator and hot water burns, and a return-temperature correction doesn't fully remove it), which pushed the at-rest term up to 0.077 bar/day, against 0.001 on the fully isolated day. And the house rarely idles by day (16 spells in 14 days), so the method adds little resolution over the 03:45 reading.

**Hall exposure is thin because the Hall calls when the UFH relay is off.** On 6 Dec the Hall called for 5.1 h but overlapped the UFH relay for only ~1 h: the hub's moderated UFH demand and the HCC80R drift apart ([doc 10](10-understairs-ufh-and-circuits.md)). Only the overlap heats the loop.

**Hall dose (7 Dec).** To give the regression more Hall hours: Hall temporary override to **22 °C from 09:24 to 17:30** (continuous call), within block 1 so it turns up the same variable, not a new one. Read on Tue 8 Dec at 03:45 and with `coolpts.py` again. If the leak follows the Hall, Tuesday's loss should be clearly above 0.053.

**Dose delivered (7 Dec, [`tools/mon7.py`](../tools/mon7.py)):** Hall calling 8.1 h, relay + pump 4.8 h, the loop at **58-66 °C for 2.5 h straight** from 10:00 (a single-zone call runs the manifold near boiler flow, [doc 10](10-understairs-ufh-and-circuits.md#addendum-7-dec-2026-a-one-zone-day-proves-the-low-flow-overshoot)). The hardest the Hall loop has been worked; Tuesday's reading is the test.

**Transducer:** the pin is **GPIO1** (not GPIO7 as written above; IO7 has nothing fitted). Firmware v4 is built and validated, to be flashed once the transducer is wired; it adds `sensor.understairs_ufh_manifold_pressure`.

**Lessons.**
- More readings per day only help if the system actually goes quiet by day; in December it mostly doesn't.
- A regression term that comes out impossible (negative loss) is a modelling flag, not a finding: say so and discount the terms it contaminates.
- Raising the dose of the suspect (a long Hall call) is often a faster test than waiting for more ordinary days.

## Addendum (8-9 Dec 2026): the dose that didn't scale, pressure-normalised loss, a top-up that can't be backed out, and the transducer commissioned

**The Hall dose result.** After the 8-hour Hall boost (7 Dec, 4.8 h of real heating, loop at 58-66 °C), the 03:45 reading on 8 Dec was **0.035 bar/day**, *lower* than the 0.053 of the day before. Rerunning [`tools/coolpts.py`](../tools/coolpts.py) with the dose day included, the per-hour Hall term went from 0.0068 ± 0.0039 to **−0.0001 ± 0.0022 bar (t 0.0)**. The loss does **not** scale with Hall heating hours, so the "heat-driven Hall leak" idea is refuted; a link to the Hall loop being open or shut remains.

**Loss depends on system pressure (Boyle).** The boiler's expansion vessel cushion gets stiffer as pressure rises: bar lost per litre ∝ (absolute pressure)². As the system sags between top-ups the same leak reads smaller, and after a top-up it reads larger. Scaled to a 1.2 bar cold basis, × ((1.2 + 1.013)/(P + 1.013))², P = the night's 26 °C-corrected pressure:

| Night ending | Hall | Pressure (26 °C) | Loss as read | Factor | 1.2 bar basis |
|---|---|---|---|---|---|
| Sat 5 Dec | Shut | 1.028 | 0.018 | 1.18 | 0.021 |
| Sun 6 Dec | Shut | 1.000 | 0.028 | 1.21 | 0.034 |
| Mon 7 Dec | On | 0.947 | 0.053 | 1.28 | 0.068 |
| Tue 8 Dec | On (dose) | 0.912 | 0.035 | 1.32 | 0.046 |

The Hall gap widens on this basis (~0.028 shut vs ~0.057 open). `leak_tracking.yaml` v4 adds `sensor.heating_leak_rate_norm` and puts both figures in the morning report. (The leak itself also slows at lower pressure; not modelled.)

**The top-up (8 Dec 10:22) can't be backed out cleanly.** The step was +0.335 bar (0.952 → 1.287 raw, warm). Subtracting it gives ~0.15 bar/day for that day, not credible, because (a) the 0.0027 bar/K temperature correction is too small at higher pressure (the same Boyle stiffening) and the return probe overstates a whole system that is only partly warm, and (b) fresh water gives off dissolved air as it heats, vented over the next day or so. New cold baseline: 1.10 bar. Lesson: top up immediately after a clean reading and exclude that day.

**Small checks.**
- Drain-cock joint test (7 Dec 22:29-22:39, ~10 ml on a tissue): −0.004 bar ([`tools/jointloss.py`](../tools/jointloss.py)), below noise.
- Mains water night minimum (00:30-05:30) **0.000 every night** 29 Nov-9 Dec ([`tools/wed9b.py`](../tools/wed9b.py)): no hidden mains leak.

**Manifold transducer commissioned (7 Dec).** 10k/20k divider in a four-Wago gauge box at the sensor (as the control room), 10 µF at GPIO1, firmware v4.2. Bench zero **0.464 V** (five-minute mean; the ESP32-S3 ADC reads low), bench noise **±0.0025 bar**. The first wet test found a weeping washer joint on the drain cock's parallel thread (fix: flat clean face, thicker or fibre washer; PTFE can't seal a parallel thread). With the handle shut the reading follows the manifold temperature by **+0.0022 bar/K** (R² 0.35) with ±0.01 bar noise in place ([`tools/tue8.py`](../tools/tue8.py), [`tools/wed9b.py`](../tools/wed9b.py)). **The sealed test must run cold and steady** (heating off overnight): a valved-off manifold has no expansion vessel, so a degree of temperature change swamps a leak. Expected manifold − boiler offset from the measured heights: ~+0.5 bar (~5.2 m).

**Lessons.**
- Normalise to a reference pressure before comparing leak days across a top-up.
- A dose test that refutes your hypothesis is still a result.

## Addendum (10 Dec 2026): block 2 verdict, a correction, and the gauge goes live

**Block 2 (Hall shut, second night).** Thursday 03:30-04:00, temperature-corrected: 1.057 bar against Wednesday's 1.099 → **0.042 bar/day, 0.048 on the 1.2 bar basis** (the new `heating_leak_rate_norm` sensor read 0.049).

| Hall | Nights (1.2 bar basis) | Mean |
|---|---|---|
| Shut | 0.021, 0.031, **0.048** | 0.033 |
| On | 0.068, 0.047 | 0.058 |

**Verdict: the Hall loop is not singled out.** The Hall-shut night lost as much as a Hall-on night; with the dose test (Hall harder → no more loss) the Hall hypothesis no longer leads. It isn't ruled out either.

**Correction.** On 9 Dec I summarised the blocks as "Hall open ≈ 2× Hall shut". That rested on two nights each side with night-to-night noise of ±0.01 bar, half the gap being read. It was suggestive, never a finding.

**Caveats on Thursday:** first clean night after the 8 Dec top-up (fresh water de-aerating), and the corrected value *fell* through the night (1.065 → 1.053) where earlier nights climbed: the 0.0027 bar/K correction is slightly too small at the higher pressure. Friday and Saturday (Hall back on schedule) are the cross-check.

**Method lesson.** Nightly cold readings can't separate a ~0.02 bar/day difference in 2-3 nights while top-ups and the correction add as much uncertainty. The blocks end; the next steps give yes/no answers: a sealed manifold test with the gauge, tissue checks on vents/glands/unions, and the plumber testing loops one at a time (Hall first only because it's cheap).

**Gauge live (v4.3, 10 Dec).** The weep at the drain cock was the joint never sealing: the reducer's female thread is deeper than the drain cock's male thread, so the washer was never squeezed. Fixed with a stack of four rubber washers (temporary; one thick ¾" washer to follow): about one turn from first resistance to hand-tight, then a small nip; dry on a tissue. Handle opened ~15:40: manifold 1.715 against boiler 1.323 (hot, pumped), zero offset −0.03 bar. With the handle open the gauge is part of the system, so a weep would lower **both** readings; the manifold-minus-boiler difference moves with temperature and pump state, not with a weep. Calibration point: the cold difference at 03:45. Expected ~+0.5 bar for ~5 m.

**What came out of the gauge port:** fine black particles, very likely magnetite (steel corrosion). It fits a leaking system topped up with fresh, oxygenated water, and the left zone valve that no longer seals ([doc 05](05-dhw-cylinders-expansion-and-tundish.md)). On the plumber's list: magnetic filter, inhibitor test, and a clean before new valves go in.

**Lessons.**
- Two nights a side can't carry a 2× claim when the noise is half the gap; say "suggestive" and design a yes/no test.
- A parallel-thread joint seals on its end face: check the male end actually reaches the washer.

**Photos (10 Dec).**

![Transducer commissioning, 7 Dec: zero at air pressure, ±0.0025 bar noise](images/manifold-transducer-zero-noise-2026-12-07.png)
*Commissioning (7 Dec): the transducer at air pressure, zero held within a few thousandths of a bar.*

![Transducer commissioning, 7 Dec: pressure applied and released](images/manifold-transducer-pressure-cycles-2026-12-07.png)
*Commissioning (7 Dec): pressure applied and released five times (0 to ~1.3 bar); the reading follows and returns to zero.*

![The drain cock's 3/4 inch outlet: a flat end face made for a washer](images/manifold-drain-cock-end-2026-12-10.jpg)
*The drain cock's ¾" outlet: a flat, full end face made for a washer. It never reached the washer in the reducer.*

![The reducer's female thread with its washer at the bottom](images/manifold-gauge-reducer-washer-seat-2026-12-10.jpg)
*The reducer: the washer sits at the bottom of a deep female thread, beyond the end of the drain cock's short male thread. Four washers stacked closed the gap.*

![Black particles in the water from the gauge port](images/magnetite-from-gauge-port-2026-12-10.jpg)
*What came out of the gauge port: fine black particles, very likely magnetite.*

![Flow bar with actuators and the loop compression joints](images/manifold-flow-bar-actuators-2026-12-10.jpg)
*Flow bar and actuators; every loop compression joint dry on inspection (10 Dec).*

![Return bar loop compression joints, 16 mm](images/manifold-loop-compression-joints-2026-12-10.jpg)
*Return bar, 16 mm compression joints: no crust or tide marks.*

![Manifold automatic air vent 1](images/manifold-air-vent-1-2026-12-10.jpg)
*Automatic air vent (10 bar, 110 °C), first bar.*

![Manifold automatic air vent 2 with a whitish-green crust round the cap](images/manifold-air-vent-2-crust-2026-12-10.jpg)
*The second air vent: a whitish-green crust round the cap rim, the trace of a slow weep that evaporates. A suspect for part of the loss: kitchen roll round both vents, then (if the sealed manifold falls) the caps closed for 2-3 nights to split vents from loops.*

## Addendum 11-13 Dec 2026: two sealed-manifold runs, a passing isolating valve, and the leak only when running

**Sealed manifold, run 1 (11 Dec).** Both main manifold isolating valves shut 10:49, gauge on the manifold side. The manifold fell with its own cooling, then at 13:07 a radiator call raised the boiler side 0.11 bar and the manifold followed by the same amount with its temperature still falling. Two confounders spoiled the rest: the underfloor overrides had the wrong setpoints, so the UFH pump ran against the shut valves from ~14:40 (manifold 1.55 → 1.68 bar, 26 → 35 °C); and the expected drift back down didn't happen while the boiler pump kept running. **Let-by suspected, not proven** (said so at the time, after first over-claiming it).

**Sealed manifold, run 2 (12 Dec, done properly).** Downstairs in Heating Off overnight (floor at slab temperature), upstairs heating and both hot waters off 10:17-~15:30, valves shut 10:15:

| Window | Boiler side | Manifold | Manifold temperature |
|---|---|---|---|
| Quiet, 10:15 → 15:15 | 1.21 → 0.97 (cooling after the morning firing) | **1.60 → 1.29** | 22.8 → 21.7 °C (worth ~0.01 bar) |
| Step, ~15:30 → 16:30 | 0.97 → 1.15 (upstairs firing) | **1.29 → 1.53** | still falling |

The gap to the open-valve level (boiler + 0.309) closed 0.19 → 0.12 → 0.05 → 0.025 bar with a ~45 min time constant, and the manifold followed the boiler side **down and up** with no temperature change: **a main manifold isolating valve passes, proven.** Tightening both handles gained nothing (seat or ball, not a part-open handle). The sealed-manifold method is retired; loop isolation will use the flow-meter collars and actuators. A 0.2 L/day leak behind a valve with that time constant would hold the manifold < 0.001 bar below the boiler side, so this method can't measure an at-rest leak.

**Cold day, valves open (test 0, 12-13 Dec).** Downstairs in Heating Off from Fri 22:41 to Sun 03:50, valves open (the passing valve kept the section connected even while shut). Sat 03:45 → Sun 03:45: boiler 0.982 → 0.984 bar, return 26.4 → 27.4 °C, loops 25.2 → 19.6 °C.

| | Loss (1.2 bar basis) |
|---|---|
| Raw | **0.000** |
| Loop-temperature corrected (40 % of the water, 0.0027 bar/K) | **0.009** |
| Expected for 9.9 burner hours (fit below), outside mean 3.9 °C | ~0.05 |

**With the underfloor cold and still the loss all but vanished**, on a cold day with ~10 h of radiator and hot-water firing. With the 30 Nov-1 Dec isolation (valves shut), that's two single-day tests in opposite valve states with one answer: **the leak needs the underfloor running** (hot water and/or pump pressure). That points away from a static leak (a screed pinhole or loose joint would leak around the clock at ~1.3 bar) and towards parts that change state when the underfloor runs. Ranked: air vents (vent 2 crust), actuator valve inserts, mixing valve spindle and pump unions, the UFH zone valve spindle, joints that open hot; a screed loop pipe is now less likely.

**Leak vs heating hours (context for every nightly figure).** Nightly loss against the previous day's burner hours, 4 clean nights: ~0.006 + 0.0048 bar per burner hour (weak fit; 9 Dec, a top-up gain, excluded). Fri 11 Dec's 0.081 (10.3 burner hours on the coldest day, 3.6 °C) sits ~+0.026 above it, inside night-to-night scatter: heating hours, not a new fault.

**Now running: vent caps shut (13 Dec 10:19)**, three nights; then a targeted overnight tissue round on the moving/heated parts; then loops isolated in halves.


## Addendum 13-14 Dec 2026: a method error caught, the leak follows underfloor hot flow, and an elimination order

**A method error, caught and corrected.** A quick review script (and the cold-day script, `tools/test0.py` v1) applied the 1.2 bar basis factor to each *absolute* pressure instead of to the *difference*. That factor is almost flat across the working range (0.8 bar → 1.19, 1.0 → 1.21), so every night came out ~0. Corrected (`tools/leakfix.py`, `test0.py` v2: temperature-correct each 03:45 reading, take the difference, then scale it), every night matches the live `sensor.heating_leak_rate_norm` to within 0.006. **The cold-day verdict stands** (raw 0.001, loop-corrected 0.010): its true change happened to be ~0, so the bug gave the same answer. Lesson: test a transform on a known non-zero case, not only on the case you expect to be zero.

**Vent caps night 1 (13→14 Dec).** Outside mean 8.9 °C (min 8.1), 11.1 burner hours (the floor reheating after the cold day), underfloor pump 10.0 h: loss **0.113 bar/day** (1.2 bar basis) against 0.059 expected from burner hours. The first 6.5 h of the window were before the caps were shut. Leaning, not proven: shutting the vents did not cut the loss.

**What the loss follows (7 nights, top-up excluded, `tools/dose2.py`):**

| Fitted against | r |
|---|---|
| Underfloor valve open **and** pump running (hot flow) | **+0.81** |
| Underfloor valve open | +0.79 |
| Underfloor pump running | +0.76 |
| Burner hours | +0.34 |
| Pump running with the valve shut (cold circulation) | +0.40 |
| Valve open with the pump off (hot, still primary) | +0.31 |
| Radiator relay | −0.15 |

The cold-day night (pump 0 h, radiators 9.9 h) lost 0.001. The expected loss is now taken from underfloor pump hours (**0.003 + 0.0072 bar per pump hour**), live in `leak_tracking.yaml` v5 with the residual on the leak card. Leaning: the leak needs **hot water flowing** through the underfloor circuit (a joint or seal that opens when hot), not cold pump pressure. Weak: the pump-only and valve-only hours are small and the zero night dominates every fit.

**Which zone? None stands out (`tools/zonefp2.py`, demand-weighted, hub and HCC80R outputs agree):** Family +0.88, Dining +0.82, Kitchen +0.81, Lounge +0.72, Hall +0.47 (weakest, consistent with the Hall block-2 refutation), all zones together +0.85. One leaking loop should beat the total; none does, so the loss follows **total** underfloor hot flow: the common path (pump group, manifold body, zone valve, primary run including the loft) or several loops, the first more likely.

**Checks done:** kitchen roll overnight under the actuator pins, mixing valve spindle, pump unions and zone valve spindle: all dry; no gurgling or flow meter change with the vent caps shut.

**Elimination order (decided 14 Dec), accessible parts first:** vent-cap nights 2-3 → hot tissue and crust look on the accessible joints (zone valve body and unions, understairs primaries, manifold) → **loops in halves** by weighted share (A: Dining + Family 52 %; B: Kitchen + Lounge + Hall 48 %), the only step that separates the loops from everything upstream (which stays live either way) → the loft run only if the halves show "upstream" (thermal imaging, or a pressure test of the primary leg alone). A loft humidity check was considered and dropped: the only sensor is in the loft above the eaves where the run is.

**Expansion vessel:** checked with `tools/vessel.py` (pressure rise per K between a 30 °C and a 50 °C return in each cold morning warm-up, normalised for system pressure; a rising trend = charge falling).

## Addendum 15 Dec 2026: vent-cap nights 1-2, and an air check that the data can't support

Each night is stated with its weather and heating hours first, then judged against the expected loss from underfloor pump hours (0.003 + 0.0072 bar per pump hour).

| Night to 03:45 | Outside mean / min | Burner h | Pump h | Loss (1.2 bar basis) | Expected | Residual |
|---|---|---|---|---|---|---|
| Mon 14 (caps shut from 10:19 Sun, open for the first 6.5 h) | 8.9 / 8.1 °C | 11.1 | 10.0 | 0.113 | 0.075 | +0.038 |
| Tue 15 (caps shut all night) | 12.0 / 9.7 °C | 6.1 | 4.8 | −0.003 | 0.037 | −0.040 |

**Not decisive.** The two nights point opposite ways, and on a mild night the expected loss (~0.04) is about the size of the night-to-night scatter (~±0.03). The decision rule set on 15 Dec: the caps stay shut until one night with at least 8 h of underfloor pumping has been seen with them shut; then they reopen and the loops are tested in halves.

**Air check retired.** Comparing the manifold flow-return gap by zones calling, day against day, was meant to show air building up behind the shut vents. Restricted to real heating (pump on, underfloor zone valve open for 20 min, primary above 50 °C), only two days in nine had any qualifying minutes: heat reaches this manifold in short TPI pulses, so the gap is mostly warm-up. The air test is now physical: on reopening, note whether each vent hisses or spits.

## Addendum 16-18 Dec 2026: the vents ruled out, a service drain, a bleed, and the halves test set up

Each night is stated with its weather and heating hours first (expected loss 0.003 + 0.0072 bar per underfloor pump hour).

| Night to 03:45 | Outside mean / min | Burner h | Pump h | Loss (1.2 bar basis) | Expected | Residual | Note |
|---|---|---|---|---|---|---|---|
| Wed 16 | 12.5 / 9.5 °C | 4.5 | 4.4 | 0.030 | 0.035 | −0.004 | caps shut, night 3 |
| Thu 17 | 7.5 / 4.5 °C | 7.9 | 5.9 | − | − | − | void: service top-up |
| Fri 18 | 7.0 / 3.7 °C | 8.7 | ~7.1 | − | − | − | void: bleed, gauge fit, board offline |

**The manifold vents are ruled out.** The two capped nights (−0.003 and 0.030) sit on the same line as the open mild nights (0.047 and 0.013 at the same pump hours), so capping made no measurable difference. On reopening (16 Dec, pump off) neither vent hissed or gave water, and kitchen roll under both stayed dry through 163 min of underfloor pumping. A weep below ~0.02 bar/night would still be inside the scatter, so this is "no measurable effect", not "proven dry for ever". The caps stay open (their normal state).

**Annual service, 16 Dec.** The plumber isolated the boiler only (the rest of the system stayed full), drained it 14:45-16:05 and refilled; reopening topped the whole system up from 0.92 to 1.33 bar cold. With the boiler empty the pressure transducer read 0.024-0.037 bar: a **zero offset of about +0.03 bar**. Leak figures are differences, so they are unaffected; absolute readings are about 0.03 high. After the refill the pressure fell ~0.2 bar over the first evening while the system circulated (air from the drained boiler leaving through the vents, plus the pump-on offset at the first reading), then held flat from midnight (1.091 → 1.086 in 4 h, pumps off).

**Radiator bleed, 17 Dec.** Air came only from the always-open towel rail (the stand-in bypass, which sees flow on every burn) and the top-floor guest towel rail (the highest point, rarely flowing); every other radiator and the underfloor pump gave water at once. The bleed plus fitting the flow-bar gauge cost about 0.19 bar (1.015 at 14:00 to 0.798 at 03:45, less ~0.03 of normal loss). Bleeding was done between heating cycles with the water still hot, so the individual drops can't be separated from cooling.

**A second transducer on the flow bar** (17 Dec, on the flow-bar drain cock, same gauge box as the return bar). Flow bar minus return bar is the pump's push across the loops: a flow and resistance indicator, not a leak locator (both bars read the same with the pump off). Fitted before an open-air zero, so it will be zeroed against the return bar with the pump off.

**Gauge box layout.** Each of the four 221-series clamps sits in a row so every part only bridges neighbouring clamps: raw signal | divided signal | ground | 5 V, with the 10k across the first pair, the 20k across the next, and the 10 µF and 100 nF across ground and 5 V. No component leg crosses another clamp.

**A backup for pump hours.** The leak model needs underfloor pump hours from the understairs board, which was offline for part of 17 Dec. Tested over eight days: the HCC80R's own output demands and the Evohome zone demands over-read by 1-9 h a day (the HCC80R reports demand during its own off-time, and the pump only runs while an output is actually on). The underfloor relay under-reads every day by 0.9-2.9 h; **relay hours + 1.8 h** matches with a spread of ~0.55 h, about ±0.004 bar. That is the backup when the board is offline.

**Next: the loops in halves, A-B-B-A.** Half A = Dining + Family, half B = Kitchen + Lounge + Hall, one half held at a permanent 12 °C override per night (actuators shut at the return end, loops cold, no flow), switched at the same evening time each day. The order A, B, B, A cancels the slow pressure fall over the four nights. Because the comparison is A nights against B nights, a small post-service shift in the overall rate cancels too.

**Lessons.**
- A service drain lands inside a measurement night: ask for the times, and treat that night as void.
- Bleed with the heating off for 30 min, not between cycles, or the drops can't be measured.
- Test a stand-in input against the real one over a week before trusting it.

**Gauge box layout (recorded 17 Dec).** Each pressure-transducer junction box uses one row of Wago clamps in the order **raw signal | divided signal | GND | 5 V**. The 10k resistor bridges raw to divided, the 20k bridges divided to GND, and the 10 µF + 100 nF capacitors bridge GND to 5 V, so every part spans only neighbouring clamps and nothing reaches across another Wago. The control-room boxes and the two understairs boxes (return bar, flow bar) are built the same way.

