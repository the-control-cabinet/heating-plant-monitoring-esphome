# 24 Room thermal performance and heating strategy (downstairs underfloor, Dec 2026)

[← Back to README](../README.md)

**Status: analysis done, decisions open.** A leak test (12-13 Dec) held the downstairs underfloor off for 29 hours, which doubled as a cooldown test. With 33 days of long-term statistics on zone demand and room temperature, it gives a first quantitative picture of how each room loses and regains heat, and what that means for setbacks and schedules.

## 1. Cooldown time constants (Fri 22:41 → Sun 03:50, underfloor fully off)

Fit of (room − outside) = A·e^(−t/τ) on hourly points; outside −1.7 to 10.6 °C.

| Zone | Start → end (°C) | τ (h) | Loss of lead per hour |
|---|---|---|---|
| Lounge | 20.5 → 16.9 | 22 | 4.4 % |
| Family | 20.0 → 15.8 | 20 | 5.0 % |
| Kitchen | 20.2 → 17.1 | 23 | 4.3 % |
| Dining | 18.4 → 15.3 | 20 | 5.0 % |
| Hall | 19.3 → 16.2 | 21 | 4.6 % |
| Utility | 20.3 → 18.4 | 23 | 4.3 % (own heat gains) |

τ is heat stored ÷ heat lost (a ratio, not loss alone). One weather point so far; a mild-night repeat is planned.

## 2. Work per degree (33 days of hourly statistics)

Daily mean zone demand (%) against daily mean (room − outside), slope through the origin, split by outside band. Demand is the hub's request, not kW, so it compares zones on the same floor fairly.

| Zone | Overall | Cold < 5 °C | Mid 5-9 °C | Mild ≥ 9 °C (4 days) |
|---|---|---|---|---|
| **Dining** | **1.83** | **1.91** | 1.77 | 1.32 |
| Family | 1.32 | 1.27 | 1.34 | 1.79 |
| Lounge | 0.92 | 0.83 | 1.07 | 1.08 |
| Hall | 0.70 | 0.69 | 0.75 | 0.49 |
| Kitchen | 0.62 | 0.64 | 0.55 | 0.74 |
| Utility | ~0 | | | |

Dining works ~3× harder per degree than Kitchen or Hall and harder still in the cold: either exposure/air leakage or an underfloor loop that can't deliver (sludge, loop flow, see [doc 10](10-understairs-ufh-and-circuits.md)). Hours at ≥ 80 % demand: Lounge 60, Dining 56, Family 54, Hall 3, Kitchen 1. (A first "short of setpoint at ≥ 80 % demand" measure was circular, because the hub only asks that hard when a room is already ~1.5 K short, and was dropped.)

## 3. Schedules as run (setpoint history 4-13 Dec)

Evohome optimum start is on (morning starts move with the weather, e.g. Dining 04:31-07:19). Comfort 19.5-20 °C, setback **12 °C** everywhere; comfort windows **0.5-4 h** (Lounge evenings only; Utility 07:00-07:30; weekend lunchtime blocks of 30-120 min). No comfort period lasts 6 h, so a steady-state "can the floor keep up" test is not possible yet.

## 4. What it means

