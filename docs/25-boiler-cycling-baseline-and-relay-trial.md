# 25 Boiler cycling baseline and the underfloor boiler-relay trial

*13-14 Dec 2026. Read-only tools: [`singlezone.py`](../tools/singlezone.py), [`burnend.py`](../tools/burnend.py), [`relaycost.py`](../tools/relaycost.py).*

## 1. The question

Which burns are short, what ends them, and is there anything to change before Home Assistant takes over the firing (Stage 3)? Both hubs are already at Evohome's slowest settings (3 cycles/h, 5 min minimum on; load scaling off).

## 2. What underfloor-alone firing costs (3-11 Dec, supplier half-hourly gas)

| Underfloor calling alone | Burner h | kWh | Starts | Avg burn |
|---|---|---|---|---|
| 1 zone open | 10.2 | 99 (≈ £0.94/day) | 59 | 10.4 min |
| 2-3 zones | 7.8 | 119 | 79 | 5.9 min |
| 4+ zones | 8.8 | 185 | 68 | 7.7 min |
| With radiators or hot water also calling | - | - | 7-11 | 25-43 min |

Gas per burner hour rises with load (~9.7 kW at 1 zone, ~15 at 2-3, ~21 at 4+); the boiler's minimum CH output is 6.1 kW (spec sheet). **Single-zone firing is not a money problem** (under £1/day in total; only part of it is lost to cycling). The manifold bypass stays on the plumber's list for manifold temperature (60 °C+ with one loop open, FDD F22), not for cost.

## 3. What ends a burn (483 burns, 3-13 Dec)

| Calling at switch-off | Burns | Median | Ended by the call switching off | Return at switch-off |
|---|---|---|---|---|
| Underfloor alone, 1 zone | 115 | 3.6 min | 83 % | 56.5 °C |
| Underfloor alone, 2-3 zones | 72 | 4.9 min | 58 % | 53.6 °C |
| Underfloor alone, 4+ zones | 95 | 5.1 min | 79 % | 45.5 °C |
| Radiators alone | 154 | 5.1 min | 59 % | 57.3 °C |
| Hot water alone | 22 | 49.9 min | 73 % | 59.7 °C |

Flow at switch-off is 64.5-66 °C in every group: the boiler reaches its 65 °C target within ~4-5 min whatever is calling.

- **Underfloor:** ~25 short burns a day, mostly ended by its relay. The downstairs underfloor BDR91 is bound as a *zone valve*, so the 5-min minimum on time doesn't apply to it; near setpoint it pulses for 1-3 min every 20 min.
- **Radiators:** the median is the 5-min minimum (the upstairs radiator BDR91 is the hub's boiler relay); 41 % end on temperature because one small radiator is below the 6.1 kW minimum.
- **Condensing:** single-zone underfloor burns end with a 56.5 °C return (not condensing), 4+ zones at 45.5 °C.

## 4. Reopened: the underfloor BDR91 as the downstairs hub's boiler relay

Rejected on 28 Nov because it would "run the manifold pump on every right-cylinder reheat". The data says otherwise:

- Manifold pump on 61.8 h since 3 Dec, **0 min with no underfloor zone asking**: the pump follows the HCC80R's zones, not the relay (first seen 5 Dec).
- Cost: right-cylinder reheats 2.4/day, median 29 min → the underfloor zone valve open ~1.2 h/day more, pump off unless a zone asks.
- Gain: the 5-min minimum on time for the underfloor, fewer and longer burns, more shared (condensing) running.

**Trial from Sat 2 Jan 2027** (after the loops-in-halves leak test and Christmas), 4 days, one change: bind BDR91 13:039497 as BOILER CONTROL → BOILER RELAY on the downstairs hub. Judged against 3-13 Dec: underfloor-alone burns/day (~25), median burn (3.6-5.1 → ≥ 5 min), return at switch-off, condensing share (66 %); watched: right-cylinder reheat time and 60 °C, manifold temperature during reheats, F22 count, overshoot. Rolled back if the right cylinder stops reaching 60 °C or the manifold heats during reheats.

## 5. Then

Radiator balancing → (towel-rail trim, if no bypass yet) → 62-63 °C flow trial (pass: both cylinders still reach 60 °C). Stage 3 (HA-decided underfloor firing with its own minimum on time) remains the end state.

## 6. Addendum 14-15 Dec 2026: the baseline goes live

[`boiler_cycling.yaml`](../config/homeassistant/packages/boiler_cycling.yaml) classes every burn at switch-off by what was calling (underfloor 1 / 2-3 / 4+ zones, underfloor plus other, radiators, hot water, radiators plus hot water), counting a circuit that switched off within 30 s of the burner as calling. Each class keeps burns, burns under 3 min, minutes and return at switch-off, so the relay trial (2 Jan) compares like with like. First full day (14 Dec, the classing fix live from the evening): underfloor 4+ zones 6 burns (5 under 3 min), underfloor 1 zone 6 (all under 3 min), radiators 3, hot water 1; 6 earlier burns had no class (before the fix). 15 Dec morning: no unclassed burns.
