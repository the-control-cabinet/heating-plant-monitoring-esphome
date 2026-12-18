# Heating Plant Monitoring: Boiler, Cylinders and Safety Devices on ESPHome

**Instrumenting a domestic heating plant the way a BMS instruments a plant room. Two ESP32-S3 boards running ESPHome monitor the boiler's flow/return temperatures, system pressure, electrical load and operating state; the boiler call, hot-water timer and cylinder stat signals alongside the Evohome relay states; both unvented hot-water cylinders (outlet temperatures, inlet pressures, tundish discharge); and the underfloor heating plant. A planned OpenTherm stage moves the boiler to modulating, PID-trimmed flow-temperature control, with Evohome as an input rather than the controller.**

[![YouTube](https://img.shields.io/badge/YouTube-The%20Control%20Cabinet-red?logo=youtube)](https://www.youtube.com/channel/UC5Cupmz7vlfcodpCX7k8iuQ)
[![Portfolio](https://img.shields.io/badge/Portfolio-the--control--cabinet-24292f?logo=github)](https://github.com/the-control-cabinet)
![ESPHome](https://img.shields.io/badge/ESPHome-ESP32--S3-000000)
![Signals](https://img.shields.io/badge/Points-31%20across%202%20boards-blue)
![Status](https://img.shields.io/badge/Status-Work%20in%20progress-orange)

> **The short version:** a plant-room points list built from scratch on two ESP32-S3 boards: temperatures (NTC dividers), pressures (0.5-4.5 V transducers through 10k/20k dividers), boiler current (SCT013 with a bias network) combined with flow temperature and the wired boiler call into **boiler states v3**, eight **230 V opto-isolated demand inputs**, and **pulsed tundish plates**. Thirty points and 25 alerts, commissioned on live plant.
>
> **What the data has found:**
> - **A slow heating leak, measured rather than guessed:** a temperature-corrected nightly pressure shows ~0.01-0.12 bar/day (~0.1-0.3 L/day on a 1.2 bar basis). Isolating the underfloor stopped it (30 Nov-2 Dec) and a cold day with the valves open lost nothing (12-13 Dec): **it needs the underfloor running**. Across 7 nights the loss tracks **underfloor hot-flow hours** (r +0.81; burner hours +0.34, radiators −0.15), no single zone stands out, and the exposed parts stayed dry overnight, so the common path (pump group, manifold body, zone valve, primary run) now leads; loops-in-halves decides next. A main manifold isolating valve passes; a method error in one script was caught and corrected ([doc 04](docs/04-pressure-and-leak-diagnosis.md#addendum-13-14-dec-2026-a-method-error-caught-the-leak-follows-underfloor-hot-flow-and-an-elimination-order)).
> - **A probe on the underfloor primary (11 Dec)** shows the mixing valve passing up to 94 % primary at times (loops 59.6 °C: the overshoot's cause), ~2 K lost on the run from the control room, no let-by at the UFH zone valve, and the hub firing the underfloor ~12 % of the time at 58-73 % demand ([doc 23](docs/23-ufh-primary-probe-mixing-condensing-and-gas-split.md)).
> - **Condensing by circuit:** underfloor 66 %, radiators 41 % (97 % on mild days, 20 % at ~0 °C), hot water 27 %; with the underfloor off the boiler condensed 22 % of the day. **Gas is split from the smart meter's actual kWh**, per minute between the circuits calling (checked against a half-hourly regression: daily split within ~4 kWh), and by underfloor and radiator zone in kWh and £ ([doc 23](docs/23-ufh-primary-probe-mixing-condensing-and-gas-split.md#6-gas-split-v6-v83-13-14-dec-actual-meter-gas-measured-check-radiator-zones)).
> - **What ends a burn (483 burns):** ~25 short underfloor-alone burns a day (median 3.6-5.1 min), mostly ended by the underfloor relay, which as a zone valve gets no minimum on time; the boiler reaches 65 °C in ~4-5 min on any single circuit. Single-zone firing costs under £1/day, so the manifold bypass is for temperature, not money; making the underfloor relay the hub's boiler relay is back on trial ([doc 25](docs/25-boiler-cycling-baseline-and-relay-trial.md)).
> - **Room thermal performance:** downstairs time constants 20-23 h, recovery **~0.8-0.9 K/h while calling** (an earlier 0.33 K/h was wrong: it averaged non-calling hours), Dining working ~3× harder per degree than Kitchen; the Lounge took 41 % of underfloor gas on 13 Dec from short solo evening calls ([doc 24](docs/24-room-thermal-performance-and-heating-strategy.md), decisions open).
> - **Short cycling cut by one setting:** boiler states validated against video of the boiler display; pump minimum speed P1 (100 %) gives one burn per radiator call, and **starts per degree-day fell from 6.8 to 3.6-3.8** on cold days (4-8 on mild days, where reheats and short underfloor-only burns dominate) ([doc 16](docs/16-boiler-states-short-cycling-and-v3.md), [doc 20](docs/20-gas-use-vs-weather-and-condensing.md)).
> - **Every gas kWh in Home Assistant was ~1.9× high** (calorific value 76.6 instead of the bill's 40.1); the corrected baseline is ~11.9 kWh per degree-day + 20 kWh/day, now tracked daily as **gas vs expected** ([doc 20](docs/20-gas-use-vs-weather-and-condensing.md)).
> - **Board connection drops were Home Assistant freezing** for 10-11 s every ~10 min (an Android TV integration) plus this board's message rate: ~96 % fewer drops after both fixes ([doc 19](docs/19-control-room-esp-api-drops.md)).
> - **Unvented cylinders:** a weeping relief valve caught by the tundish sensors; the expansion vessels idle below their 3.5 bar pre-charge on a ~2.5 bar supply; and **~225 L of system water against the boiler's 8 L vessel** ([doc 05](docs/05-dhw-cylinders-expansion-and-tundish.md), [doc 22](docs/22-system-volume-and-expansion.md)).
>
> **Where it stands (18 Dec 2026):** both boards live (understairs **v4.8**: board moved, clamp on two turns, a second manifold transducer fitted, manifold probes and gauge boxes being reconnected); leak on the underfloor side and follows underfloor hot-flow hours; **manifold vents ruled out**; **loops-in-halves test (A-B-B-A) from 19 Dec**; annual service done 16 Dec (condensate trap partly blocked, heat exchanger flushed, flue gas clean, flue to revisit); **F24/F25 live** and a **data-quality monitor**; three alerts corrected (phantom-call wording, a drained boiler, a held-up inlet); Play room setpoint on trial for the Dining draught; plumber return visit: automatic bypass, left zone valve, right expansion relief valve; boiler-relay trial for the underfloor from 2 Jan.

**Portfolio position:** Field level · step A of the heating programme (measure first). Feeds optimum start (C), OpenTherm control (E), the energy dashboard, FDD and the alarm strategy. Related: [Evohome controls & RAMSES-II](https://github.com/the-control-cabinet/evohome-heating-controls-ramses-integration) · [Mains water metering](https://github.com/the-control-cabinet/mains-water-metering-modbus-rtu) · [HA integration schedule](https://github.com/the-control-cabinet/home-assistant-integration-schedule)

---

## Status at a glance

| Area | Status |
|---|---|
| ESPHome firmware: control room + understairs | ✅ Both written and flashed |
| Control-room wiring | ✅ Off-board rework (gauge boxes, bus strip, posts, clamp strip): [schematic](docs/12-control-room-wiring-schematic.md) |
| Boiler pressure transducer | ✅ On GPIO6 (gauge box, screened backhaul), checked cold and hot against the dial; 10 µF at the pin (GPIO7 held low as its ground); junction box closed and contact-checked 1 Dec · ⏳ slow leak ~0.05-0.07 bar/day (~0.15-0.3 L/day), follows heating hours; nightly tracker (v6); **underfloor isolation test: leak is on the underfloor side** (2 Dec); Hall loop test from 3 Dec |
| Boiler flow/return NTCs | ✅ Installed, meter-checked (11 Nov) |
| Boiler current clamp + states | ✅ 2 turns, ±3% vs meter · ✅ **v3 live** (flow temperature + clamp + IN1), validated against video, two go-live fixes, first clean day 19 Nov ([doc 16](docs/16-boiler-states-short-cycling-and-v3.md)) |
| Opto board (8 inputs, own enclosure) | ✅ **Installed and commissioned 17 Nov**: all 8 inputs proven on and off ([doc 11](docs/11-opto-board-installation.md#6-installed-and-commissioned-17-nov-2026)) |
| Cylinder hot-outlet NTCs ×2 | ✅ Fitted, meter-checked, left/right verified · "hot water available" v4 with per-cylinder draw capture ([doc 14](docs/14-hot-water-stratification.md)) |
| Cylinder inlet pressures ×2 | ✅ Live, spans verified, 10 µF on both, expected pressure from the 5.87 m height (gap explained: check-valve ratchet), overnight floor trend ([doc 17](docs/17-cylinder-inlets-height-offset-tests-and-trend.md)) |
| Expansion vessels | ✅ Replaced 11 Nov (24 L, 3.5 bar = manufacturer spec), peak 3.8 bar on reheat · ⚠️ pressure reducing valves settle ~2.5 bar, so the vessels sit idle below 3.5 (plumber) · ⚠️ boiler's 8 L heating vessel short on paper for ~225 L ([doc 22](docs/22-system-volume-and-expansion.md)) ([doc 05](docs/05-dhw-cylinders-expansion-and-tundish.md#plumber-visit-and-commissioning-11-nov-2026)) |
| Tundish sensors ×2 | ✅ Commissioned, water-tested · ⚠️ **13 right-side events to 16 Dec, easing** (a drop or a few at a time, 0.75-4.0 bar against a 6 bar setting): a relief valve seat (expansion relief valve to be replaced on the plumber's return visit; T&P next if it continues) ([doc 05](docs/05-dhw-cylinders-expansion-and-tundish.md#addendum-16-18-dec-2026-the-right-relief-valves-timeline-the-plumbers-view-and-two-false-alerts-fixed)); reheat pressures hold flat, so the check valves are fine ([doc 05](docs/05-dhw-cylinders-expansion-and-tundish.md#addendum-6-dec-2026-standing-loss-reheat-pressures-and-what-the-right-side-really-needs)) ([doc 05](docs/05-dhw-cylinders-expansion-and-tundish.md#addendum-22-nov-2026-the-right-relief-valve-starts-to-weep)) |
| Alerts | ✅ **30 alerts live** ([doc 15](docs/15-alerts.md)): the alerts package, the inlet floor drift alert and 5 UFH manifold alerts (4 Dec); digest with hot water and UFH lines · 17-18 Dec: phantom-call wording, drained-boiler guard, held-up-inlet guard ([doc 15](docs/15-alerts.md#addendum-16-18-dec-2026-three-alerts-corrected-leftovers-removed)) |
| Short cycling | ✅ Open UFH loop ruled out · ✅ upstairs radiator relay proved to be the boiler relay (26 Nov) · ✅ towel rail open (interim, until the bypass) · ✅ **pump minimum speed P1 (100 %) kept** · ✅ **flow 65 °C kept** · UFH-only short calls → HA control · automatic bypass (plumber) · boiler has no anti-cycle setting ([doc 18](docs/18-bypass-trials-open-loads.md), [doc 16 §12](docs/16-boiler-states-short-cycling-and-v3.md#12-short-cycling-23-26-nov-where-the-short-burns-come-from)) |
| Understairs board: HCC80R supply current, UFH manifold flow/return, primary flow, manifold flow- and return-bar pressures, cooker clamp | ✅ **v4.8 (17 Dec)**: board moved to the wall, 6 m USB, clamp on two turns (scale 2.5), second (flow-bar) transducer fitted; ⏳ manifold probes and gauge boxes being reconnected, flow-bar zero against the return bar, 5 V check, cooker clamp at the consumer unit ([doc 10](docs/10-understairs-ufh-and-circuits.md#addendum-16-17-dec-2026-the-board-moved-a-second-transducer-two-turns-on-the-clamp-firmware-v48)) · earlier: v3 current bands, commissioned 4 Dec, primary flow probe 11 Dec ([doc 10](docs/10-understairs-ufh-and-circuits.md)) |
| Control-room connection | ✅ **Fixed** (~96 % fewer drops): ADB integration off + traffic-cut build · ✅ tidy build 30 Nov with a network log ([doc 19](docs/19-control-room-esp-api-drops.md#verdict-and-tidy-build-29-nov-1-dec-2026)) |
| Energy baseline | ✅ Gas per degree-day from long-term statistics; calorific value fixed 29 Nov; **gas vs expected** daily sensor; November changes reviewed 3 Dec (no measurable gas change yet; flow 65 °C cut return peaks ~3 K); next: radiator balancing, towel rail trim; re-check 13 Dec ([doc 20](docs/20-gas-use-vs-weather-and-condensing.md#addendum-3-dec-2026-what-the-november-changes-did)) |
| OpenTherm + PID | 📐 Designed in its own repo: [opentherm-boiler-control-esphome](https://github.com/the-control-cabinet/opentherm-boiler-control-esphome) · node hardware assembled |

Full tracker: [docs/08](docs/08-commissioning-tracker.md)

## Findings so far

| Finding | How it was found | Doc |
|---|---|---|
| **NTC noise was a 330 kΩ resistor** (should be 3.3 kΩ) | A powered voltage test on each divider | [02](docs/02-signal-conditioning-and-noise.md) |
| **Clamp cable screen joined to its white core**, shorting the new bias node | Bias read 0 V after the rework | [13](docs/13-off-board-wiring.md) |
| **Short cycling without a bypass**: 37 starts by mid-afternoon on a UFH-only day | Current-clamp states + flow/return | [Evohome A6](https://github.com/the-control-cabinet/evohome-heating-controls-ramses-integration/blob/main/docs/A6-pump-overrun-and-bypass.md) |
| **Weeping relief valve** from failed expansion vessels; new vessels stopped it (knee at 3.5 bar, 3.8 bar peak) until 22 Nov, when the **right** valve's seat began to pass (8 events to 29 Nov) | Tundish plates + inlet gauges | [05](docs/05-dhw-cylinders-expansion-and-tundish.md) |
| **A false 5 bar** from a pulled-out divider leg | Pin voltage exactly 1.5× its neighbour (the divider ratio) | [05](docs/05-dhw-cylinders-expansion-and-tundish.md#plumber-visit-and-commissioning-11-nov-2026) |
| **Both pressure reducing valves settle at ~2.5 bar** although marked 3.5 bar, with mains at ~2.9 bar | Inlet gauges + the mains flow meter at 18:31 | [05](docs/05-dhw-cylinders-expansion-and-tundish.md#plumber-visit-and-commissioning-11-nov-2026) |
| **The cylinder vessels sit idle below 3.5 bar**, so a cooling cylinder drops ~1.3 bar with no outflow | Left inlet 3.8 → 2.5 bar with no draws, against the right inlet held at 3.7 | [05](docs/05-dhw-cylinders-expansion-and-tundish.md#addendum-1-dec-2026-what-the-inlet-pressures-show-and-why-the-vessels-sit-idle) |
| **The boiler's 8 L vessel is short on paper** for ~225 L of system water | Radiator survey + underfloor areas | [22](docs/22-system-volume-and-expansion.md) |
| **Daily counters need the 23:00 statistics bucket**: the 00:00 bucket repeats the previous day | Repeated pairs in the starts column | [20](docs/20-gas-use-vs-weather-and-condensing.md#addendum-29-nov-1-dec-2026-longer-baseline-starts-per-degree-day-gas-vs-expected) |
| **Left/right swapped** on the inlet gauges and the outlet NTCs | A kitchen draw dipped one inlet and warmed the "other" outlet | [12](docs/12-control-room-wiring-schematic.md) |
| **The outlet NTC lags at rest**; per-cylinder draw capture fixes the estimate | Draw tests on each side | [14](docs/14-hot-water-stratification.md) |
| **The low CS92 pocket is adequate** (tops ~56-58 °C after reheats); legionella setpoint decision open | Captured tops vs probes | [14](docs/14-hot-water-stratification.md#is-the-low-probe-pocket-right-summary) |
| **`relay_demand` isn't a hot water on/off signal**; `heat_demand` is | False alerts mid-reheat | [15](docs/15-alerts.md) |
| **The clamp reads low-fire burning as "off"** (0.13-0.18 A) and the pump overrun as "firing" (0.30-0.40 A) | Flow-temperature burn detector vs clamp, 13-15 Nov | [16](docs/16-boiler-states-short-cycling-and-v3.md) |
| **Short cycling with radiators only**: ~50 s burns every ~2.6 min | Flow-confirmed, 15 Nov early morning | [16](docs/16-boiler-states-short-cycling-and-v3.md) |
| **Inlet noise needs filtering at the ADC pin**: the meter read steady while the ADC jumped | Pin swap + meter at each point; 10 µF at IO1 | [17](docs/17-cylinder-inlets-height-offset-tests-and-trend.md) |
| **v2 boiler states were inverted**: its "firing low" was the pump alone, its "ignition attempts" were the burner going out | Two videos of the boiler display aligned with the history | [16](docs/16-boiler-states-short-cycling-and-v3.md) |
| **The boiler cuts out at 72-73 °C and waits a fixed 86-120 s** (no setting for it) before relighting; radiators alone give 19 burns an hour | Video + v3 replay, 17-18 Nov | [16](docs/16-boiler-states-short-cycling-and-v3.md) |
| **Adding clamp turns moved pump-only onto a threshold** (0.35 → 0.38 A) and caused false light-offs | Next morning's replay | [16](docs/16-boiler-states-short-cycling-and-v3.md) |
| **The inlet "height gap" was the check valves holding peaks**, not a sensor error | Overnight mains − inlet = 0.55-0.58 bar = the 5.87 m height | [17](docs/17-cylinder-inlets-height-offset-tests-and-trend.md) |
| **A pump start dips the boiler pressure ~0.1 bar for ~14 min**, enough to fake a leak signal | Cold minimum read 0.99 then 0.0; fixed by counting only while the boiler is off | [04](docs/04-pressure-and-leak-diagnosis.md) |
| **A 3.5 bar vessel pre-charge on a ~2.5 bar supply** leaves the first part of expansion uncushioned (3.7-4.1 bar peaks) | Boyle's law vs measured peaks | [17](docs/17-cylinder-inlets-height-offset-tests-and-trend.md) |
| **Two false alerts after go-live, two one-line fixes**: an overrun with the valves shut kept "Burning"; a cold return made the boiler modulate up, which looked like flame-out | Each alert traced in the history; replayed before flashing | [16](docs/16-boiler-states-short-cycling-and-v3.md#10-fixes-after-go-live-18-19-nov) |
| **An automatic bypass adds flow, not load**; an open underfloor loop doesn't stop UFH-only cycling (flow − return 0.3 °C at 7 starts an hour) | Opto inputs + flow/return per alert, 19 Nov | [18](docs/18-bypass-trials-open-loads.md) |
| **A relay left unpowered was known to the hub in 10 minutes but to the radio check only after 3 hours** | Left cylinder at 39 % in the digest; the hub's own fault list | [15](docs/15-alerts.md#changes-19-nov-2026) |
| **IN8 is the boiler switched live from any circuit**, not the radiator relay (W8 linked to W7 until Stage 2); radiators-only figures redone from RAMSES | A radiator heating with its hub off; the junction box survey | [16 §11](docs/16-boiler-states-short-cycling-and-v3.md#11-fix-and-findings-20-22-nov) |
| **An open UFH loop is not a cure** for UFH-only cycling; the boiler has **no anti-cycle setting** and a 6.1 kW minimum | A/B test, 19-22 Nov burns by what's calling, the installation manual | [18](docs/18-bypass-trials-open-loads.md) |
| **The slow leak is real and steady: 0.04-0.055 bar/day** at like water temperature (~0.2 L/day); the low alert first fires on a long pump run (~0.1 bar dip) | Regression on 1,255 quiet overnight minutes | [04](docs/04-pressure-and-leak-diagnosis.md#addendum-19-22-nov-2026-cold-point-the-real-leak-rate-top-up-fault-codes) |
| **The upstairs radiator relay is the controller's boiler relay**: on the same second as the left hot water relay, off 5 min before it; it never runs under 5 min, while the UFH relay (a zone valve) gives 48 s pulses | RAMSES relay history 13-25 Nov + a hot water test with no radiator calling (26 Nov) | [16 §12](docs/16-boiler-states-short-cycling-and-v3.md#12-short-cycling-23-26-nov-where-the-short-burns-come-from) |
| **Water hammer ruled out at the cylinders**: 20 ms peak sensors saw no spike when showers closed | Temporary peak-pressure sensors, 24-26 Nov | [05](docs/05-dhw-cylinders-expansion-and-tundish.md#addendum-23-26-nov-2026-six-right-tundish-events-water-hammer-tested-and-ruled-out) |
| **Home Assistant froze for 10-11 s every ~10 min** (Android TV/ADB integration waiting on sleeping TV sticks); one board dropped because it sent ~7 messages/s into those stalls | A 1 s heartbeat: late-but-complete bursts vs lost values, matched to the hub's warnings | [19](docs/19-control-room-esp-api-drops.md#test-3-what-the-1-s-heartbeat-showed-28-29-nov-2026) |
| **Every gas kWh in Home Assistant was ~1.9× high**: calorific value 76.6 instead of 40.1 | Half-hour m³ vs kWh, then the bill's own formula | [20](docs/20-gas-use-vs-weather-and-condensing.md) |
| **The heating leak isn't the relief valve and isn't pressure-sensitive**; cylinder coils and filling loop would raise pressure, not lower it | 45 h dry tissue at the discharge; nights at 1.2 vs 0.9-1.1 bar | [04](docs/04-pressure-and-leak-diagnosis.md#addendum-28-29-nov-2026-the-relief-valve-ruled-out-two-nights-at-12-bar-what-the-data-rules-out) |
| **The leak is on the underfloor side**: shutting the manifold's flow and return valves for two nights stopped the loss; a plastic-pipe section shows no contraction drop when reopened | Nightly tracker at 26 °C, 30 Nov-2 Dec | [04](docs/04-pressure-and-leak-diagnosis.md#addendum-2-dec-2026-isolation-verdict-the-leak-is-on-the-underfloor-side) |
| **A relief valve weeping below its setting**: right tundish drips with the cylinder idle and steady at 3.7-4.0 bar, below 4.09 bar held dry earlier | Tundish plates + 2 s inlet data + 10 days of history | [05](docs/05-dhw-cylinders-expansion-and-tundish.md#addendum-22-nov-2026-the-right-relief-valve-starts-to-weep) |
| **A change-weighted mean biased the outside temperature** (up to 2 K high or 4.5 K low on a day), and with it gas vs expected | The 24 h mean against the Netatmo hourly means | [20](docs/20-gas-use-vs-weather-and-condensing.md#addendum-3-4-dec-2026-a-biased-outside-mean-time-weighted-condensing-and-why-balancing-comes-first) |
| **Flow 65 °C raised the condensing share (64 → 77-80 %) but shortened burns** (median 9.0 → 5.4 min), so balancing comes before a lower flow; closed as a pass 9 Dec (only the Play room short on the coldest day); with the underfloor back, 62-70 % (single-zone calls return hot) | Per-burn, time-weighted return | [20](docs/20-gas-use-vs-weather-and-condensing.md#addendum-3-4-dec-2026-a-biased-outside-mean-time-weighted-condensing-and-why-balancing-comes-first) |
| **The Hall loop is not singled out** (corrected 10 Dec): early nights suggested ~2× with it open, but on two nights a side with ±0.01 bar noise; an 8-hour heat dose didn't raise the loss (8 Dec) and a Hall-shut night (10 Dec, 0.048 on the 1.2 bar basis) lost as much as a Hall-on one. An actuator override only closes the return end, so a leak at rest needs a sealed test | Nightly tracker normalised by UFH relay hours; weather-matched look-back | [04](docs/04-pressure-and-leak-diagnosis.md#addendum-10-dec-2026-block-2-verdict-a-correction-and-the-gauge-goes-live) |
| **Manifold overshoot (59-63 °C) is low flow on single-zone calls plus a restart slug**, not the mixing valve setting; **there is no manifold bypass** | Per-run peaks vs loops open and boiler flow; live probe rise with the pump stopped; photos | [10](docs/10-understairs-ufh-and-circuits.md#addendum-5-6-dec-2026-overshoot-current-bands-the-pump-follows-the-hcc80r-and-the-evohome-coupling) |
| **The UFH pump follows the HCC80R, the boiler call follows the Evohome hub**: 48 % overlap on 5 Dec, 3.4 h of cold circulation, and 1 h 45 min of hub run-on with every zone at 0 % | HCC80R supply current bands vs the UFH relay opto; RAMSES relay and valve demand | [10](docs/10-understairs-ufh-and-circuits.md#addendum-5-6-dec-2026-overshoot-current-bands-the-pump-follows-the-hcc80r-and-the-evohome-coupling) |
| **The left cylinder misses 60 °C** when its late morning reheat is cut off at the window end | 15 days of the bottom probe against the schedules | [14](docs/14-hot-water-stratification.md#addendum-4-dec-2026-measured-cold-feed-60-c-review-and-the-morning-window) |
| **The right tundish weeps at 0.8-3.7 bar**: a passing seat, not over-pressure; the vessels peak at 3.4-3.9 bar | Tundish events against the inlet pressure, every reheat | [05](docs/05-dhw-cylinders-expansion-and-tundish.md#addendum-4-dec-2026-the-vessels-are-fine-the-right-tundish-isnt-over-pressure) |

## Architecture

```mermaid
flowchart TB
    subgraph PLANT["Plant"]
        B["Ideal Logic+ S30 boiler"]
        C1["Cylinder L (250 L unvented)"]
        C2["Cylinder R (250 L unvented)"]
        UFH["UFH manifold + pump"]
        BDR["4 × BDR91 + boiler switched live"]
    end
    subgraph CR["esp32-control-room-heating"]
        T["Flow/return NTCs"]
        P["Boiler pressure"]
        I["Boiler current (SCT013)"]
        O["8 × opto inputs<br/>(boiler call, timer, HW relays,<br/>valve drives, UFH, radiator relay)"]
        DH["Cylinder outlet NTCs ×2<br/>inlet pressures ×2"]
        TD["Tundish plates ×2"]
    end
    subgraph US["understairs-monitor"]
        UP["HCC80R supply current<br/>(controller + actuators + pump)"]
        UT["UFH manifold flow/return NTCs<br/>primary flow NTC (to fit)"]
        CK["Cooker circuit current"]
    end
    B --> T & P & I
    BDR --> O
    C1 & C2 --> DH & TD
    UFH --> UP & UT
    CR & US -->|"ESPHome API (encrypted)"| HA["Home Assistant<br/>dashboards · alerts · history"]
    OT["esp8266-opentherm (planned)<br/>D1 mini + DIYLESS shield"] <-.->|"OpenTherm"| B
    OT <-.->|"API"| HA
    EVO["Evohome via RAMSES-II"] --> HA
```

## Points list

| # | Point | Board / GPIO | Type | Range / scaling | Status |
|---|---|---|---|---|---|
| 1 | Boiler flow temperature | CR GPIO4 | AI | NTC 10k B3977 | ✅ Installed, meter-checked |
| 2 | Boiler return temperature | CR GPIO5 | AI | NTC 10k B3977 | ✅ Installed, meter-checked |
| 3 | Boiler ΔT | derived | Calc | Flow − return | ✅ Live |
| 4 | Boiler system pressure | CR GPIO6 | AI | 0-80 psi, 0.5-4.5 V, ÷0.667 (in the gauge box) | ✅ Calibrated, checked cold and hot against the dial |
| 5 | Boiler supply current | CR GPIO3 | AI | SCT013-015, 15 A/V | ✅ Live |
| 6 | Boiler state (v3) | derived | Multi-state | Flow temperature + current + IN1 boiler call | ✅ Live, validated against video ([doc 16](docs/16-boiler-states-short-cycling-and-v3.md)) |
| 7 | Firing without call | derived | Alarm | Burning with no boiler call | ✅ Live |
| 8 | IN1 boiler call (switched-live joint) | CR GPIO14 | DI | Opto, 230 V | ✅ Commissioned 17 Nov |
| 9 | IN2 hot water enabled (timer output) | CR GPIO18 | DI | Opto, 230 V | ✅ Commissioned 17 Nov |
| 10 | IN3 hot water relay L output | CR GPIO15 | DI | Opto, 230 V | ✅ Commissioned 17 Nov |
| 11 | IN4 hot water relay R output | CR GPIO16 | DI | Opto, 230 V | ✅ Commissioned 17 Nov |
| 12 | IN5-IN8: cylinder valve drives L/R, UFH relay, boiler switched live from any circuit (IN8) | CR GPIO17 / 11 / 12 / 42 | DI | Opto, 230 V | ✅ Commissioned 17 Nov ([doc 16 §11](docs/16-boiler-states-short-cycling-and-v3.md#11-fix-and-findings-20-22-nov)) |
| 13 | Cylinder L hot-outlet temperature | CR GPIO9 | AI | NTC (strap-on, lagged) | ✅ Live · left/right verified |
| 14 | Cylinder R hot-outlet temperature | CR GPIO8 | AI | NTC (strap-on, lagged) | ✅ Live · left/right verified |
| 15 | Cylinder L inlet pressure | CR GPIO1 | AI | 0-150 psi (10.34 bar) | ✅ Live, alerts on, span verified (gain 1.028) |
| 16 | Cylinder R inlet pressure | CR GPIO2 | AI | 0-150 psi | ✅ Live, alerts on, span verified |
| 17-18 | Tundish L / R wet + running | CR GPIO39 / 20 | DI | Pulsed plates, 2N7000 | ✅ Live |
| 19 | Tundish events | derived | Counter | Persistent | ✅ Live |
| 20 | HCC80R supply current (controller + actuators + pump) / state / pump running | US GPIO10 | AI + derived | SCT013-005 (≥ 0.20 A = pump running, provisional) | ✅ Live 4 Dec |
| 21-22 | UFH manifold flow / return (mixed side) + ΔT | US GPIO6 / 5 | AI | NTC 10k B3977, 100 nF | ✅ Live 4 Dec |
| 23 | Cooker circuit current / on | US GPIO2 | AI + derived | SCT013-030 (> 1.0 A = on) | Disabled until the clamp is fitted (electrician) |
| 24 | UFH manifold pressure | US GPIO1* | AI | 0-5 bar | 📐 Proposed (leak isolation) |
| 25 | UFH zone heat demand ×6 | via RAMSES-II | Network | From the HCC80R | ✅ Live (Evohome repo) |
| 26 | Board health (online; network log of API and Wi-Fi events) | both | Diagnostic | Investigation diagnostics retired 30 Nov | ✅ Live |
| 27-28 | Hot water available L / R | derived | Calc | Top used (live or captured after each cylinder's own draw) + bottom probe, cold feed helper ([doc 14](docs/14-hot-water-stratification.md)) | ✅ Live (v4) |
| 29 | Control-room ESP32 chip temperature | CR internal | Diagnostic | °C | ✅ Live (alert > 75 °C) |
| 30 | Alerts | derived | Alarm | 30 alerts (24 in the alerts package, the inlet floor drift alert, 5 UFH manifold alerts), commissioning gates ([doc 15](docs/15-alerts.md)) | ✅ Live |
| 31 | UFH primary flow temperature | understairs IO7 (pull-up from IO15) | AI | TT0P 10K B3977 on the primary flow into the mixing valve; mixing fraction, pipe loss, zone valve check ([doc 23](docs/23-ufh-primary-probe-mixing-condensing-and-gas-split.md)) | ✅ Live 11 Dec |

As built 11 Nov 2026: [doc 12](docs/12-control-room-wiring-schematic.md). CSV: [data/io-schedule.csv](data/io-schedule.csv)

## Key design points

- **Signal conditioning ([docs/02](docs/02-signal-conditioning-and-noise.md)):**
  - NTC dividers from 3V3
  - **10k/20k dividers** bring the 5 V sensors down to ≤3.0 V at the ADC
  - SCT013 clamps on a **1.65 V bias** with a 10 µF coupling capacitor, so both half-cycles stay in range
  - **ADC1 only** for analogue signals, since ADC2 is unusable with Wi-Fi on
- **NTC noise fix:** 100 nF at each ADC pin, twisted/shielded leads away from mains, `samples: 16` + median + moving average, decoupled 3V3, and probes lagged in.
- **Boiler current and states ([docs/03](docs/03-boiler-current-and-states.md), [docs/16](docs/16-boiler-states-short-cycling-and-v3.md)):** clamp on the **permanent live**, 2 turns. The clamp alone reads the boiler back to front at low fire, so **v3 decides "burning" from the flow temperature**, uses the current for pump states, and the IN1 boiler call for demand.
- **Slow leak ([docs/04](docs/04-pressure-and-leak-diagnosis.md)):** read the pressure once a night at the same return temperature (corrected to 26 °C), compute the loss per day, then isolate circuits one at a time. The relief valve, MagnaClean, cylinder coils, filling loop, boiler, radiators and the shared primary are ruled out; isolating the underfloor stopped the loss, so it is on the underfloor side (zone valve, underfloor pipes, pump group, manifold or loops).
- **Cylinders and tundishes ([docs/05](docs/05-dhw-cylinders-expansion-and-tundish.md)):** the inlet pressure trace reveals expansion-vessel health (a fast rise to the pre-charge, then a "knee" where the vessel takes over). Gauges sit between the pressure reducing valve and the vessel, so they read the cylinder. Tundish plates are pulsed (150 ms every 5 s) to limit electrolysis, debounced, and counted.
- **Hot water available ([docs/14](docs/14-hot-water-stratification.md)):** 0.4 × top + 0.6 × bottom, in litres at 40 °C. The top NTC lags at rest, so each cylinder detects its **own** draws from its outlet cooling and captures the top then; negative stratification is recognised as an artefact.
- **Alerts ([docs/15](docs/15-alerts.md)):** one HA package; inputs not yet commissioned sit behind gates so they can't false-alarm; several alerts are FDD rules running live.
- **Demand monitoring ([docs/06](docs/06-demand-monitoring-opto.md), [docs/11](docs/11-opto-board-installation.md)):** 230 V opto-isolation of the boiler switched live, the timer output and both cylinders' stat-passing points; relay states come from RAMSES-II.
- **Understairs UFH plant ([docs/10](docs/10-understairs-ufh-and-circuits.md)):** manifold flow/return probes and a clamp on the HCC80R's supply (controller, actuators and pump, banded into standby / actuators open / pump running), HCC80R zone demand via RAMSES-II, five alerts gated on the pump running, a digest line and a card. Floating inputs read convincing values, so unfitted sensors stay disabled in the firmware.
- **OpenTherm plan ([docs/07](docs/07-opentherm-and-pid-plan.md)):**
  - DIYLESS shield as the OpenTherm master, on its **own ESP8266 D1 mini node** (control kept separate from monitoring)
  - weather compensation + RAMSES-II demand trim + PID with anti-windup and minimum on/off times
  - DHW priority
  - an **interlocked relay changeover** back to Evohome control (force-guided contacts)

## Configuration files

| File | Content |
|---|---|
| [`config/esphome/esp32-control-room-heating.yaml`](config/esphome/esp32-control-room-heating.yaml) | Current control-room firmware: NTCs, pressure, clamp + state machine, opto inputs, tundishes |
| [`config/esphome/esp32-control-room-heating-proposed.yaml`](config/esphome/esp32-control-room-heating-proposed.yaml) | Superseded design-stage file: the dividers, filters, cylinder points and opto moves it proposed are all in the current firmware. Kept for the record |
| [`config/esphome/understairs-monitor.yaml`](config/esphome/understairs-monitor.yaml) | **v4.8, flashed 17 Dec:** HCC80R supply clamp (two turns) and state bands, UFH manifold flow/return and primary flow NTCs, return- and flow-bar transducers and their difference, cooker clamp ([doc 10](docs/10-understairs-ufh-and-circuits.md)) |
| [`config/homeassistant/packages/heating_plant_alerts.yaml`](config/homeassistant/packages/heating_plant_alerts.yaml) | Alerts package: commissioning gates, derived sensors, robust cold minimum, IN1 no-heat check, short-cycling verdict, Evohome hub faults, digest ([doc 15](docs/15-alerts.md)) |
| [`config/homeassistant/packages/dhw_hot_water_available.yaml`](config/homeassistant/packages/dhw_hot_water_available.yaml) | Hot water available v4: top used = max(outlet, bottom probe), usable 42-45 °C ramp ([doc 14](docs/14-hot-water-stratification.md)) |
| [`config/homeassistant/packages/cylinder_inlet_head.yaml`](config/homeassistant/packages/cylinder_inlet_head.yaml) | Expected pressure at the cylinders and each side's deviation ([doc 17](docs/17-cylinder-inlets-height-offset-tests-and-trend.md)) |
| [`config/homeassistant/packages/cylinder_inlet_floor_trend.yaml`](config/homeassistant/packages/cylinder_inlet_floor_trend.yaml) | Overnight inlet floor per side and a drift alert ([doc 17](docs/17-cylinder-inlets-height-offset-tests-and-trend.md)); held-up nights skipped (17 Dec) |
| [`config/homeassistant/packages/boiler_kpis.yaml`](config/homeassistant/packages/boiler_kpis.yaml) | Starts and firing time today, from boiler state v3's Burner On ([doc 16](docs/16-boiler-states-short-cycling-and-v3.md)) |
| [`config/homeassistant/packages/plant_trends.yaml`](config/homeassistant/packages/plant_trends.yaml) | Nightly leak tracker (pressure at a 26 °C return), outside temperature means, gas per degree-day ([doc 04](docs/04-pressure-and-leak-diagnosis.md), [doc 20](docs/20-gas-use-vs-weather-and-condensing.md)) |
| [`config/homeassistant/packages/fdd_f24_f25.yaml`](config/homeassistant/packages/fdd_f24_f25.yaml) | FDD F24 mixing valve not mixing and F25 underfloor zone valve passing, from the primary probe ([doc 15](docs/15-alerts.md)) |
| [`config/homeassistant/packages/boiler_cycling.yaml`](config/homeassistant/packages/boiler_cycling.yaml) | Every burn classed at switch-off by what was calling: burns, under 3 min, minutes, return ([doc 25](docs/25-boiler-cycling-baseline-and-relay-trial.md)) |
| [`config/homeassistant/packages/data_quality.yaml`](config/homeassistant/packages/data_quality.yaml) | Plausibility monitor for the analytics: gas vs meter, unclassed burns, dead inputs, gas to a satisfied zone, zone dominance ([doc 15](docs/15-alerts.md)) |
| [`config/homeassistant/packages/plant_use_cases.yaml`](config/homeassistant/packages/plant_use_cases.yaml) | Gas by circuit and zone from the meter (v8.4: a radiator zone at or above setpoint gets no share) ([doc 23](docs/23-ufh-primary-probe-mixing-condensing-and-gas-split.md)) |
| [`config/homeassistant/packages/ufh_manifold.yaml`](config/homeassistant/packages/ufh_manifold.yaml) | UFH manifold: highest zone demand, while-pumping temperatures, pump hours and duty, flow maximum, 5 alerts ([doc 10](docs/10-understairs-ufh-and-circuits.md)) |
| [`tools/`](tools/) | Read-only analysis and one-off maintenance scripts: UFH call analysis, entity rename via the registry API, statistics recompute for the outside mean; Dec 2026: sealed-manifold test, primary probe, condensing by circuit, use-case history, leak vs heating hours, lagging check, cold-day verdict (v2), cooldown, heat-loss index, schedules as run; 13-14 Dec: gas split check (splitfit), single-zone cost, burn endings, relay-change cost, corrected leak nights (leakfix), leak dose and zone fingerprint (dose2, zonefp2), expansion vessel check; 15 Dec: morning review (tue15), relay lag and radio (relaylag, relayrf2), zones demanding at setpoint (f26b), Play room trial table, cylinder standing loss (cylloss2) |
| [`config/homeassistant/dashboards/`](config/homeassistant/dashboards/) | Boiler plant card (with the cylinders), boiler state v3 + relays-vs-optos card, hot water card (v4), cylinder inlet card, leak tracker and gas vs expected card, boiler cycling card, data-quality card |
| [`hardware/gauge-box/`](hardware/gauge-box/) | Printed gauge boxes (boiler and cylinder bases, lid, OpenSCAD source) |
| [`config/homeassistant/pressure-statistics.example.yaml`](config/homeassistant/pressure-statistics.example.yaml) | Noise floor (1 h std dev), mean, 7-day change |

All credentials are `!secret` references.

## Documents

| Doc | Covers |
|---|---|
| [00 Project journal](docs/00-project-journal.md) | The dated story of the build, newest first |
| [01 Hardware and I/O schedule](docs/01-hardware-and-io-schedule.md) | Boards, pin rules, current vs proposed allocation, sensors |
| [02 Signal conditioning and noise](docs/02-signal-conditioning-and-noise.md) | Circuits, NTC noise fixes, calibration |
| [03 Boiler current and states](docs/03-boiler-current-and-states.md) | Clamp placement, turns, state banding, commissioning |
| [04 Pressure and leak diagnosis](docs/04-pressure-and-leak-diagnosis.md) | In-place zero/span (no draining), baseline stats, noise, leak-finding plan, robust cold minimum, cold point, temperature-corrected leak rate, fault history, relief valve ruled out, leak zones, nightly tracker (v6), backfill, underfloor isolation test and verdict (underfloor side), PE-X reopening lesson, Hall loop test |
| [05 DHW cylinders, expansion and tundish](docs/05-dhw-cylinders-expansion-and-tundish.md) | Outlet temperatures, inlet pressures, plumber work, tundish sensors, the right relief valve weeping, eight events, water hammer, condensation, burner timing and backflow ruled out, inlet pattern and idle vessels, meter blind spot, contact check |
| [06 Demand monitoring (opto)](docs/06-demand-monitoring-opto.md) | BDR91 and switched-live inputs |
| [07 OpenTherm and PID: summary](docs/07-opentherm-and-pid-plan.md) | Summary, roadmap and link to the control repo |
| [08 Commissioning tracker](docs/08-commissioning-tracker.md) | Item-by-item status |
| [09 Safety](docs/09-safety.md) | Mains, gas, unvented cylinders, pressure fittings |
| [10 Understairs: UFH plant and circuits](docs/10-understairs-ufh-and-circuits.md) | UFH pump and cooker clamps, UFH temperatures and placement, HCC80R data via RAMSES-II, manifold pressure for leak isolation, floating-input lesson |
| [11 Opto board installation](docs/11-opto-board-installation.md) | Tap points from the junction box survey, enclosure, wiring, commissioning tests |
| [12 Control-room wiring schematic](docs/12-control-room-wiring-schematic.md) | Full as-built drawing, pin table, power-up checks |
| [13 Off-board wiring](docs/13-off-board-wiring.md) | Gauge boxes, bus strip, posts, clamp strip and the screen fault |
| [14 Stratification and hot water available](docs/14-hot-water-stratification.md) | Top/bottom temperatures, estimate v4 (per-cylinder draw capture), probe position, Centerstore settings |
| [15 Alerts](docs/15-alerts.md) | The alerts package: switches, 24 alerts (plus the inlet floor drift alert and 5 UFH manifold alerts in their own packages), FDD mapping, commissioning lessons, hub faults |
| [16 Boiler states, short cycling and v3](docs/16-boiler-states-short-cycling-and-v3.md) | What the clamp can and can't tell, the flow-temperature burn detector, short cycling, v3 design and fixes, signal truth table, what the boiler can be set to do, pump and flow-temperature verdicts |
| [17 Cylinder inlets: offset, tests, trend](docs/17-cylinder-inlets-height-offset-tests-and-trend.md) | Height offset, vessel pre-charge, kick tests and Test 1, inlet group losses, overnight floor trend |
| [18 Short cycling: bypass vs open loads](docs/18-bypass-trials-open-loads.md) | What an automatic bypass does and doesn't do, the TPI floor on starts, open-load trials, corrected figures, the Lounge loop A/B test and data check, the towel rail trial's first result, next steps |
| [19 Control-room connection drops](docs/19-control-room-esp-api-drops.md) | 1-2 s Home Assistant disconnects: what was ruled out, the heartbeat test, Home Assistant freezes from the ADB integration, the traffic-cut fix, verdict and network log |
| [20 Gas use against the weather, and condensing](docs/20-gas-use-vs-weather-and-condensing.md) | Gas per degree-day baseline from long-term statistics, the calorific value error, condensing share, starts per degree-day, gas vs expected |
| [21 Eaves pipework and insulation](docs/21-eaves-pipe-insulation-plan.md) | Push-fit joints in the eaves, lagging, loft top-up over the pipes, prices |
| [22 System volume and expansion](docs/22-system-volume-and-expansion.md) | Radiator and underfloor schedule, ~225 L, the 8 L vessel check, inhibitor dose, assumptions |
| [23 UFH primary probe, mixing, condensing and gas split](docs/23-ufh-primary-probe-mixing-condensing-and-gas-split.md) | The primary probe (IO7/IO15), mixing fraction and overshoot, pipe loss, hub moderation measured, condensing by circuit, starts per firing hour, gas by circuit/zone in kWh and £, pasteurisation, pump without heat, top-up detector |
| [24 Room thermal performance and heating strategy](docs/24-room-thermal-performance-and-heating-strategy.md) | Cooldown time constants, work-per-degree index by outside band, schedules as run, recovery rate (corrected), who uses the underfloor gas, recommendations (under revision) |
| [25 Boiler cycling baseline and relay trial](docs/25-boiler-cycling-baseline-and-relay-trial.md) | Single-zone cost, what ends each burn (483 burns), return at switch-off, the underfloor relay as boiler relay reopened and its trial plan |

## Skills demonstrated

| Skill | Evidence |
|---|---|
| Plant-room points list | 30 points across AI, DI, derived, network, diagnostic and alarm types |
| Analogue signal conditioning | NTC dividers, 5 V→3.3 V dividers, CT bias and coupling, filtering |
| Current-based plant state detection | Boiler state machine from load current + demand |
| Pressure diagnostics | Leak decay-rate method; expansion-vessel health from inlet pressure |
| Life-safety-adjacent monitoring | Tundish discharge detection; unvented-cylinder safety checks; a weeping relief valve detected, the fix confirmed, then a passing seat caught |

| Commissioning | Point-to-point verification (left/right swaps found by a draw test); plausibility (a false 5 bar traced to a divider leg); span checks |
| Alarm management | 30 alerts with commissioning gates, persistence and FDD mapping; false alarms traced to the wrong input and corrected |
| Isolation and segregation | 230 V opto inputs; mains vs low-voltage separation |
| Controls design | OpenTherm master with PID, weather compensation, fail-safe interlock |

📺 [The Control Cabinet on YouTube](https://www.youtube.com/channel/UC5Cupmz7vlfcodpCX7k8iuQ)

*Built and documented by James · part of [The Control Cabinet BMS portfolio](https://github.com/the-control-cabinet). MIT Licence.*
