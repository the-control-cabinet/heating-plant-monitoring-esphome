# 10 · Understairs Board: Underfloor Heating Plant and Circuit Monitoring

[← Back to README](../README.md) · Firmware: [`config/esphome/understairs-monitor.yaml`](../config/esphome/understairs-monitor.yaml)

## Why a second board here
The **underfloor heating (UFH) plant** (mixing valve, UFH pump, 6-zone manifold, and the Honeywell **HCC80R** UFH controller with its **HCS80** 3-zone expansion) sits in the understairs closet, as does the **consumer unit**. A board there can monitor:
- the UFH pump, with a current clamp on the pump's live core inside the HCC80R wiring centre (corrected 3 Dec: it was shown at the consumer unit, but the pump shares a circuit there)
- the cooker circuit, with a clamp at the consumer unit (the oven isolator goes straight into a back box, so there's no accessible cable at the oven). Consumer-unit work is for the electrician: the incoming tails stay live with the main switch off.
- the UFH flow and return temperatures after the mixing valve
- (proposed) UFH manifold pressure, for leak isolation
- plus BLE proxy and scanner duties for that part of the house

## Status
**Firmware rebuilt 3 Dec with the guards below; first wiring and commissioning 4 Dec** (manifold flow/return NTCs, pump clamp at the HCC80R, USB-C power from a hall socket along the skirting and door frame, as there's no socket in the closet). The cooker clamp waits for the electrician.

When the board was first flashed with **nothing attached**, it reported plausible-looking values: about 4.3-4.5 A "cooker", 0.83-0.85 A "pump", and a 68.6/62.9 °C manifold with a 4.3-7.2 K ΔT. Those were **floating-input readings**. Unconnected ADC pins pick up noise, and the ct_clamp and NTC maths turn it into convincing numbers. Lesson: **never trust a reading until the sensor is connected and checked against a known value.** Guards are added below.

## Points

| Point | GPIO | Sensor | Circuit | Status |
|---|---|---|---|---|
| UFH pump current | GPIO10 (cap anchor GPIO12) | **SCT013-005** (5 A = 1 V RMS) | 3V3-10k-GPIO10-10k-GND bias; clamp → 10 µF → bias node | Firmware ✅ · clamp on the pump live core in the HCC80R (4 Dec) |
| UFH pump running | derived | - | Current > 0.10 A | Firmware ✅ |
| Cooker circuit current | GPIO2 (cap anchor) | **SCT013-030** (30 A = 1 V RMS) | Same bias/coupling network | Firmware ✅ · clamp at the CU: electrician |
| Cooker on | derived | - | Current > 1.0 A | Firmware ✅ |
| UFH flow temperature (mixed) | GPIO4 | NTC 10k B3977 strap-on | 3V3-10k-GPIO4-NTC-GND + 100 nF | Firmware ✅ · probe placement to decide |
| UFH return temperature | GPIO5 | NTC 10k B3977 strap-on | as above | Firmware ✅ · probe placement to decide |
| UFH ΔT | derived | - | Flow − return | Firmware ✅ |
| UFH primary flow in (from the boiler, before the mixing valve) | **GPIO6** | NTC 10k B3977 strap-on (TT0P, C3 curve) | as above; pull-up and 100 nF fitted now | Firmware ✅ · probe ordered 3 Dec |
| UFH primary return out | GPIO7 | - | pre-wired only | Not planned: reads the same water as the manifold return (see below) |
| **UFH manifold pressure** (proposed) | **GPIO1** | 0-5 bar 0.5-4.5 V transducer (same type as the boiler's) | Sensor-10k-GPIO1-20k-GND | 📐 Proposed |
| Board health, BLE scanner | - | - | - | ✅ |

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

