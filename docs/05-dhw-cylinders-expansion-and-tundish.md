# 05 · Hot-Water Cylinders: Outlet Temperatures, Inlet Pressures, Expansion and Tundishes

[← Back to README](../README.md)

Two 250 L unvented indirect cylinders, each heated by the boiler through a BDR91-switched zone valve (see the [Evohome repo](https://github.com/the-control-cabinet/evohome-heating-controls-ramses-integration)).

## Hot-outlet temperatures (left installed 4 Nov 2026; right wired, probe to fit)
- One 10k B3977 strap-on NTC on each cylinder's **hot outlet pipe**, near the cylinder, with paste, a strap and **lagging over the probe**; 3.3 kΩ dividers on GPIO8 (left) and GPIO9 (right).
- Uses: delivered hot-water temperature, reheat confirmation, a **Legionella check** (weekly peak ≥ 60 °C), and comparison with the Evohome cylinder probe.
- The same noise fixes and calibration as the boiler NTCs ([02](02-signal-conditioning-and-noise.md)).

### First reheat seen (left cylinder, 4 Nov 2026)

| Time | Lower part (Evohome CS92) | Top (outlet NTC) |
|---|---|---|
| 19:00 | **17 °C** (heavy use: stratified) | 51 °C |
| 19:29 | relay on | |
| 20:07 | 53 °C | 49 °C |
| 20:29 | **58 °C** (setpoint) | 51 °C |

About an hour from 17 to 58 °C: roughly **12 kWh into 250 L, so ~12 kW** through the coil while the boiler also heated the other cylinder, the UFH and radiators. That's the baseline for the planned lower flow temperature. The outlet reads a few degrees below the water (a pipe sensor), and its small regular bumps follow the **boiler's cycling** (heat picked up from nearby primary pipework), not hot-water draws.

![Left cylinder reheat: CS92, outlet NTC and boiler flow](images/left-cylinder-reheat-2026-11-04.png)

## Cold-inlet pressure (to install with the plumber)
- **Ausla 0-150 psi** stainless transducers (G1/4, 5 V supply, 0.5-4.5 V out), one on each cylinder's cold inlet **after the pressure-reducing valve**, fitted while the plumber is on site.
- **What they show:**
  - **Static pressure** = the pressure reducing valve set point (typically 3 bar).
  - **During reheat, the pressure rises** as the water expands. With a healthy expansion vessel the rise is small.
  - **A steep rise toward the expansion relief valve setting (6 bar here)** means a **failed or flat expansion vessel**, and the tundish will discharge.
  - **Alert thresholds:** warning at **5.0 bar**, critical at **5.5 bar**.
  - **A drop during draws** shows the supply and pressure reducing valve performance.

## Plumber work (planned, one visit)

| Item | Why |
|---|---|
| Replace both cylinders' **expansion vessels** | Ageing vessels; prevents expansion discharge |
| Replace the **expansion relief / pressure-reducing valves** as needed | Same visit; restores the safety set |
| Fit the two **inlet pressure gauge points** (transducer tees) | Instrumentation at the same time |
| Verify the **high-limit cut-out wiring** (in series with each zone valve) | ⚠️ Open safety check from the Evohome install |

## Tundish drip sensors (commissioned 5 Nov 2026)

**Design:**
- Gold-plated contact plates in each tundish's discharge path.
- **Plate power is pulsed:** GPIO21 switches 3V3 to both plates for **150 ms every 5 s**. Pulsing minimises electrolysis and plate corrosion.
- Water bridging a plate turns on its **2N7000 MOSFET**, which pulls the sense pin low (GPIO39, GPIO20; pull-up, inverted).
- **Debounce:** wet only after **2 consecutive** wet samples. Each dry → wet transition increments a **persistent event counter**.
- **In HA:** Tundish (Left/Right) Wet, Tundish Any Wet, the event counts, and a reset button; plus **Running** sensors (below).

**As built:** 2N7000 per plate; gate pull-down **2.2 MΩ** (red-red-black-yellow-brown, ~2.16 MΩ measured in place); the plate's B core lands on a **junction post** (an unconfigured GPIO terminal) with the gate link and pull-down; plate A cores share GPIO21 in a twin ferrule. 3-core screened cable: screen to GND at the ESP32 end only, spare core insulated. Plates must touch only through water, never metal.

| Tundish | Gate post | MOSFET | Sense |
|---|---|---|---|
| Left | IO47 | 2 (S → GND) | GPIO20 |
| Right | IO38 (linked to IO40) | 1 (S → IO41 → GND, G → IO40) | GPIO39 |

**Why 2.2 MΩ:** the water and the pull-down form a divider on the gate; the higher the pull-down, the less water it takes to lift the gate past the 2N7000's ~2-3 V threshold (a 200 kΩ film gives ~3.0 V with 2.2 MΩ, ~2.75 V with 1 MΩ). Much higher and condensation or leakage could trigger it.

![Tundish gate post and pull-down](images/tundish-gate-posts-and-pulldown.jpg)

**Commissioning faults found and fixed:**
1. **Both sensors flickered wet/dry while dry:** a missing GND connection left the circuit floating. Stable once connected.
2. **Left and right were swapped:** the cables had landed on the opposite circuits to the plan; the sense pins were swapped in YAML to match the as-built wiring.

**Droplets keep the plate "wet" for hours.** After a discharge, beads of water stay across the tracks, so Wet stays on until they dry, and a **second discharge in that time isn't counted** (no dry → wet change).

![Plate in the tundish's lower cup, with droplets after a discharge](images/tundish-plate-installed.jpg)

**Two-sensitivity sensing, no rewiring:** each 5 s sample now takes two readings in the same 150 ms pulse:
1. **Wet:** 2.2 MΩ only, any water.
2. **Running:** the firmware switches on the gate post's **internal pull-down** (~45 kΩ, in parallel) for 20 ms, so only well-conducting water lifts the gate. Then off again. The posts are only ever inputs.

Each has its own debounce and counter (Wet Events, **Discharge Events**). Test switches (Test Mode: plate power held on, sampling paused; Test Pull-down: on demand) allow the gate voltages to be measured in place with a meter.

**First result:** on the right plate, Running cleared ~4 min before Wet (17:25 vs 17:29), so the internal pull-down works; on the left both cleared together (17:08), to be checked with the voltage test. The droplets conduct nearly as well as running water for most of the drying time, so the main fix is **mechanical**: clean the plates (E-cloth, IPA), mount them as steeply as possible, and bring the cables in **from below** so nothing spans the air gap.

![Wet and Running clearing times](images/tundish-wet-running-clearing.png)

**In service:** the next morning, a plate dried overnight and went wet again when the hot water reheated: the known **weeping relief valve** (awaiting replacement), detected as intended.

**Why it matters:** a tundish discharge is the visible symptom of an unvented-cylinder safety device operating: a failed expansion vessel, an overpressure, or an overheat. It should never be ignored.

## Plumber visit and commissioning, 11 Nov 2026

**Work done:** both expansion vessels replaced (**Flomasta 24 L**, potable, pre-charged **3.5 bar**); the expansion relief valves kept (judged not worth replacing); both inlet gauges fitted **between the pressure reducing valve and the vessel**, so each reads its cylinder's pressure. Cylinders drained down, refilled and re-pressurised.

**Draining an unvented cylinder:** closing the cold inlet and opening hot taps only **de-pressurises** it; water stops once air can't get in. Draining needs the drain cock with a hose to a lower point and a hot tap open to admit air. For a vessel or valve swap, isolating and de-pressurising is usually enough.

**Readings and findings**

| Finding | Detail |
|---|---|
| Static pressure | Both cylinders ~2.85-2.9 bar after the refill, against the utility mains sensor's 2.98 bar (height and tolerance) |
| A false 5 bar | One gauge box's 20k leg had pulled out of its Wago: the pin read 1.52 V, exactly 1.5× the other side (the divider ratio), i.e. ~2.9 bar undivided. Re-seated: 1.0 V. Tug-test every ferrule after work near the boxes |
| Gauges and outlet NTCs swapped | Both pairs were left/right swapped on the ESP32; found by a kitchen (left) draw that dipped the left inlet and warmed the other NTC; corrected in the YAML (inlets IO1 L / IO2 R, outlets IO9 L / IO8 R) |
| pressure reducing valves settle at ~2.5 bar | After the first draw each cylinder settled at **~2.5 bar** and stayed (flow meter showed no flow), though the pressure reducing valves are marked **"pre-set 3.5 bar"** and the mains is ~2.9 bar. Both sides alike. Suspects: scaled strainers or worn cartridges (9 years old). A full-flow kitchen draw dropped the left to 2.1 bar. Plumber's next visit: clean the strainers or replace the cartridges |
| Vessel pre-charge vs working pressure | With the cylinders at ~2.5 bar and the vessels at 3.5 bar, a reheat first rises uncushioned to 3.5 bar; then the vessel takes over (a clear "knee" on both sides). Peak 3.8 bar after a from-cold reheat, well below the 4.5 bar alert and the 6 bar expansion relief valve. Pre-charge to be matched to the working pressure once the pressure reducing valves are sorted |
| Tundishes | **No wet events** during the first reheats with the new vessels |

**Vessel label (Flomasta 24 L potable, WRAS):** factory gas charge **2.7 bar**, **maximum gas charge 3.5 bar**, maximum working pressure 10 bar, working temperature −10 to +70 °C. So the 3.5 bar pre-charge set on fitting is at the vessel's **maximum**, and the factory 2.7 bar is closer to the cylinders' actual working pressure (~2.5-2.9 bar): a point for the pre-charge decision once the pressure reducing valves are sorted.

| | |
|---|---|
| ![Flomasta 24 L vessel](images/expansion-vessel-flomasta-24l-2026-11-11.jpg) | ![Vessel label: 2.7 bar factory, 3.5 bar maximum](images/expansion-vessel-flomasta-24l-label-2026-11-11.jpg) |
| ![Inlet gauge on its tee, with the gauge box (divider) below](images/cylinder-inlet-gauge-and-box-2026-11-11.jpg) | ![Inlet gauge tee beside the T&P relief valve](images/cylinder-inlet-gauge-tee-and-tp-valve-2026-11-11.jpg) |
| ![Tundish plate in the tundish's air gap](images/tundish-plate-in-tundish-2026-11-11.jpg) | ![Tundish plate, second cylinder](images/tundish-plate-in-tundish-2-2026-11-11.jpg) |

**Graphs from the evening of 11 Nov:**

| | |
|---|---|
| ![pressure reducing valve marked pre-set 3.5 bar](images/cylinder-prv-preset-3-5-bar-2026-11-11.jpg) | ![18:31: a 1-1.5 L draw on the mains flow meter, with the matching mains pressure dip; the cylinder then settled at ~2.5 bar](images/mains-flow-draw-and-pressure-1831-2026-11-11.png) |
| ![Left inlet during the reheat: a fast rise to ~3.4 bar, the vessel's knee, then dips during kitchen draws](images/left-inlet-reheat-knee-and-draws-2026-11-11.png) | ![22:17: the kitchen draw dips only the left inlet, settling the left/right question](images/inlet-dip-identifies-left-draw-2026-11-11.png) |

**Span check (pending):** above 3.5 bar the vessel's air pressure equals the water pressure, so a tyre gauge on the Schrader valve near a reheat's peak checks the inlet gauge at ~4 bar (below 3.5 bar the air stays at the pre-charge, whatever the water does). A digital inflator (AstroAI L7, 0.05 bar resolution) is on order, to be sanity-checked against another gauge first.

**Tundish water test (right):** wetting the right plate set *Right Wet* and *Right Running* (left stayed dry), confirming the naming. Water then lingered under the plate in the printed holder for over 30 minutes (gate post at 2.9 V of 3.27 V); lifting and drying it brought the post back to 0.30 V. Holder to be remounted steeper, cable from below, with a drain hole. With Test Mode on, sampling pauses and HA holds the last state.

## Alerts (superseded by the alerts package, [doc 15](15-alerts.md))
- Tundish wet → immediate phone alert.
- Cylinder inlet pressure above a threshold → expansion/relief check.
- Hot outlet never reaches 60 °C in 7 days → Legionella reminder.

## Addendum (12-16 Nov 2026)

- **Inlet span checks** with a digital tyre gauge (AstroAI L7, sanity-checked on car tyres) on each vessel's Schrader valve, with water above the pre-charge: right HA 4.06 vs 4.10 bar (gain 1.000); left six readings, mean ratio 1.028 → `inlet_left_span_gain: 1.028` (afterwards 3.82-3.84 vs 3.85). Lessons: test at least ~0.3 bar above the pre-charge (at 3.59 bar the vessel may not yet hold water), and keep checks few (each one bleeds a little vessel air). Both gauges now verified at zero, mid-range (~2.9 bar) and near the top.
- **Outlet NTC position:** the pipe rises out of the cylinder, so after a draw the at-rest reading tracks the top well (54 → 32 °C within ~2 min when the right cylinder emptied).
- **Mains under flow:** the mains sags ~3.0 → ~2.4 bar at 7-9 L/min; each inlet group loses a further ~0.55-1.0 bar under flow. The left "settling below mains" was a part-closed cold isolating valve, fixed. Hot-only tap tests and the strainers: [doc 17](17-cylinder-inlets-height-offset-tests-and-trend.md#5-inlet-group-losses-12-nov).
- **Right tundish counter (10):** real discharges on 10 Nov evening and 11 Nov morning (the old, failed vessels) plus the 11 Nov water test; none since the new vessels, including two reheats from empty peaking ~4.1 bar. Counter reset 12 Nov.
- **Vessel pre-charge** (3.5 bar on a ~2.5 bar supply) and the 3.7-3.8 bar post-reheat level: [doc 17](17-cylinder-inlets-height-offset-tests-and-trend.md#2-why-the-inlets-sit-at-37-38-bar-after-a-reheat).

## Addendum (22 Nov 2026): the right relief valve starts to weep

Two wet events on the right tundish, the first since the new vessels (11 Nov):

| | 08:45:23 | 16:11:57 |
|---|---|---|
| Right cylinder heating? | No: idle 17 min (reheat ended 08:28) | No: idle 6 h 11 min (reheat ended 10:00) |
| Draw on the right? | No | No (none since ~09:35) |
| Inlet pressure | 3.96-4.00 bar, steady | 3.68-3.72 bar, steady |
| Spike or transient (2 s data) | None | None |
| Held near that pressure first | ~14.5 h (after the 21 Nov 18:30 reheat from the coldest start yet, 11.7 °C) | ~6 h |

**History (12 Nov onwards):** the same cylinder held **4.09 bar** (12 Nov, 2.4 h at or above 4.0 bar) and **3.99 bar for 8.6 h** (21-22 Nov overnight) with no drip. So it isn't a new high in pressure: a relief valve seat no longer seals reliably at ~3.7-4.0 bar, and it got worse within the day. The expansion relief valve is the likeliest (it discharged on 10-11 Nov with the old vessels); the T&P relief valve can't be ruled out from here because the two discharge pipes join before the tundish. Unvented safety kit: a G3 plumber job.

**What sets the held pressure:** a full reheat from cold after a big draw (probe at the start 11.7-17.9 °C → 3.9-4.1 bar); top-ups from 35-55 °C settle at 3.6-3.86 bar. Frost only matters through a colder mains (~0.05-0.1 bar). The 3.5 bar vessel pre-charge on a ~2.5 bar supply is why the cylinder sits near 4 bar for hours after each full reheat.

**Interim:** a ~10 s hot draw from a right-cylinder tap after each reheat drops it to supply pressure (~2.5 bar) until the next one.

**Vessel watch:** if the vessel were losing its air charge, peaks after full reheats would rise. They haven't (4.09 on 12 Nov, 3.7-4.0 since); a daily check for peaks above ~4.1 bar is on the list.

**Sensor note:** a drop left sitting across the plates keeps "running" on until it dries (08:45-09:12, 16:12-16:37). Read the **start time** as the event and the duration as nothing more than how long the plate stayed wet.

## Addendum (23-26 Nov 2026): six right tundish events, water hammer tested and ruled out

**Events on the right cylinder's tundish** (the left has had none):

| # | When | What the cylinder was doing | Right inlet pressure |
|---|---|---|---|
| 1 | 22 Nov 08:45 | idle, reheat ended 08:28 | steady 3.96-4.00 bar |
| 2 | 22 Nov 16:11 | idle since 10:00 | steady 3.66-3.73 bar |
| 3 | 23 Nov 07:25 | during a long shower, reheat running | 0.7-1.5 bar (drawing) |
| 4 | 24 Nov 07:21 | 18 s after a long shower stopped | rising from 1.55 bar |
| 5 | 25 Nov 07:18 | during a long shower, reheat running | 0.75-0.8 bar (drawing) |
| 6 | 26 Nov 03:12 | idle overnight, no draw, no reheat since the previous morning | steady 3.45 bar |

**Water hammer (24-25 Nov): ruled out.** Event 4 came seconds after a shower closed, so the first theory was a pressure surge lifting a weak expansion relief valve. The normal inlet sensors can't see a surge: they sample once a second and then take a median of 7 and an average of 5. So two temporary diagnostic sensors were added to the control-room firmware ("Cylinder Left/Right Inlet Pressure Peak (diag)": a 20 ms ADC read, maximum over 2 s; flashed 24 Nov 22:08). At rest they read within 0.05 bar of the normal sensors. When the shower closed on 25 Nov (07:28:50), the right inlet rose from 1.5 to 2.96 bar and then climbed smoothly to 3.5 bar over the next few minutes: **no spike, no overshoot**. The same held on both cylinders all morning. The 24 Nov "jump" was a smoothed level change, not a surge.

**Condensation (25-26 Nov): ruled out.** Events 3-5 all came during or just after long morning showers, so cold mains running through the inlet group could have made the pipework sweat into the tundish. Event 6 came at 03:12 with no water flowing, and after the next morning's showers there were no water beads on the pipes above the tundish.

**Working theory: the right expansion relief valve's seat is passing.** A dirty or worn seat lets water through at any pressure, not only near its 6 bar setting. Drops collect in the discharge pipe and reach the tundish plates at irregular times, whatever the cylinder is doing. That fits all six events, including the idle ones at 3.45-4.0 bar, well below pressures this cylinder has held dry for days. The two discharge pipes (expansion relief and T&P) join before the tundish, so the tundish can't say which valve; the T&P discharge would be hot, and none of the events followed a temperature excursion. **This is a G3 job for the plumber.**

**Also for the plumber:** under a long draw the right inlet falls to **0.75 bar**, against 1.15 bar on the left. That points to a partly blocked inlet strainer or a weak pressure reducing valve on the right inlet group. The right inlet's highest reading after a full reheat was 3.96 bar (25 Nov), within the vessel watch limit (≤ ~4.1 bar).

**Why the left inlet reads ~2.4 bar overnight:** with no reheat and no draw for many hours, the trapped pressure above the pressure reducing valve relaxes back towards the mains supply level. The right held 3.45 bar on the same night.

The peak sensors stay in for now: they turned out to matter for something else (see [doc 19](19-control-room-esp-api-drops.md)).

## Addendum (26-27 Nov 2026): event 7, and the full map
- **Event 7: 26 Nov 18:12:30-18:39:40**, idle: no reheat, no hot draw, inlet only 2.44-2.54 bar, no pressure spike. The seat passes at low pressure too.
- **All seven events against the raw data** (21-26 Nov): three began at a quick pressure rise (a shower closing ×2, the pressure reducing valve topping up), one mid-shower, three at steady pressure with nothing happening (3.45-4.0 bar). The left tundish stayed dry throughout. No single trigger: a passing seat; disturbances may release a drop that has built up at the outlet.
- **Burner timing checked and ruled out:** 344 burner starts in the period; only event 7 began within a second of one. Backflow up the shared discharge was also ruled out (joins several metres away and lower, no smell, no condensate).
- **Kept separate from the heating leak:** the cylinders are mains-pressure water, topped up automatically through the pressure reducing valve, so a tundish drip never shows on the boiler gauge; a cylinder coil leak would *raise* the boiler pressure, not lower it.
- Plumber: replace the right expansion relief valve cartridge; check the right inlet strainer / pressure reducing valve.

## Addendum (29 Nov 2026): event 8
- **Event 8: 29 Nov 12:20:49-12:44:56 (24 min)**, the first since 26 Nov. It began **17 s after the right cylinder's valve drive (IN6) switched off** at the end of an 11:27-12:20 reheat (cylinder 61 °C). The inlet was steady at **3.56 bar** (day maximum 3.57 bar: no spike). Two long draws had run during the reheat (11:43, 11:49).
- Same signature as before: a passing seat whose drip is released by a disturbance (here the zone valve closing), at a pressure far below the valve's opening pressure. The map is now **8 events**, all on the right; the left tundish stays dry.
- Plumber item unchanged: replace the right expansion relief valve cartridge; check the right inlet strainer / pressure reducing valve.

## Addendum (1 Dec 2026): what the inlet pressures show, and why the vessels sit idle

**Two days of both inlets** (30 Nov-1 Dec):
- after a reheat they rise to 3.5-3.8 bar, held in by the pressure reducing valve and its check valve;
- they dip to 0.75-1.4 bar during the morning showers;
- they settle at a ~2.3-2.6 bar floor after draws.

**The left inlet's fall on 1 Dec** (3.78 → 2.5 bar, 11:30-15:00). There were no tap dips and nothing at the tundish. It looked like an outflow, but it isn't one:
- The Centerstore manual specifies a **3.5 bar operating pressure with the 24 L vessel pre-charged to 3.5 bar** ([installation manual](https://mytub.co.uk/product_images/Center_Centerstore_Installation.pdf)). Both pressure reducing valves settle at ~2.5 bar, with the mains at ~2.9 bar.
- **Below 3.5 bar the vessel is empty.** The circuit is then stiff, and a few millilitres move the pressure a long way.
- The left cylinder cooling (442 → 423 L of hot water available) explains the fall. Nothing passed. The right inlet sat at 3.71 bar, just above the pre-charge, so its vessel cushioned it and it held.
- **The water meter can't see these draws.** While a cylinder is above its pressure reducing valve's lock-up, any draw comes out of the expansion vessel, and the meter only registers once the valve reopens (15:02: ~2 L, inlet back up 2.43 → 2.64 bar).

**For the plumber:** the vessels are set to the manufacturer's figure, but the supply can't reach it. Set the pre-charge to the real reducing valve set point, or confirm that set point.

**Hardware, 1 Dec:**
- Both hot water sensor transmitters are now on pattress boxes with trunking, probe leads extended (thermistor, so polarity doesn't matter) ([photo](images/hot-water-sensor-transmitters-mounted-2026-12-01.jpg), [inside](images/cs92-transmitter-opened-2026-12-01.jpg)).

![Control room, 14 Dec: both hot water sensor transmitters and both hot water relays on pattress boxes, joined by trunking to the heating demand monitor (opto isolator); every device labelled](images/control-room-hw-transmitters-relays-trunking-2026-12-14.jpg)
*Control room after the trunking (14 Dec): hot water transmitters (top), hot water relays and the opto board (below), flow pipes labelled.*

- The three pressure-sensor junction boxes are closed, wall-mounted and labelled ([boiler](images/gauge-box-boiler-2026-12-01.jpg), [left](images/gauge-box-inlet-left-2026-12-01.jpg), [right](images/gauge-box-inlet-right-2026-12-01.jpg)).

**Contact check after reseating the boxes.** This method is now the standard check after any maintenance ([fleet standards](https://github.com/the-control-cabinet/esphome-fleet-standards)). It measures the variance between successive pin-voltage readings:

| Sensor | Before (mV²) | After (mV²) | Note |
|---|---|---|---|
| Boiler | 0.85 | 0.72 | |
| Right inlet | 0.52 | 0.33 | |
| Left inlet | 10.4 | 17.4 | its normal jumpier character (water-draw transients) |

No contact faults.

## Addendum (4 Dec 2026): the vessels are fine; the right tundish isn't over-pressure

**Expansion vessels (every reheat 24 Nov-4 Dec, inlet pressure from 30 min before to 30 min after):**
- Most reheats overlap the morning draws (20 L/min, inlet pulled to 0.75-1.5 bar), so a per-kelvin figure is confounded; clean ones: left +0.06 to +0.22 bar for +2-4 K, right +0.16/+0.17 bar for +10 K.
- **Peaks after reheats: left 3.5-3.9 bar, right 3.4-3.9 bar**, all below the 4.1 bar watch level and far from the expansion relief valve's 6 bar. No sign of a flat vessel on either side.

**Right tundish: 7 events in 10 days** (24 Nov 07:21, 25 Nov 07:18, 26 Nov 03:12, 26 Nov 18:13, 29 Nov 12:21, 2 Dec 17:28, 3 Dec 05:58) with the inlet at **0.78-3.67 bar**. Several fall during or at the end of right reheats or morning draws, at pressures the valve should hold easily. So it's **not over-pressure**: the right expansion relief valve's seat (or the T&P relief valve's) is passing. Left: none. Plumber: inspect and twist-test the right expansion relief valve, and the T&P relief valve if that doesn't stop it.

## Addendum (5-6 Dec 2026): weekend windows, a 32-minute right discharge

- **Weekend morning windows extended to 11:30** (5 Dec) because showers run later at weekends: the 10:30 cut left a cylinder at ~40 °C until the evening. The right cylinder (downstairs hub) took it on 5 Dec (valve 11:28-11:35); the left (upstairs hub) only from 6 Dec (it sat at 45-47.5 °C all Saturday afternoon). Both reached 60-61 °C after the evening reheats.
- **Right tundish: a 32-minute discharge ending ~13:40 on 5 Dec**; running total 11 events. Inlet 3.48 bar against ~2.45 expected at the cylinders. Still the right expansion relief valve passing; moved up the plumber brief.

## Addendum (6 Dec 2026): standing loss, reheat pressures, and what the right side really needs

**Standing loss (bottom probe, 23:00-05:00, [`tools/sun6late.py`](../tools/sun6late.py)).** Left **0.15-0.17 K/h**, right **0.43-0.51 K/h**: the right loses about 3× faster. This is the before-figure for the lagging below. **Corrected 9 Dec:** those left nights included overnight probe rises; on clean nights both lose ~0.4-0.5 K/h ([9 Dec addendum](#addendum-9-dec-2026-correction-to-the-standing-loss-and-the-left-zone-valve-letting-by)).

**Is the right relief valve passing overnight? ([`tools/rightcyl.py`](../tools/rightcyl.py)).** No: the right inlet pressure is flat overnight (3.52-3.72 bar; two dips to ~2.25 bar match the left, so they're draws), the bottom-probe drops are regular reporting steps, and there was only one right discharge in four nights (Wed 05:58-06:19, at the 06:00 reheat).

**Reheat pressures, left vs right (26 Nov-6 Dec, [`tools/reheatp.py`](../tools/reheatp.py)).** Both cylinders behave the same: during a reheat the inlet pressure climbs to **~3.5-3.8 bar** and then **holds** (flat for hours, often overnight) until a draw resets it. The right's smaller median rise (+0.22 vs +1.12 bar) is only because it often starts a reheat already at ~3.5 bar, trapped from the last one with fewer draws between.

What that shows:
- **The right pressure reducing valve's check valve holds**: trapped pressure would otherwise bleed back towards the mains. The right's "~1 bar high" is trapped expansion, not valve creep (correcting a same-evening note).
- **The vessels only start taking water at 3.5 bar** (their pre-charge, the manufacturer's figure). The pressure reducing valves are marked 3.5 bar, but the incoming mains is only ~2.9 bar, so the cylinders settle at ~2.5 bar ([1 Dec addendum](#addendum-1-dec-2026-what-the-inlet-pressures-show-and-why-the-vessels-sit-idle)). Every reheat therefore pushes ~+1 bar before a vessel acts.
- **The right expansion relief valve is faulty**: the right tundish ran at ~3.57 bar (29 Nov 12:20) and at the 05:58 reheat, far below its 6 bar rating.

**Heat creeping up the right cold inlet** (long noticed by hand, more than on the left). The cold inlet joins near the bottom of the cylinder, which is at ~55-60 °C after a full reheat. At rest, hot water rises up the inlet pipe and cooler water sinks back (convection inside the pipe), and each reheat pushes warm water up the inlet towards the vessel tee. It explains part of the right's faster standing loss; probe seating is the other suspect.

**Plumber brief (revised):**
1. Right: **replace the expansion relief valve**; check the pressure reducing valve's setting only.
2. **Lagging on both cylinders** (no pipework re-routing): the first ~1 m of every connection (cold inlet back through the vessel tee to the inlet group, the leg to the vessel, hot outlet), 19-25 mm wall, ending ~0.5 m past where the pipe turns cold. A heat-trap fitting only if the plumber judges it suitable with the vessel on the same leg.
3. **Vessel pre-charge:** either set to the real working pressure (~2.5 bar) so the vessels act from cold, or leave at the manufacturer's 3.5 bar and accept the +1 bar rise; plumber and manufacturer to confirm.

**Check after lagging:** the right's overnight loss should fall towards the left's; if it barely moves, look at the right probe's seating.

**Lessons.**
- Pressure that holds flat after a reheat proves the check valve; a falling one would have indicted it.
- A vessel pre-charged above the working pressure does nothing until the water reaches it.

## Addendum (9 Dec 2026): correction to the standing loss, and the left zone valve letting by

**Correction.** The 6 Dec addendum said the right cylinder loses heat about 3× faster (left 0.15-0.17, right 0.43-0.51 K/h). That came from nights where the **left probe rose overnight**, which the script didn't exclude. On clean nights (no reheat, no draw; [`tools/cylloss.py`](../tools/cylloss.py)) **both lose about 0.4-0.5 K/h** (left 0.31-0.58, right 0.41-0.55). The right inlet's heat creep is real (and both cold inlets were lagged on 8 Dec), but the right isn't an outlier. First night after the lagging: left 0.51, right 0.41, no visible change yet.

**Why the left probe rises: its zone valve is letting by.** On 9 of 12 nights the left probe rose 0.4-1.8 K between 04:34 and 05:57, **every time while the boiler fired for heating** (boiler call + radiator/UFH relays) with the left hot-water relay (IN3) and the left valve drive (IN5) **off**; no night-time valve drive on either cylinder in 12 nights ([`tools/leftnight.py`](../tools/leftnight.py), [`tools/wed9.py`](../tools/wed9.py)). Heated water reaches the left coil through an unpowered valve. The right shows none of this. Next: check the head's manual lever, then a head-off test overnight (stops → actuator head, a cheap DIY swap; continues → valve body, plumber).

**Tundish (12 days):** right 4 discharges (29 Nov, 2, 3, 5 Dec), none since 5 Dec; left none.

**Lessons.**
- Exclude nights where a probe *rises* before computing a loss rate; a rise with no call for heat is itself a finding.
- Cross-checking a temperature against the relay and valve inputs turns an odd curve into a fault (a valve letting by).

## Addendum (10 Dec 2026): the left zone valve body passes

**F21 live.** The let-by rule ([FDD F21](https://github.com/the-control-cabinet/fdd-rules-heating-plant)) fired for real on 9 Dec (left +1.0 K in an hour, valve unpowered, during *radiator* heating) and on 10 Dec at 06:48 (+1.8 K while the right cylinder reheated). So the left cylinder picks up heat whenever the boiler fires, not only in the early hours.

**The test (10 Dec, head off).** The actuator label read "HW right side house" but this is the **left** cylinder's valve (relabel). The manual lever was in AUTO. With the whole heating circuit isolated, the head came off (no draining needed on this body). Spindle travel by hand ~45°, firm stops; MAN. OPEN = spring tensioned = spindle anticlockwise (open); released to AUTO = clockwise (closed). The head's rest position lies slightly **beyond** the spindle's closed stop, so the spring still pushes when the valve is shut (seating force; it's also why the lever has to be eased towards open to refit the head).

Spindle set by hand to its closed stop, head off, three radiator rooms overridden to 25 °C for ~2 h (burner and radiator relay on throughout, left hot-water relay and valve drive off):

| Time | Left | Right |
|---|---|---|
| 14:30 | 62.1 | 58.9 |
| 15:00 | 64.3 | 58.7 |
| 16:00 | 65.8 | 58.3 |

**+3.7 K in ~1.5 h with the valve as closed as it goes → the valve body passes** (paddle or seat worn or scaled). It's faster than with the head on (~1 K/h) because the head's spring adds seating force. The head already drives the valve to its stop, so a new head wouldn't cure it: **plumber replaces the valve** (with isolating valves either side and the magnetite dealt with first). A small hot-water draw during the test pushed the probe down, so the rate is if anything understated.

**How much.** Clean left reheats run ~15 K/h (10-20); the let-by gave 2.5 K/h at 62 °C, about a sixth. Coil heat transfer isn't linear in flow, so the gap is probably 5-10 % of full flow.

**Safety.** Neither the 60 °C control nor the overheat cut-out can stop a let-by (both act by de-powering the valve), but the cylinder can't get hotter than the primary water feeding it: heating flow 65 °C (peaks ~68-70), far below the overheat cut-out (~80-85 °C) and the T&P relief valve (90-95 °C). Until it's replaced: keep the heating flow at or below 65 °C, and mind scald risk at outlets without mixing valves. The heat is mostly used (hot water every day), so the cost is standing loss above 60 °C and heat at times it isn't needed: next plumber visit, not an emergency.

**Inlet lagging (8 Dec):** no visible change in overnight loss yet (left 0.49, right 0.58 K/h Wed→Thu; baseline 0.4-0.6). The expected effect is small; judged in the 13 Dec review.

**Lessons.**
- A head-off test only works if you set the valve yourself: without the head the spring is gone and the paddle sits wherever it was.
- Labels can be wrong; trace the valve from the data (which probe rises), not from the sticker.

![Left cylinder zone valve actuator labelled HW right side house](images/left-zone-valve-actuator-mislabelled-2026-12-10.jpg)
*The left cylinder's zone valve actuator, labelled "HW right side house". The label is wrong.*

![Left zone valve body with the head off, spindle exposed](images/left-zone-valve-head-off-2026-12-10.jpg)
*Head off: square brass body, spindle (~45° travel) and the synchronous motor on its bracket. With the spindle set to its closed stop by hand, the left cylinder still gained 3.7 K in 1.5 h.*

## Addendum 12-13 Dec 2026: the left zone valve has passed all along

Every radiator call of 45 min or more with no left hot-water call, 2-12 Dec (net of the cylinder's ~0.4-0.5 K/h standing loss, so let-by is slightly understated):

| Period | Left cylinder during the call |
|---|---|
| Morning warm-ups 3-8 Dec | **+0.7 to +2.7 K/h** |
| Afternoons | +0.2 to +0.6 K/h |
| After the head refit (10 Dec) | mixed: −0.9 to +1.0 K/h; **+1.0 K/h on 12 Dec 04:03-06:37** (F21 fired again 13 Dec 04:26) |

Worst in morning warm-ups (every radiator open, full flow, cylinder cooled overnight); present from the first day of data, and not cured by the refit. When passing, the cylinder can go above its 60 °C setpoint (61.3 °C on 4 Dec). Safety unaffected (it can't exceed the primary flow temperature). Firm plumber item: replace the left zone valve. The right tundish has been dry since 5 Dec; the left never wet.

## Addendum 14-15 Dec 2026: standing loss by a quiet window, and the hot water relays' radio

**Standing loss (23:00-03:30, no reheats, no draws):** left cooled 0.52 K/h (5 nights), right 0.45 K/h (9 nights), about 3.6 and 3.1 kWh/day. The label gives 2.12 kWh/day at 65 °C, ~1.7 at the ~56 °C these run at; the lower-pocket probe likely overstates. The left may be higher because its passing zone valve lets primary heat move both ways; re-run after the valve is replaced. Script: [`tools/cylloss2.py`](../tools/cylloss2.py).

**Hot water relay radio after a remount (14-15 Dec).** Both hot water BDR91s were remounted on a pattress near a cylinder. Against the wired valve-drive inputs (IN5/IN6), Home Assistant had seen every switch before (48 right, 28 left); afterwards it missed or delayed 2 of 6 on each (one off seen 7 h late, one 06:00 call missed). A 45-minute packet log against 6 days of older logs agreed (replies heard 89-92 % → 61-70 %; left signal ~11 dB weaker), but the unmoved underfloor relay was also weaker, so the sample is indicative only. Honeywell asks for 30 cm from metal including boiler housings and wall boxes. Control is unaffected (the hub drives the relays; the valves opened on time), so it was accepted and no alert now depends on HA hearing these relays ([`tools/relaylag.py`](../tools/relaylag.py), [`tools/relayrf2.py`](../tools/relayrf2.py)). Reopen only if the hub reports DhwActuatorCommunicationLost.

## Addendum 16-18 Dec 2026: the right relief valve's timeline, the plumber's view, and two false alerts fixed

**Thirteen right-side events, none on the left.** Daily or twice daily 22-26 Nov, then easing: the longest dry spell since it started was about 7 days 10 h (6-13 Dec); events 12 and 13 came on 13 Dec 23:13 and 16 Dec 14:38 (the second during the boiler service, but the plumber had not touched the valves). Every event leaves the plates wet for 20-32 min, which is how long one drop takes to drain or dry: the valve lets a drop or a few past and reseats. It is not a continuous leak (the right inlet held flat overnight at 3.52-3.72 bar on 6 Dec). Pressures at the events run 0.75-4.0 bar, against a 6 bar setting.

**Not yet proven which valve.** The right cylinder has an expansion relief valve and a T&P relief valve whose discharges join before the tundish. The expansion relief valve is the likelier (it weeps more often), and the plumber will replace it on his return visit. He noted that a weeping relief valve is usually a steady drip, and that this one has eased; he is still happy to replace it. If the drips continue afterwards, the T&P relief valve is next.

**Two inlet false alerts fixed (17 Dec).**
- *Inlet floor drift.* After a late reheat with no draw, the inlet stays held up by expansion all night (3.4-3.8 bar, +1.0 to +1.5 over expected); the rule skips those nights. On 17 Dec the right side was held up at 3.37 bar but one dip took the 3-hour minimum to +0.45, inside the 0.5 skip limit, so the night counted and the alert fired. Now a night also needs the inlet itself back within 0.5 bar of expected at 05:00. No alert on 18 Dec: fixed.
- *Boiler pressure falling.* The service drained the boiler, and its empty reading (0.03 bar) became the day's cold minimum. The cold point now ignores readings below 0.3 bar.

**Mains sensor checked, not creeping.** Its night median sat at 2.85-2.91 bar over 11 nights with no trend; the left inlet sits within about 0.1 bar of expected at 05:00 on every settled night.
