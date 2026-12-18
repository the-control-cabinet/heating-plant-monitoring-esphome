# 15 · Alerts: the Heating Plant Package

[← Back to README](../README.md)

Phone notifications for the plant, as one Home Assistant package: [config/homeassistant/packages/heating_plant_alerts.yaml](../config/homeassistant/packages/heating_plant_alerts.yaml). It holds the helpers, the derived sensors and **23 automations** in one file, so it can be versioned and published as a unit (automations in a package are listed in the UI but edited in the file). Several are the [FDD rules](https://github.com/the-control-cabinet/fdd-rules-heating-plant) running live.

## Switches (commissioning gates)

| Switch | Turn on when | Gates |
|---|---|---|
| Alerts: boiler pressure | The boiler gauge box is built and the sensor re-checked on GPIO6 | Low/high pressure, 24 h decay, pin fault |
| Alerts: cylinder inlet pressures | Both gauges live (on, 11 Nov) | Inlet high/low, pin fault |
| Alerts: opto demand inputs | The opto board's mains side is wired | Firing without call, lockout, timer, relay, stat and end-switch checks |

Gates keep an unconnected or floating sensor from raising false alarms (the boiler pressure pin read a meaningless 0.75 bar while disconnected), and silence the pressure alerts during plumbing work.

## The alerts

| Area | Alert | Logic (persistence) | FDD |
|---|---|---|---|
| Boiler | Short cycling | > 6 starts (Burner On) in the last hour, repeat after 1 h; message gives flow − return at the start, what's calling and a verdict | F1/F17 |
| Boiler | Flow above 80 °C | 2 min | - |
| Boiler | Pressure low / high / sensor | < 0.8 bar 10 min; > 2.5 bar 5 min; pin < 0.2 V | F20 |
| Boiler | Pressure falling | 24 h change < −0.1 bar, checked cold at 05:00 (statistics `change`) | F5 |
| Boiler | Firing without a call | 2 min (opto) | F2 |
| Boiler | Called but not firing (lockout?) | IN1 on, boiler off/idle 15 min (opto) | - |
| Hot water | Called but boiler not firing | Heat demand > 0 and boiler off/idle 15 min | F18 |
| Hot water | Reheat over 90 minutes | Heat demand 90 min | F9 |
| Hot water | Reheat cut short (window closed) | Bottom probe > 4 K below the hub's setpoint, 30 min after heat demand drops | - |
| Hot water | Cylinder outlet above 70 °C | 5 min | - |
| Hot water | Weekly temperature not reached | Sunday 21:45: weekly max of each top below the target helper (60 °C) | - |
| Hot water | Inlet pressure high / low / sensor | > 4.5 bar 2 min; < 2 bar 10 min; pin < 0.2 V | F19, F20 |
| Opto | Timer blocking hot water | Heat demand and IN2 off 5 min | F16 |
| Opto | Relay commanded but output off | Heat demand, IN2 on, IN3/IN4 off 5 min | - |
| Opto | Cylinder stat not passing | IN3/IN4 on, IN5/IN6 off 10 min | F15 |
| Opto | Valve open but no boiler call | IN5/IN6/IN7 on, IN1 off 5 min | - |
| Sensors | Temperature probe fault | Any NTC < −10 or > 110 °C, 5 min | F20 |
| Boards | Control-room ESP32 offline | 5 min | F10 |
| Boards | ESP32 too warm | Chip > 75 °C, 10 min (found by name pattern) | - |
| Zones | Zone below 5.5 °C | Any climate entity, 10 min | - |
| Zones | Calling but not warming | Heat demand ≥ 95% and > 1 °C below setpoint, 2 h | F7 |
| Zones | Evohome battery low | Any thm/trv/dhw battery sensor on, 1 h | - |
| Zones | Evohome hub fault | Any fault a hub reports through the cloud integration (relay lost, battery, sensor); one message when the list changes, one when it clears | F10 |
| Digest | Daily heating digest | 21:30: starts, firing hours, cylinder tops, tundish events, pressures when enabled | - |

Existing automations kept separate: the RAMSES gateway down/restart/reconnect alerts and the tundish drip/discharge alerts.

## Lessons from commissioning

- **Use `heat_demand`, not `relay_demand`, for the hot water zones.** Mid-reheat, both cylinders showed heat demand 100% and relay demand 0%; relay demand wandered (58, 42, 29 … %) with no reheat at all. Two false "reheat finished short" alerts came from the wrong sensor.
- **Check the notify action name:** the phone's action is `notify.mobile_app_<device>`; a guessed name made every alert fail until corrected (HA raises a repair per automation).
- **Check against the right sensor:** the first "reheat finished short" version used the outlet NTC, which lags at rest (51-52 °C with the cylinder at 57-60 °C), so it fired after every reheat. It now uses the bottom probe (the hub's own reading) against the hub's setpoint, which only trips when a window closes first.
- **A time trigger fires only if HA is running at that minute:** the first digest was missed because HA was restarting at 21:30. *Run actions* confirmed the notification path.
- **RAMSES values can lag:** a hub showed hot water off in its app ~8 min before HA saw it (gateway position), so short-persistence alerts on RAMSES values can be late or spurious until the gateway moves. The opto inputs, once live, give wired signals for the hot water alerts.
- **Several restarts in a day** can lock the Evohome cloud integration out (login limits); prefer reloads where they suffice.


## Changes 12-16 Nov 2026
- **Reheat cut short (window closed):** bottom probe vs setpoint, 30 min after the reheat ends (the outlet-based version was false after every reheat).
- **Hot water alerts on the relays:** not-firing, reheat > 1:30, reheat cut short and timer-blocking now use each hot water BDR91's own state (`binary_sensor.bdr_13_036609_active` right, `binary_sensor.bdr_13_073145_active` left), because the RAMSES heat demand for one cylinder stuck at 100 % for 11 h. They move to the opto inputs at the junction-box rewire, with RAMSES as a cross-check.
- **Failed ignitions:** counted only when no burn follows within 3 minutes; the alert was then disabled (15 Nov) because the clamp can't separate low-fire burning from the pump ([doc 16](16-boiler-states-short-cycling-and-v3.md)); replaced by v3's lockout check.
- **Weekly 60 °C:** now on the CS92 probes (the hubs' own control sensors), 0.5 °C allowance; both hubs set to 60 °C on 16 Nov.
- **New: cylinder inlet overnight floor drift** ([doc 17](17-cylinder-inlets-height-offset-tests-and-trend.md)).

## Changes 16-18 Nov 2026

- **Boiler states v3** ([doc 16](16-boiler-states-short-cycling-and-v3.md)): starts today, firing time and starts in the last hour now count **Boiler Burner On** ([`boiler_kpis.yaml`](../config/homeassistant/packages/boiler_kpis.yaml)); the lockout and hot-water-not-firing checks use "burner off"; the failed-ignition counters copy the ESP32's own count (lit by the fan jump, no flow rise within 2 minutes). v2 figures before 17 Nov are not meaningful.
- **Opto alerts switched on** (17 Nov) after commissioning.
- **"Boiler called, flow cold (lockout?)":** IN1 on for 15 minutes with the boiler flow below 35 °C throughout; the four relays are the fallback if IN1 is unavailable. Logbook line + phone + a daily counter in the digest. Its first event (17 Nov 16:50-21:11) was the junction box being isolated with the UFH relay still commanded on: correct, and the reason the check needs a wired call signal.
- **Pressure peak** (new package `boiler_pressure_peak.yaml`) and the **robust cold minimum** ([doc 04](04-pressure-and-leak-diagnosis.md)).
- **Digest additions:** morning UFH shortfall per zone (Family, Dining, Hall: temperature minus setpoint when the morning period ends) and calls without heat today. The shortfall sensors stay empty (not "unknown") outside their window, so reloads no longer log invalid-state errors.
- **RAMSES device health** (not-heard alert) lives in the Evohome repo ([B11](https://github.com/the-control-cabinet/evohome-heating-controls-ramses-integration/blob/main/docs/B11-rf-health-and-hub-checks.md)).

## Changes 19 Nov 2026

- **Short-cycling wording from the data.** The message used to end "Likely low flow: only the UFH zone open, no bypass" every time; at 15:49 on 19 Nov that was wrong (return 35 °C: the floor was taking plenty of heat). It now gives the flow, return and their difference at the start that triggered it, **what's calling** (opto IN5-IN8, looked up by search so no entity ID is hard-coded), and a verdict: under 5 °C little heat taken (low flow); 5-15 °C load near the boiler's minimum; 15 °C or more not low flow. Example, 19:35: *"difference 0.3 °C. Calling: UFH. Little heat being taken…"* ([doc 18](18-bypass-trials-open-loads.md)).
- **New: Evohome hub faults.** A binary sensor collects every `activeFaults` entry the hubs report through the cloud integration, across all water heater and climate entities, and a phone alert fires whenever that list changes. **Why:** on 19 Nov the left hot water BDR91 was left off its backplate after mounting work (~15:40). The upstairs hub logged *dhw actuator communication lost* at 18:40 when the evening reheat started, but nothing reached the phone; the RAMSES not-heard check only messages at 08:05, and the 21:30 digest showed the left cylinder at 39 %. With this alert the fault arrives within one cloud update (~5 min). First live test: the "all cleared" message arrived after the relay was refitted at 22:13.
- **Lesson:** a device that disappears is best caught by the controller that depends on it. The hub knew within 10 minutes of needing the relay; the radio-silence check needed 3 hours.

## Changes 20-22 Nov 2026

- **Short cycling, "Calling:" from named signals.** Radiators now come from the RAMSES state of the upstairs heat-demand relay; UFH from IN7; cylinders from IN5/IN6. IN8 is not used: until Stage 2 it is the boiler switched live from any circuit ([doc 16 §11](16-boiler-states-short-cycling-and-v3.md#11-fix-and-findings-20-22-nov)). The boiler-and-demand card marks IN8 with the same footnote.
- **Cold point with water temperature** ([doc 04](04-pressure-and-leak-diagnosis.md#addendum-19-22-nov-2026-cold-point-the-real-leak-rate-top-up-fault-codes)); the digest's pressure line now reads "cold minimum X bar at Y °C water (previous Z at W °C)". A first version used `this` inside action variables, which isn't defined there; the previous value is now worked out inside the state and attribute templates.
- **Evohome hub faults: real changes only.** A reload or restart briefly made the entities unavailable, which sent a spurious "all cleared" (21 Nov 11:43: nothing in either hub's fault log). The alert now fires only when both the old and new states are on/off and the sorted fault lists differ, and it also writes the message to the logbook.
- **Low boiler pressure in practice (22 Nov 14:54):** a long pump run holds the reading ~0.1 bar low, so the 0.8 bar alert arrives on a long burn before the cold minimum gets there. Treated as the top-up signal.
- **Tundish (22 Nov):** two right-side drips; the "running" flag stays on while a drop sits on the plates, so the alert's start time is the event ([doc 05](05-dhw-cylinders-expansion-and-tundish.md#addendum-22-nov-2026-the-right-relief-valve-starts-to-weep)).

## Changes 27 Nov 2026
- **Short cycling:** flow and return show "n/a" (and no heat verdict) when a sensor is unavailable, not 0.0 °C. The upstairs radiator relay is the hub's boiler relay and also switches for left cylinder reheats, so while the left valve is on it reads "upstairs boiler relay (radiators and/or the left cylinder)". A UFH-only alert adds that the UFH relay's 1-3 min pulses near setpoint are known behaviour until HA/OpenTherm control.
- **21:30 digest:** every figure shows "n/a" when its sensor is unavailable.

## Changes 22-26 Nov 2026

- **"Hot water relay commanded but output off" retired (22 Nov 20:57).** Its "commanded" half could only come from RAMSES, which missed a relay's "off" message and reported it on for 35 minutes after it had switched off. Cover is kept by the hub-fault alert, the reheat-over-90-minutes alert and the stat-not-passing check.
- **Reheat cut short (23 Nov).** It now uses the best cylinder probe reading from just before the relay went off, and only fires while the relay is still off. A shower that drops the probe straight after a completed reheat no longer looks like a cut-short reheat.
- **"Boiler failed ignitions" re-enabled (22 Nov ~19:03).** It had been off since 15 Nov while the boiler-state logic was rebuilt; with the v3 states and the false-burn fix it no longer counts relights inside a call as failures.
- **Daily cold minimum (23 Nov).** Now taken from the cold point sensor, with the 24 h minimum as fallback. It had been reporting a held value from before the top-up.

**Queued for the next revision:**
1. The short-cycling message shows **n/a** for flow and return when they're unavailable. Twice it fired during a control-room connection drop and printed 0.0 °C ([doc 19](19-control-room-esp-api-drops.md)).
2. "Zone calling but not warming" gets a **longer allowance for underfloor zones**, sized from their optimum start lead times. A UFH zone pre-heating for an evening period looks like a failure at first.
3. "Calling: radiators" becomes **"radiators or left cylinder"** whenever IN5 (left valve) is on, because the radiator relay is the upstairs boiler relay ([doc 16 §12](16-boiler-states-short-cycling-and-v3.md#12-short-cycling-23-26-nov-where-the-short-burns-come-from)).

## Changes 29 Nov 2026
- **21:30 digest:** new lines for the outside temperature (Netatmo now and 24 h mean), the latest Octopus gas day, the nightly leak tracker and gas per degree-day ([doc 20](20-gas-use-vs-weather-and-condensing.md)).
- **New package [`plant_trends.yaml`](../config/homeassistant/packages/plant_trends.yaml):** nightly leak tracker (pressure the first time the return falls below 26 °C), outside temperature 24 h mean and daily mean history, gas per degree-day.
- **Removed:** the `boiler_pressure_peak` package (its relief-valve question is answered: [doc 04](04-pressure-and-leak-diagnosis.md#addendum-28-29-nov-2026-the-relief-valve-ruled-out-two-nights-at-12-bar-what-the-data-rules-out)).
- **Recorder:** four alert-only sensors excluded from history (15-min pressure median, 24 h pressure change, 15-min flow maximum, uncorrected water flow).

## Changes 3-4 Dec 2026
- **UFH manifold alerts (5, own package [`ufh_manifold.yaml`](../config/homeassistant/packages/ufh_manifold.yaml), switch `input_boolean.alerts_ufh_manifold`):**

| Alert | Rule | Why |
|---|---|---|
| Manifold flow too hot | Flow > 60 °C for 2 min, pump running | Screed protection: mixing valve or HCC80R high limit not holding |
| Pump not running on a call | UFH relay (IN7) on, a zone demanding, HCC80R current below the pump threshold, 10 min | Pump, its fuse or the HCC80R pump relay |
| Pump running, manifold cold | Pump on and IN7 on for 20 min with the manifold flow below 30 °C | Boiler not firing or locked out, or the mixing valve stuck |
| Manifold probe fault | Board online, a manifold probe with no reading for 10 min | Open or shorted probe, loose terminal (the firmware turns > 200 kΩ / < 100 Ω into "unknown", so the −10/110 °C rule elsewhere can't see it) |
| Understairs board offline | Offline or unavailable 15 min | Monitoring and the BLE proxy down |

- **Existing messages gain the manifold:** the short-cycling alert shows manifold flow, return and the HCC80R state when the UFH relay is calling; "zone calling but not warming" gives the manifold readings (a hot manifold points at that zone's actuator or loop, a cold one at the boiler or the mixing valve).
- **21:30 digest, two new lines:** *Hot water* (measured mains temperature, energy stored above the cold feed, used and reheated today, from `cold_mains.yaml` in [mains-water-metering-modbus-rtu](https://github.com/the-control-cabinet/mains-water-metering-modbus-rtu)) and *UFH* (pump hours today and duty over 24 h, manifold flow maximum, last flow-return difference while pumping, too-hot count).
- **Gas vs expected corrected (3 Dec 21:57):** the 24 h outside mean was change-weighted (`mean`) and was off by up to ~2 K high or 4.5 K low; now `average_step` (time-weighted). Past statistics were recomputed ([doc 20](20-gas-use-vs-weather-and-condensing.md)). `plant_trends.yaml` v7 also returns no value instead of the text "none".
- Total: **30 alerts** (24 in the alerts package, the inlet floor drift alert, 5 UFH manifold alerts).

## Addendum (4-5 Dec 2026): digest split, leak report

- **The 21:30 digest stopped arriving** once the Hot water and UFH lines were added: the iOS push payload limit. Split into two notifications, "Heating today" and **"Water and UFH today"** ([`tools/digest_split.py`](../tools/digest_split.py)); both verified on the phone.
- **Daily leak report** (not an alert): from [`leak_tracking.yaml`](../config/homeassistant/packages/leak_tracking.yaml) after each nightly reading (doc 04). Guarded so a reload or restart can't send it.
- Still **30 alerts**. The UFH "too hot" alert now has a known cause (doc 10): expect it on single-zone calls until the manifold bypass is fitted.

## Addendum 13 Dec 2026: recovery hold on "zone calling but not warming"

After a Heating Off test, the cold downstairs floor recovers at ~0.33 K/h and tripped "zone calling but not warming" (and the manifold too-hot alert, the mixer's known overshoot). The alert now stays quiet for **6 h after either controller returns to Auto** from another system mode: `input_datetime.heating_mode_restored` is stamped by `plant_record_heating_mode_restored` (state trigger on the controllers' `system_mode` attribute). Reloads: Input datetimes, Automations. New alerts this week are in the FDD repo (F23 phantom underfloor call, A051) and `plant_use_cases.yaml` (weekly pasteurisation push, from 20 Dec).

## Addendum 14-15 Dec 2026: alerts off the radio, F24/F25 live, a data-quality monitor

- **Hot water alerts moved to wired inputs.** "Hot water valve open, boiler not firing" and "reheat over 90 min" (14 Dec), then "reheat cut short" (15 Dec), now trigger on the valve-drive optos IN5/IN6, not on the RAMSES relay state: a missed or late relay message (see doc 05, 15 Dec) can no longer push a false alert. Reload: Automations.
- **F24 and F25 live** ([`fdd_f24_f25.yaml`](../config/homeassistant/packages/fdd_f24_f25.yaml) v1.2): F24 mixing valve not mixing (manifold flow > 64 °C, or with the zone valve and pump on, primary > 55 °C and mixing fraction ≥ 0.95, for 10 min); F25 underfloor zone valve passing (zone valve shut 30 min+, burner on, primary up more than 2.0 K in 30 min, for 2 min). Thresholds from three days of primary data: healthy maximum +0.40 K in 10 min with the valve shut.
- **Data-quality monitor** ([`data_quality.yaml`](../config/homeassistant/packages/data_quality.yaml) v1.2 + card): every 5 min checks the gas circuits against the meter, burns with no call seen, key inputs unknown for 30 min, gas charged to a radiator zone at or above setpoint, and one underfloor zone over 60 % of the underfloor gas. On its first evening it caught an F25 input that could never have fired (an entity id written as `_30min` where Home Assistant had made `_30_min`). Its first radiator check (one zone over 50 % of radiator gas) was replaced the next day: the zone was genuinely the one calling, so a share threshold only gave false alarms.
- **Boiler cycling package** ([`boiler_cycling.yaml`](../config/homeassistant/packages/boiler_cycling.yaml) + card): every burn classed by what was calling at switch-off; see doc 25.

## Addendum 16-18 Dec 2026: three alerts corrected, leftovers removed

- **Short cycling:** an underfloor-only start with the underfloor pump off now reads "Phantom call (F23): no heat is being taken" instead of "known behaviour, not a fault"; manifold temperatures are rounded to 1 dp. (The 16 Dec 05:56 and 07:22 alerts were exactly this case: flow and return 1.6-2.1 K apart, pump off.)
- **Boiler pressure falling:** the cold point ignores readings below 0.3 bar, so a boiler drained for a service no longer becomes the day's minimum ([doc 05](05-dhw-cylinders-expansion-and-tundish.md)).
- **Inlet floor drift:** a held-up night no longer counts ([doc 05](05-dhw-cylinders-expansion-and-tundish.md)).
- **Checked on real reheats (16 Dec):** "reheat cut short" (now triggered from the valve-drive inputs) stayed quiet on three normal reheats; "reheat over 90 minutes" stayed quiet on an 84-minute reheat after the morning showers.
- **Housekeeping:** three orphaned automations (removed from YAML earlier but still in the entity registry as unavailable) were deleted with a registry command. Lesson: HA's recorder doesn't store an automation's `last_triggered`; use the `automation_triggered` events to see what ran, and remember an event only means the conditions passed.