- **Recovery ~0.8-0.9 K/h while a zone is calling** (corrected 13 Dec: Dining 15.9 → 18.3 °C 06:00-09:00, Family 15.8 → 18.4, Hall 16.4 → 18.8). The first figure of ~0.33 K/h averaged in hours when the zones were not calling (Kitchen's setpoint stayed at 12 °C until 06:05) and was wrong. Hub moderation still limits it ([doc 23 §2](23-ufh-primary-probe-mixing-condensing-and-gas-split.md)).
- **Rooms coast rather than cool:** from 20 °C at 21:00 they reach ~15-17 °C by morning on a cold night, not 12; at ~0.85 K/h that is 3-6 h of calling to climb back, so optimum start can recover a morning if it starts early enough, but 0.5-2 h comfort windows still end before the room arrives.
- **Gas follows the average room temperature.** Deep setbacks save gas; they just deliver little comfort with this floor. Blocks of 30-60 min can't move the room at all.
- **The underfloor is the efficient circuit** (66 % condensing) and is best run steadily at low demand; short high-demand bursts add short cycling.

## 5. Recommendations (under revision, 14 Dec)

The recovery correction (§4) makes 12 °C setbacks more workable than first thought, so recommendation 2 is being re-derived; 1, 3 and 4 stand.

1. Drop blocks too short to work (Utility 07:00-07:30; weekend lunch blocks): small saving, no comfort change.
2. Raise the setback in used rooms (Dining, Kitchen, Family) from 12 to ~17 °C so mornings reach comfort: roughly +5-8 % underfloor gas in cold weather, less when mild.
3. Lounge evenings-only can't reach 20 °C from 12 °C: 16 °C background with 19 °C evening, or accept cooler.
4. Hall and Utility evening unchanged.
5. After any change, re-run `schedinfer.py`, `heatloss3.py` and gas per degree-day after 1-2 weeks. Stage 3 (HA/OpenTherm control without hub moderation) is what makes deep setbacks viable again.

## 6. Addendum 13-14 Dec 2026: who uses the underfloor gas

With gas now split per minute between the circuits calling and per underfloor zone by demand ([doc 23 §6](23-ufh-primary-probe-mixing-condensing-and-gas-split.md)), the first full measured day (13 Dec, recalculated from midnight history) gave: Lounge **41 %**, Dining 21 %, Family 16 %, Kitchen 13 %, Hall 10 %, Utility 0 %. The Lounge called for only 3.5 h (Dining 8.8 h) but alone and at high demand, often as the only zone open: 184 min of single-zone underfloor firing that day, the manifold's hot, low-flow case ([doc 25](25-boiler-cycling-baseline-and-relay-trial.md)). Its work-per-degree index is mid-range (0.92), so the lever is the **schedule** (a longer, gentler evening window or a shallower setback), not the room. To be judged on ordinary weekdays before any change.

## 7. Addendum 15 Dec 2026: a weekday Lounge, a genuine radiator share, and one setting on trial

- **Lounge:** 41 % of underfloor gas on Sunday 13 Dec, 4 % on Monday 14 Dec (Family 44 %, Dining 43 %): the Lounge share is its weekend schedule, not a fault.
- **One radiator zone took 63 % of radiator gas (14 Dec), and it was genuine.** The Play room (19 °C 06:00-08:00 and 15:00-22:00, 12 °C otherwise) only drifts to 18.4-18.5 °C in setback, but calls at 59-67 % demand at each recovery while the other upstairs zones are satisfied, so each of its calls runs the whole radiator circuit (pipework and the open towel rail) for one room.
- **Zones asking for heat at or above setpoint (7 days):** of 306 radiator-relay minutes a day, 207 had a zone below setpoint calling, 82 were left-cylinder reheats (this relay is the hub's boiler relay), **13 were zones at or above setpoint only** (mostly that room) and 5 were switching edges. Valve demand lagging a setback never fired the boiler. Sized, not made a rule ([`tools/f26b.py`](../tools/f26b.py)).
- **Trial from 15 Dec:** the Play room's comfort setpoint 19.0 → 18.5 °C. It is held at 19 °C only to stop a cold draught into the Dining room, so the trial is judged on Dining (07:00/08:00 temperature against 18.8-19.1 °C, underfloor demand and gas) and on radiator relay minutes (165-350/day before), on Mon 21 Dec, like-for-like outside temperatures; reverted at once if the draught is noticed ([`tools/playtrial.py`](../tools/playtrial.py)).

## 8. Addendum 16-18 Dec 2026: a silent radiator valve, an overshooting room, and the Play room trial so far

**A first-floor bedroom's radiator valve (zone 05) sent no demand for at least a week** while the room's temperature, from its wall thermostat, looked normal: on five spells the room sat 0.4-1.3 K below setpoint for up to 4.5 h with demand blank throughout. After a battery change and refit (the screen had shown no low-battery warning) it called 92-95 % within a minute of each setpoint rise. Cause not proven: weak cells or a radio that needed a restart. Lesson: a zone sensed by a wall thermostat hides a dead valve; check each valve's demand, not just the room.

**The same room overshoots.** After its evening call it reached setpoint at 18:32 but carried on to +1.3 K by 20:07 with the valve still 11-50 % open (these valves close slowly). That, plus slow cooling (−0.12 K/h with no radiator running), explains why it sits at 20-21 °C on a 12 °C setback. Its radiator gets more flow than it needs: first on the list for radiator balancing.

**Play room at 18.5 °C (from 15 Dec), evenings so far.** Before the trial the Play room called for 331-360 minutes every evening. On a mild evening (14.2 °C) it called for none and Dining was unchanged; on a colder one (8.0 °C) it called all evening and Dining ran about 0.4-0.7 K lower at 17:00 than on 9-10 °C evenings, about 0.2 K lower by 20:00. Mornings unaffected so far (Dining 18.7-19.1 °C). One cold evening is a hint, not a result: the verdict weighs Dining against the radiator minutes saved.
