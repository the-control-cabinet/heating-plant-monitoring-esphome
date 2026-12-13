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

- **Recovery ~0.33 K/h** after the cold day (Kitchen 17.1 → 19.0 °C in ~6 h at 85-91 % demand), capped by hub moderation as much as by the floor ([doc 23 §2](23-ufh-primary-probe-mixing-condensing-and-gas-split.md)).
- **Rooms coast rather than cool:** from 20 °C at 21:00 they reach ~15-17 °C by morning on a cold night, not 12, and then need 9-12 h to climb back; short comfort windows mostly end before the room arrives.
- **Gas follows the average room temperature.** Deep setbacks save gas; they just deliver little comfort with this floor. Blocks of 30-60 min can't move the room at all.
- **The underfloor is the efficient circuit** (66 % condensing) and is best run steadily at low demand; short high-demand bursts add short cycling.

## 5. Recommendations (for decision)

1. Drop blocks too short to work (Utility 07:00-07:30; weekend lunch blocks): small saving, no comfort change.
2. Raise the setback in used rooms (Dining, Kitchen, Family) from 12 to ~17 °C so mornings reach comfort: roughly +5-8 % underfloor gas in cold weather, less when mild.
3. Lounge evenings-only can't reach 20 °C from 12 °C: 16 °C background with 19 °C evening, or accept cooler.
4. Hall and Utility evening unchanged.
5. After any change, re-run `schedinfer.py`, `heatloss3.py` and gas per degree-day after 1-2 weeks. Stage 3 (HA/OpenTherm control without hub moderation) is what makes deep setbacks viable again.
