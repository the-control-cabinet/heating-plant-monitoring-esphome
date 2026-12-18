# 10 · Understairs Board: Underfloor Heating Plant and Circuit Monitoring

[← Back to README](../README.md) · Firmware: [`config/esphome/understairs-monitor.yaml`](../config/esphome/understairs-monitor.yaml)

## Why a second board here
The **underfloor heating (UFH) plant** (mixing valve, UFH pump, 6-zone manifold, and the Honeywell **HCC80R** UFH controller with its **HCS80** 3-zone expansion) sits in the understairs closet, as does the **consumer unit**. A board there can monitor:
- the UFH controller and pump, with a current clamp on the HCC80R's supply (fitted 4 Dec; the pump's own core had no room for the clamp, so it reads controller + actuators + pump)
- the cooker circuit, with a clamp at the consumer unit (the oven isolator goes straight into a back box, so there's no accessible cable at the oven). Consumer-unit work is for the electrician: the incoming tails stay live with the main switch off.
- the UFH flow and return temperatures after the mixing valve
- (proposed) UFH manifold pressure, for leak isolation
- plus BLE proxy and scanner duties for that part of the house

## Status
**Commissioned 4 Dec 2026.** Manifold flow and return NTCs (100 nF each), a 5 A clamp on the whole HCC80R supply, USB-C power from a hall socket. Live in Home Assistant as `sensor.understairs_*` / `binary_sensor.understairs_*`, with its own alert package ([`ufh_manifold.yaml`](../config/homeassistant/packages/ufh_manifold.yaml)) and card. The primary flow probe (ordered) and the cooker clamp (electrician) are commented out in the firmware until fitted. Details: the 4 Dec addendum below.

When the board was first flashed with **nothing attached**, it reported plausible-looking values: about 4.3-4.5 A "cooker", 0.83-0.85 A "pump", and a 68.6/62.9 °C manifold with a 4.3-7.2 K ΔT. Those were **floating-input readings**. Unconnected ADC pins pick up noise, and the ct_clamp and NTC maths turn it into convincing numbers. Lesson: **never trust a reading until the sensor is connected and checked against a known value.** It happened again on 4 Dec: an unwired GPIO4 read 77-105 °C and an open cooker input 0.31 A, so both are now disabled in the firmware until their sensors are fitted.

## Points

| Point | GPIO | Sensor | Circuit | Status |
|---|---|---|---|---|
| HCC80R supply current (controller + actuators + pump) | GPIO10 (cap anchor GPIO12) | **SCT013-005** (5 A = 1 V RMS) | IO16 (held high, 3.3 V) -10k- GPIO10 -10k- GND bias; clamp → 10 µF → bias node | ✅ 4 Dec · pump ~0.36 A, actuators ~0.01 A each |
| HCC80R state / UFH pump running | derived | - | Standby < 0.03 A · actuators open, pump off < 0.20 A · pump running ≥ 0.20 A (provisional) | ✅ 4 Dec |
| Cooker circuit current | GPIO2 (cap anchor GPIO40) | **SCT013-030** (30 A = 1 V RMS) | 3V3 → IO38 post -10k- GPIO2 -10k- GND | Disabled in firmware · clamp at the CU: electrician |
| UFH manifold flow (mixed) | **GPIO6** | NTC 10k B3977 strap-on | 3V3-10k-GPIO6-NTC-GND + 100 nF | ✅ 4 Dec |
| UFH manifold return | GPIO5 | NTC 10k B3977 strap-on | as above | ✅ 4 Dec |
| UFH ΔT | derived | - | Flow − return, every 10 s | ✅ |
| UFH manifold flow too hot | derived | - | Flow > 60 °C | ✅ |
| UFH primary flow in (from the boiler, before the mixing valve) | **GPIO4** | NTC 10k B3977 (TT0P, C3) | 3V3-**3.3k**-GPIO4-NTC-GND (hotter water) | Disabled until the probe arrives |
| UFH primary return out | - | - | - | Dropped: reads the same water as the manifold return |
| **UFH manifold pressure** (proposed) | **GPIO1** | 0-5 bar 0.5-4.5 V transducer | Sensor-10k-GPIO1-20k-GND | 📐 Proposed |
| Board health, BLE proxy | - | - | Uptime, Wi-Fi signal; passive BLE proxy | ✅ |

**Posts:** IO12, IO15, IO16 (driven high as a 3.3 V terminal), IO38 and IO40 are used as wiring junctions; IO15/IO12/IO38/IO40 must never be configured in the firmware.

Free ADC1 pins after the proposal and the primary probes: GPIO3, 8 and 9.

**Clamp choice:** SCT013-005 for the pump (≈0.3-1 A load needs the 5 A range for resolution); SCT013-030 for the cooker (several amps up to circuit rating). An opto input on the pump was considered. The clamp was chosen because it shows **how hard** the pump is working (speed or mode), not just on/off.

## UFH temperature probe placement
After the mixing valve the pipework is **steel fittings through the pump into the manifold**, not two clean copper runs. Options, best first:
1. **Flow:** on the steel pipe between the pump outlet and the flow rail (or on the flow rail's end cap). **Return:** on the return rail body or its outlet pipe before the mixing valve.
2. Use **thermal paste and lagging over each probe**, so it reads the pipe and not the closet air.
3. **Cross-check** against the mixing valve's set temperature and the manifold's own dial thermometers, if fitted.

The ΔT (flow − return on the mixed side) shows how much heat the floor is taking. Typically it's 5-10 K when zones are calling.

## What the HCC80R can (and can't) provide
- The **HCC80R has no integration ports** to wire into.
- Its data is available **over RAMSES-II** through the ramses_esp gateway ([Evohome repo](https://github.com/the-control-cabinet/evohome-heating-controls-ramses-integration)): **per-zone heat demand** for the six UFH zones (fixed in ramses_cc 0.60.10), zone temperatures and setpoints, and the controller's demand to the UFH BDR91.
- **The combined picture:** RAMSES zone demand (what's asked for) + pump current (pump running and how hard) + mixed flow/return ΔT (heat delivered) + UFH BDR91 opto (boiler call). That's a complete UFH plant view.
- **Diagnostics it enables:**
  - pump running with no zone demand (overrun, or a stuck relay)
  - zones demanding with no ΔT (closed actuator or airlock)
  - a ΔT that's too high (low flow, so check the manifold flow meters)

## Proposed: manifold pressure for leak isolation
The UFH loop is part of the **same sealed primary system** as the boiler, so in normal running a manifold sensor reads about the same as the boiler sensor (allowing for the height difference). Its value is during the **slow-leak investigation** ([doc 04](04-pressure-and-leak-diagnosis.md)):
- With the **manifold isolated** from the rest of the system, a sensor on the manifold side shows directly whether the **UFH circuit itself** is losing pressure, while the boiler sensor watches everything else.
- Two sensors give a **split-system pressure test without a pressure-test kit**.
- Fit it on a spare manifold port (drain or vent tapping) with the right G1/4 adaptor. The 10k/20k divider puts it on GPIO1.

## Guards against false readings (in the firmware from 3 Dec)
- **NTC open or short circuit:** resistance above 200 kΩ (probe missing) or below 100 Ω (short) publishes *unknown* rather than a temperature. This is also why the primary pins show unknown until their probes are fitted.
- **Clamp noise floor:** below 0.05 A (pump) or 0.3 A (cooker) reads 0 A. Provisional: set from the pump-off and cooker-off readings at commissioning.
- **Plausibility:** the binary sensor "UFH Manifold Flow Too Hot" turns on above 60 °C (UFH should run cooler, typically 35-50 °C after mixing): a sensor, mixing valve or HCC80R high-limit fault.
- **Recorder load:** temperatures report on a 0.1 K change, the clamps on 0.005 A (pump) and 0.05 A (cooker), and the ΔT is computed every 10 s.

## Calibration
- **Clamps:** zero with the circuit off; compare with a clamp meter while running → `calibrate_linear`. A pump draws little, so consider 2-3 turns through the 5 A clamp.
- **NTCs:** two-point check against a reference thermometer, or against the manifold dial thermometers when stable.
- **Pressure:** a single-point offset against a gauge, as in [doc 04](04-pressure-and-leak-diagnosis.md).

## Addendum (16-18 Nov 2026): UFH plant observations

- **Pump:** electronic circulator (RS 25-6EA): modes I/II/III, AUTO, CP1/CP2, PP1/PP2 and night mode, with a live watts display. Found on **III (fixed maximum)**: 45 W with one loop open. The squeal at start-up is the pump at full speed against thermal heads that are still closed (they take 3-5 minutes to open). Planned after the morning-watch week: **III → CP1** (constant pressure, normal for UFH manifolds), one change at a time, watts recorded before and after.
- **Mixing valve:** set ~50 °C; manifold gauge 50-55 °C. The floor is screed with porcelain tiles, so 50 °C is acceptable; a **45 °C trial** is planned only if the rooms reach setpoint with demand to spare.
- **Manifold combination gauge:** 0-16 bar over a ~25° arc, unreadable to better than ±0.3 bar. Pump-off it read ~1.8-2 bar against 1.22 + 0.58 (same 5.87 m height as the mains measurement) = 1.8: the gauge works, but pump head can't be measured with it. A 0-4 bar gauge or a sensor here stays on the plumber list.
- **HCC80R outputs:** after stray zones 7/8 were cleared (17 Nov) the HCC80R broadcasts only its bound outputs (6 instead of 8), which froze the output sensors until the decoder was changed to accept any length ([Evohome repo B8](https://github.com/the-control-cabinet/evohome-heating-controls-ramses-integration/blob/main/docs/B8-ufh-demand-decoding.md)).
- **Lounge:** one of the two Lounge loops (door / front-window end) has no power at its actuator (cold head, pin down). Wiring fault on HCC80R output 2, to trace with the controller isolated.

## Addendum (3 Dec 2026): clamp location, primary-side probes, commissioning plan

**Pump clamp at the HCC80R, not the consumer unit.** The pump shares a circuit at the consumer unit, so a clamp there would read everything else on it too. Inside the HCC80R wiring centre the pump has its own live core: with the local isolator off, the clamp goes round that single core. The SCT013-005 was already sized for the pump (RS 25-6EA, ~45 W on III, so ~0.2-0.4 A). A second clamp upstream of the HCC80R was considered and dropped: the controller's own draw is a few watts, below the clamp's useful resolution.

**What the pump clamp adds:** pump running (overrun, or a stuck relay with no zone demand), how hard it works (watts by speed or mode, before and after the planned III → CP1 change), and runtime per day for the leak and short-cycling work.

**Primary-side probes.** Two places on the boiler side of the mixing valve were reviewed:
- **Primary flow in (fitted when it arrives):** physical proof the underfloor zone valve has opened and hot water has arrived, the mixing valve's job (primary in vs mixed flow out), and with the control-room boiler flow, the flow-pipe loss and delay.
- **Primary return out (not fitted):** the manifold return splits at a tee, part back through the mixing valve and the rest to the boiler: the same water, so it reads the same as the manifold return probe. **Return-pipe loss** is measured without it: manifold return minus boiler return, taken only when the underfloor is the only call (radiators and both hot water zones off; there's no bypass at the boiler). The losses will be small, so the probes get a standing-offset check against each other first (plant at room temperature, no heat).
- **Order:** 2 × TT0P 10k NTC, B3977 (C3 curve; the C8 version is B3435 and would read several degrees out when hot), 2 m lead: one for primary flow, one spare.

**Commissioning steps (4 Dec):**
1. Board mounted and powered by USB-C from a hall socket (5.1-5.2 V supply, plug labelled). Watch uptime for brown-outs on the long lead.
2. Dividers: 8 × 10 kΩ (two clamp bias pairs, four NTC pull-ups), 4 × 100 nF, 2 × 10 µF.
3. Manifold flow and return probes with paste and foam tape, clear of the Hall loop port while the Hall test runs.
4. Pump clamp in the HCC80R (isolator off, times noted).
5. Flash the new firmware, check each NTC against the manifold dial thermometers, and set the pump clamp's noise floor from a pump-off reading.

## Addendum (4 Dec 2026): commissioning, first readings and what uses them

**As wired.**
- **Probes:** manifold flow on GPIO6 and return on GPIO5, strapped to the manifold bar ends with paste and foam tape, 10k pull-ups and 100 nF on each. The flow probe moved from GPIO4 to GPIO6 because the GPIO4 terminal had no room; GPIO4 keeps a 3.3k pull-up for the primary flow probe.
- **Clamp:** the 5 A clamp went round the HCC80R's incoming live, not the pump's core (no room inside the case; the lid isn't quite flush, a junction box with a pump-only clamp is on the list). So it reads the controller, the actuators (~0.01 A each) and the pump (~0.34-0.37 A). The sensor was renamed **"UFH Controller Supply Current"** to say so, and a text sensor turns it into bands.
- **A spare GPIO as a 3.3 V terminal:** the 3V3 terminals were full, so IO16 is driven high (`switch` gpio, `ALWAYS_ON`, internal) and feeds the top resistor of the clamp's bias divider (~0.17 mA). The ct_clamp maths removes the DC bias, so its exact value doesn't matter.

**First readings (4 Dec evening).**

| Time | Flow | Return | ΔT | HCC80R | Note |
|---|---|---|---|---|---|
| 18:11 | 31.3 | 31.0 | 0.1 | 0.358 A | probes just fitted |
| 18:14 | 48.7 | 30.2 | 17.9 | 0.366 A | first call: cold floor takes a lot of heat |
| 18:25 | 45.5 | 35.2 | 10.2 | 0.373 A | floor warming |
| 19:34 | 48-50 | 35 | 13-15 | 0.37-0.39 A | steady call |

- The manifold flow rises within a minute of a UFH call and holds about **45-50 °C** while the boiler flow is 54-66 °C: the mixing valve works.
- UFH calls were 11-12 min each (UFH relay IN7 and the RAMSES relay agree).
- With the pump off the strap-on probes drift to the cupboard temperature, so everything that judges heat delivery is gated on the pump running.

**Home Assistant side.**
- **Entity IDs** came up as a mix of `esp32_understairs_*_2` and `hall_esp32_understairs_*` names (the board had been offline for weeks). They were renamed in one go through the entity registry's websocket API ([`tools/understairs_entity_rename.py`](../tools/understairs_entity_rename.py): dry run first, refuses to delete anything still reporting), which keeps history and long-term statistics. ESPHome had already removed the entities the board no longer reports.
- **Package [`ufh_manifold.yaml`](../config/homeassistant/packages/ufh_manifold.yaml):** highest zone demand; manifold flow and ΔT recorded only while pumping; pump run time today and duty over 24 h; flow maximum over 24 h; too-hot count; five alerts (flow > 60 °C for 2 min with the pump on; pump not running 10 min into a call; pump on and UFH calling for 20 min with the manifold below 30 °C; a probe with no reading for 10 min; board offline 15 min), all behind `input_boolean.alerts_ufh_manifold`.
- **Existing alerts** ([doc 15](15-alerts.md)): the short-cycling alert and "zone calling but not warming" now carry the manifold readings; the 21:30 digest gains a UFH line.
- **Card:** [`ufh-manifold-card.yaml`](../config/homeassistant/dashboards/ufh-manifold-card.yaml), the entities plus 24 h graphs of the temperatures (fixed 20-80 °C), the calls/pump/burner, and the six zone demands.
- **Analysis:** [`tools/ufhan.py`](../tools/ufhan.py) prints a 5-minute timeline and a per-call table (flow rise, peak, ΔT, amps, burner minutes, boiler flow, lag to +2 K) from the recorder, read-only.

**Lessons.**
- A spare GPIO driven high is a tidy extra 3.3 V terminal for a few milliamps.
- ESPHome builds the unique ID from the entity name: renaming a sensor in the YAML creates a new entity. Name things right before the first flash, or rename only in Home Assistant afterwards.
- The bias network and the NTC pull-ups make an empty input look like a real sensor. Disable a block until its sensor is fitted.

**Next:** re-set the current bands and the pump threshold from a full day of data; the first full-day analysis (floor warm-up time against the schedules, pump against the UFH relay, gas when only the underfloor calls); the primary flow probe (mixing fraction); the pump-only clamp; a terminal strip for the resistors and capacitors.

## Addendum (5-6 Dec 2026): overshoot, current bands, the pump follows the HCC80R, and the Evohome coupling

**Overshoot ([`tools/overshoot.py`](../tools/overshoot.py), [`tools/slug.py`](../tools/slug.py)).** 14 of 18 pump runs peaked above 55 °C (24 h max 62.6 °C; "TOO HOT" 6 times on 5 Dec). The mixing valve is not mis-set: with 4+ zones it settles at 48-53 °C. Two causes, both needing a hot boiler flow:
- **Low flow through the mixing valve:** single-zone calls (one or two loops, e.g. optimum start at 04:33) held **59-61 °C** for 23 min at a 65-68 °C boiler flow. A thermostatic mixer can't control at very low flow.
- **Restart slug:** in the cross fitting under the pump, boiler flow in (via the mixing valve) and boiler return out are joined. With the UFH pump stopped and the zone valve open, hot water circulates under the pump; the next pump start pushes it past the probe in the first minute. Seen live on 5 Dec 19:45: relay on, pump off, manifold flow 22.6 → 33.4 °C with no flow, return unchanged. The data test (stops with the relay on: early peak 54.4 °C vs 40.8 °C) is confounded by boiler flow, which tracks the relay; the live reading is the cleaner evidence.
- Radiators were also calling in 12 of 14 overshoots, so "UFH-only call" was ruled out.

**Current bands (48 h, [`tools/bands.py`](../tools/bands.py)).** Two clean bands: **0.04-0.06 A** (controller, plus actuators at ~0.005 A each, not separable) and **0.32-0.42 A** (pump); the 0.20 A threshold is right. 44 single-sample 0.000 A dropouts made 5-8 s false stops. A brief **0.08-0.20 A** band appears with the pump off when several thermal actuators warm up (0.117 A, then the pump at 0.402 A a minute later).

**The pump follows the HCC80R, not the UFH relay.** Relay on with 1-2 actuators: median 0.056 A (pump mostly off); relay off with 5-7 actuators: 0.35 A (pump on). The HCC80R manual: the pump starts "with a time delay" when a zone is active and stops "as soon as all the valves are closed"; the pump cable runs into the HCC80R box. **Saturday 5 Dec:** relay on 4.4 h but the pump ran in only 2.1 h of it (48 %); pump on with the relay off 3.4 h (cold circulation; flow fell 53 → 34 °C at one point). **Night of 5 Dec:** every UFH zone demand was 0 from 22:19, yet the downstairs hub held the UFH relay demand at 19 % and cycled the relay ~4 min every 20 min until 00:09, after its UFH valve demand finally updated to 0 at 23:51: ~1 h 45 min of boiler calls with no room asking. These are the **Stage 3 baseline**.

**Why (research, 5 Dec; detail in the Evohome repo [B9](https://github.com/the-control-cabinet/evohome-heating-controls-ramses-integration/blob/main/docs/B9-ufh-and-radiator-behaviour.md)).** Standalone, the HCC80R switches its boiler relay "depending on the valve setting", in step with its pump. Under Evohome the central controller "calculates the heat demand and communicates it to the boiler relay", moderating the HCC80R's demand on its own cycle (3/h, 5 min minimum, the steep F9 curve: 55 % zone demand became 19 % valve demand on 5 Dec). Honeywell's diagrams assume hydraulic decoupling (bypasses, low-loss header) to absorb the gaps; this system has none yet. Rebinding the UFH BDR91 to the HCC80R is not documented under Evohome and was not pursued.

**No manifold bypass** (photos, 27 and 30 Nov): bar ends carry only an air vent and a drain cock each; the pump group has the pump, a thermometer, the red/blue main valves and the mixing valve. A fixed-speed (I/II/III) pump with a thermostatic mixer and nine actuated loops is the case where suppliers fit a differential bypass; it was likely missed at the original install and exposed by Evohome/HCC80R cycling and optimum start.

**What fixes what:**

| Problem | Fix |
|---|---|
| Low-flow overshoot | Manifold differential bypass (plumber, ~0.2-0.3 bar opening); parked interim: hold the Utility loop open (actuator off) after the leak blocks |
| Restart slug, UFH short burns, hub run-on | Stage 3: Home Assistant decides the UFH relay from the HCC80R's own outputs |
| Radiator-only short cycling | Towel rail now, automatic bypass permanently (doc 18) |

**Firmware v2/v3 (5 Dec, flashed 6 Dec 10:15):** states Pump off / **Actuators opening** (0.08-0.20 A) / Pump running; pump-running `delayed_off: 15s`; manifold probes drop readings outside 0-90 °C (a 118.9 °C spike). **Pump settings:** UFH pump III → CP1 trial **withdrawn** (loop ΔT 12-21 K at full speed already means too little flow; CP1 would cut it further); mixing valve 45 °C trial stays parked (it fixes neither cause). A power meter (PZEM-004T) to see each actuator was considered and dropped (it needs a 230 V connection at the HCC80R spur).

**Lessons.**
- Five-minute averages smear a stop-start pump into fake intermediate currents; judge bands from raw readings.
- Two controllers sharing demand figures but not timing will drift apart; the plumbing has to absorb it, or one controller has to decide.

## Addendum (6 Dec 2026): pump timing, RAMSES update rates, Hall on vs off, and the transducer pin

From [`tools/sun6eve.py`](../tools/sun6eve.py):
- **"Actuators opening" leads the pump start by a median 10 s** (8-40 s, n = 15): the HCC80R's pump delay, now visible.
- **RAMSES is too slow to steer on:** the HCC80R's relay demand updates about every 4 min, zone demands every 3-12 min, the hub's UFH valve demand ~6 min, the UFH BDR91's relay demand ~15 min. The clamp (every 2 s) is the fast signal for Stage 3.
- **Relay/pump overlap:** 47 % on Sat (Hall shut) vs **57 %** on Sun (Hall on).
- **UFH-only burns:** Sat 34 (median 3.7 min, 4 under 3 min), Sun 36 (4.8 min, 10 under 3 min).
- **Manifold above 60 °C:** 5.5 % of pumping time on Sat (Hall shut) vs **1.6 %** on Sun (Hall on); one more loop open, less overshoot. That supports the low-flow cause.
- No burner starts without a call in three days.

**Transducer pin: GPIO1** (ADC1, beside the other analogue inputs). IO7 has nothing fitted (an earlier note about a 10k there was wrong). Firmware v4 adds "UFH Manifold Pressure" (×2 divider, 0.5-4.5 V → 0-5.516 bar, NaN outside 0.3-4.8 V, median 7 + 15-sample average, delta 0.002 bar); it'll be flashed and published once the transducer is wired.

## Addendum (7 Dec 2026): a one-zone day proves the low-flow overshoot

On 7 Dec the Hall was the only underfloor zone calling for most of the day (a weekday, other zones set back), held at 22 °C from 09:24 to 17:30 for the leak dose ([`tools/mon7.py`](../tools/mon7.py), [`tools/hallcurve.py`](../tools/hallcurve.py)).

**Calling vs heating.** The Hall called for 8.1 h; the UFH relay was on for 5.5 h of it (68 %) and relay + pump together for 4.8 h. Other zones joined for 1.8 h in the afternoon and evening.

**Overshoot, one loop's flow:**
- **09:48-12:56, 189 minutes continuously above 60 °C, peak 65.8 °C**, with the boiler flow at 66-67 °C: the manifold ran within 1-2 K of the boiler. With one loop's flow the thermostatic mixer barely mixes.
- 55 % of the day's pumping time above 60 °C, 12 % above 65 °C; 17 too-hot events; 24 h max 66.0 °C.
- Once other zones joined, control came back: only 1-4 minute bursts above 60 °C.
- That is the low-flow cause shown cleanly (5 Dec had only inferred it), and exactly the case a manifold differential bypass fixes.

**Boiler on a one-zone call:** 29 burns, median 5.6 min, 4 under 3 min; boiler flow max 69.8 °C.

**The room (detail in the Evohome repo [B9](https://github.com/the-control-cabinet/evohome-heating-controls-ramses-integration/blob/main/docs/B9-ufh-and-radiator-behaviour.md)):** +0.44 K per hour of real heating after a ~1 h lag; from 13:00 the Hall's demand sat at 68-70 % but real heating fell to ~15 %, so it stalled at 21.2 °C, 0.8 K short; after the boost it held 21.2-21.3 °C for over an hour with no heat (screed storage).

**Lessons.**
- A single-zone call is the worst case for a thermostatic mixer with no bypass; test the worst case on purpose when you can.
- Calling time, relay time and pump time are three different numbers; only their overlap heats the floor.

## Addendum (8-9 Dec 2026): the single-zone rule, and Dining's solo mornings

**Overshoot vs zones calling** (8 Dec, Hall shut; [`tools/tue8.py`](../tools/tue8.py)):

| Zones asking while pumping | Pumping time | Above 60 °C |
|---|---|---|
| 1 | 0.8 h | 12 % |
| 2 | 1.1 h | 0 % |
| 3+ | 3.8 h | 0 % |

All four overshoot episodes that day (04:53-05:41, peak 62.1 °C, boiler flow 65-66 °C) were **Dining alone**. The thermostatic mixer overshoots only on single-zone flow, whichever zone it is.

**Dining starts alone every morning** ([`tools/now9.py`](../tools/now9.py)): optimum start brings it on at **04:33-04:36** (05:50 on a mild day), Family at 05:09-07:12, Kitchen and Hall about 06:33. **Dining calls alone for 54-153 minutes each morning**, causing the daily overshoot and a share of the short underfloor burns. It is also still 0.4-0.8 K under its 19.5 °C target at 08:00.

**Efficiency cost.** Condensing share of burn time was 43 % on the one-zone boost day (7 Dec) against 62-74 % otherwise ([`tools/sweep8.py`](../tools/sweep8.py)): single-zone flow returns hot water to the boiler.

**Decision item (after the leak blocks, one change at a time):** end the Play room 19 °C trial (started for the stairs draught into Dining; effect not measurable); Dining to 19.0 °C (later, shorter solo start); switch optimum start off downstairs and give Dining and another zone a common start; stop the stairs draught at source; and the manifold differential bypass (plumber).

**Lesson.** A controller's optimum start, per zone and independent, can create the very single-zone condition the hydraulics can't handle.

## Addendum (10 Dec 2026): the Hall blocks end, and the decision item moves to 11 Dec

Hall back on its schedule 12:14 (blocks ended, [doc 04](04-pressure-and-leak-diagnosis.md)). Dining's first call on 10 Dec was 07:19 (mild night), so no single-zone overshoot that morning. The Dining / Play room / overshoot decision (recommended: start a second zone, Kitchen, with Dining's early start so the mixer never runs one zone; alternatives: the bypass alone, or the mixing valve at 45 °C) is taken on 11 Dec, one change at a time.

The UFH manifold card gains manifold pressure, the 10-minute pressure and boiler pressure rows and a 48 h pressure graph.

## Addendum 16-17 Dec 2026: the board moved, a second transducer, two turns on the clamp (firmware v4.8)

- **Moved and rewired:** fixed to the wall, cable trays finished, a new 6 m USB lead. Back online 17 Dec 19:59 with the HCC80R clamp and the primary flow probe; the manifold flow and return probes and both gauge boxes follow.
- **HCC80R supply clamp on two turns:** double the signal, finer resolution; the firmware scale went from 5.0 to 2.5 A per volt so the pump-state bands still apply (pump running 0.33-0.38 A as before). Idle now reads ~0.00-0.01 A: the old 0.04-0.06 A "floor" was mostly noise.
- **Flow-bar transducer (GPIO4)** and **cooker clamp (GPIO2)** in the firmware since v4.5/v4.6; the cooker clamp goes on at the consumer unit next. With nothing connected, those inputs float and read nonsense (two pressures near 2 bar, a cooker current of 1.2 A): ignore until wired.
- **6 m USB:** the transducers are ratiometric and the firmware doesn't correct for the supply, so the 5 V at a gauge box is to be measured before trusting absolute pressures.
