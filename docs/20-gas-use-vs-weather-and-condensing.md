# 20 Gas use against the weather, and condensing (from 29 Nov 2026)

**Why:** the tuning so far (towel rail open load 22 Nov, pump 100 % 25 Nov, flow 65 °C 28 Nov, loft lagging 29 Nov) was judged on burns and room temperatures. The payoff measure is **gas per degree-day**.

## Method
- **Gas:** the Octopus Energy integration's imported statistics (`octopus_energy:gas_…_previous_accumulative_consumption_kwh`), daily deltas from Home Assistant's long-term statistics with a read-only `sqlite3` query. The entity of the same name holds no daily history; the integration's own imported statistic does.
- **Outside temperature:** the Netatmo outdoor module's long-term mean (stored in °F, converted).
- **Degree-days:** 15.5 °C base.

## A conversion error found on the way
The integration's **calorific value was set to 76.6 MJ/m³**; UK gas is ~39-40 and the latest bill shows **40.1** (formula on the bill: m³ × 1.02264 × CV ÷ 3.6). Every gas kWh in Home Assistant was **~1.91× too high** (e.g. 0.388 m³ shown as 8.443 kWh). Checked against the bill's meter readings for 18 Oct-1 Nov: the corrected figures agree to within a missing day. Fixed 29 Nov 19:19 (applies to new data only; older figures below are corrected by × 40.1/76.6).

## Baseline (27 Oct-21 Nov, corrected)
**Gas ≈ 11.9 kWh per degree-day + 20 kWh/day** (the fixed part ≈ hot water and standing losses). Day-to-day scatter: standard deviation 17 kWh.

| Period | Gas/day (corrected) | Degree-days | kWh per degree-day | vs baseline |
|---|---|---|---|---|
| 1-21 Nov | 127 | 9.1 | 14.0 | −1 kWh/day |
| 22-25 Nov (towel rail) | 180 | 13.2 | 13.6 | +3 kWh/day |
| 26-28 Nov (pump 100 %) | 161 | 12.0 | 13.5 | −1 kWh/day |
| 28 Nov (flow 65 °C most of the day) | 135 | 11.2 | 12.1 | −18 (one day) |

**No change measurable yet**, as expected: these changes targeted short cycling and comfort; a few percent needs ~2 weeks to show through the scatter. Re-run ~13 Dec. Data: [data/gas-degree-days-2026-10-16_11-28.csv](../data/gas-degree-days-2026-10-16_11-28.csv).

## Condensing share
Share of burner time with the return below 55 °C (pipe sensor, so relative): 24 Nov 55 %, 26 Nov 59 %, 27 Nov 66 %, 28 Nov 65 %, 29 Nov 68 %. Details in [doc 16 §13](16-boiler-states-short-cycling-and-v3.md#13-verdicts-27-29-nov-pump-at-100--kept-flow-at-65-c-kept).

## Live tracking
[`plant_trends.yaml`](../config/homeassistant/packages/plant_trends.yaml) keeps each day's outside mean (45 days) and works out **gas per degree-day** for the integration's latest gas day (its `last_reset`); the 21:30 digest reports it.

## Lessons
- **Check unit conversions against a bill** before trusting an energy dashboard.
- **Imported statistics can differ from the entity of the same name.** Query the statistic the integration actually writes.

## Addendum (29 Nov-1 Dec 2026): longer baseline, starts per degree-day, gas vs expected

**Refit over all clean days, 16 Oct-29 Nov:**
- **11.4 kWh per degree-day + 24 kWh/day, SD 20.** This confirms the first fit (11.9 + 20).
- **Wind:** rejected as a second factor. Adding it barely improves the fit (SD 20.2 → 19.7, correlation 0.23 with the residual). Storm days are outliers.
- **Paired ± residuals** on consecutive days are the energy supplier's import timing, so judge weekly means.
- **Scaling:** the calorific-value correction (×0.5235) applies only to gas days up to 27 Nov. Later days were imported after the fix.

**Starts and firing from long-term statistics.** Daily counters must be read from the **23:00 hourly bucket**: the 00:00 bucket carries the previous day's final value. Comparable from 18 Nov (clamp on 2 turns):

| Period | Starts per degree-day | Burn length |
|---|---|---|
| 18-22 Nov | 6.8 | 6-9 min |
| 26-27 Nov (pump P1) | 3.6-3.8 | 13-14 min |

- Like-for-like: −31 % at 14.5 degree-days, about −15 % at 9.
- Firing hours per degree-day stayed flat (0.84-0.95), at ~16 kW average firing rate. Same heat, longer burns.

**New sensor: gas vs expected** (`plant_trends.yaml` v5): actual gas minus (11.9 × degree-days + 20), per gas day, with the expected and actual values as attributes. It's the daily check that a change actually saved gas. The card is in `config/homeassistant/dashboards/leak-and-gas-card.yaml`.

**Evaluation plan:**
- 30 Nov to 2 Dec are excluded: the underfloor isolation test was running (the floors cooled, then reheated after reopening). 30 Nov read +30 kWh, which isn't interpreted. Judging resumes from 3 Dec.
- Pump P1: done (above).
- Flow 65 °C: judged on the first day with 12 or more degree-days.
- Lagging: worth ~2.5-3 kWh/day, which is below daily noise. It's only visible in two-week means; first re-check 13 Dec.
- **Lagging part 2 (3 Dec):** the middle-floor radiator flow (~14:50), then foam tape (rated −50 to 150 °C) on the control-room fittings and tight spots the tube won't fit, mainly on the boiler return (~16:50). One layer of tape saves roughly half what the 13 mm tube does, but it covers only short lengths. The top-floor radiator flow is still to do (lagging ordered). Change point for the boiler return probe: check for a step or slower cool-down from 16:50. The Hall loop test (Hall held at 12 °C from 3 Dec) also lowers demand while it runs, so 3-5 Dec are read with that in mind.

## Addendum (3 Dec 2026): what the November changes did

**Data:** 64 days of long-term statistics (1 Oct-3 Dec). Gas is taken in **m³ × 11.39 kWh/m³** (1.02264 × 40.1 ÷ 3.6), because the kWh statistics before 28 Nov still carry the old calorific value (~1.91× high). Degree-days from the Netatmo daily mean, base 15.5 °C (its long-term statistics are stored in °F, so they're converted first).

**Baseline (20 Oct-21 Nov):** gas ≈ **23.5 + 11.5 kWh per degree-day**, matching the refit above. Ordinary days scatter **±17 kWh (15 %)** around it, so a change has to save more than about 5 % to show within a week or two.

| Period | Gas vs the weather baseline |
|---|---|
| Towel rail open (22-24 Nov) | +1 % |
| + pump P1 (25-27 Nov) | +6 % |
| + flow 65 °C, loft lagging (28-29 Nov) | 0 % |
| All of 22-29 Nov | **+3 % ± 4 %: no measurable change** |
| Underfloor isolation (30 Nov-2 Dec) | excluded (floors reheating) |

**What each change did instead:**
- **Towel rail and pump P1:** aimed at short cycling, and they worked (starts per degree-day 6.8 → 3.6-3.8, longer burns; [doc 16 §13](16-boiler-states-short-cycling-and-v3.md#13-verdicts-27-29-nov-pump-at-100--kept-flow-at-65-c-kept)).
- **Flow 65 °C (28 Nov 09:55):** per burn, the **return peak fell from 57-59 °C to about 55 °C and the return at the end of a burn by about 3 K**; flow peaks ~70 → 66.5-67.5 °C. The time-weighted condensing share moved only modestly (55-66 % → 65-68 %). Worth roughly 1-3 % of gas: below the daily noise.
- **Loft lagging (29 Nov):** loft minus outdoor fell from about +4 K to +2-4 K since (tentative, the isolation test overlaps): roughly 1 K less heat into the loft.
- **Control-room lagging (3 Dec, tube plus foam tape on fittings):** judged from 4 Dec (the room ran 20-25 K above outdoor).
- **Comfort** held throughout.

**A measurement lesson:** a first per-burn pass counted sensor *readings* below 55 °C, not *time*. The return sensor reports on change, so readings bunch while the return is rising and still cool, which overstated the condensing share (~82 %). Peaks and end-of-burn values aren't affected; the share has to be time-weighted.

**Data notes:** the "today" counters (starts, firing time) carry over midnight in hourly statistics, so a day's total is the last value before midnight, not the day's maximum.

**Before the bypass and OpenTherm, still to do (no cost):**
1. **Radiator balancing** for a 15-20 K flow-return drop at each radiator (lockshields; nearest the boiler first), which attacks the return peaks directly.
2. **Towel rail trim** in steps after that, watching starts, burn length and the overrun-no-flow-path alert (F13); not below about a quarter turn until the bypass is fitted.
3. **Flow 60 °C: on hold.** The CH knob also sets the cylinder reheat flow, so at 60 °C the cylinders can't reach their 60 °C setpoint.
4. **Watch burns per day** at similar outdoor temperatures after the 65 °C change; re-run the per-burn analysis after each step. Two-week gas recheck: 13 Dec.

## Addendum (3-4 Dec 2026): a biased outside mean, time-weighted condensing, and why balancing comes first

**The 24 h outside mean was change-weighted.** Home Assistant's statistics `mean` averages *readings*, not time. The Netatmo module reports more often when the temperature is moving, so whichever part of the day was changing fastest dominated the 24 h mean: it ran **up to ~2 K high on some days and 4.5 K low on others** (1 Dec 12.2 °C stored against 10.1 °C true; 2 Dec 4.6 °C against 9.1 °C). Gas per degree-day and gas vs expected were built on it; the analyses in this doc were not (they use the Netatmo long-term hourly means, which are time-weighted). Fixed 3 Dec 21:57 (`average_step`), and the four derived sensors' past statistics were recomputed from the raw data ([`tools/fix_stats_outdoor_mean.py`](../tools/fix_stats_outdoor_mean.py): dry run first, original rows saved, Home Assistant stopped while it writes): 4,791 rows. Example: gas day 2 Dec moved from "17 kWh under expected" to "36 over"; the gas itself (132 kWh) didn't change, only the degree-days.
- **Units trap:** the Netatmo temperature's long-term statistics are stored in **°F** (the entity shows °C through a display override; Home Assistant converts consistently). Raw database queries must convert.

**Condensing share, time-weighted (replaces the "modest" figure above).** Share of burner time with the return below 55 °C: **64 % before flow 65 °C (23-28 Nov) → 80 % (28-30 Nov) and 77-78 % (from 2 Dec)**; return while firing 51.2 → 47.5-47.8 °C; peaks 57.8 → 55.0-55.3 °C.
- **But burns got shorter and more frequent:** median 9.0 → 5.4 min; 52 burns on 28 Nov against 26-38 in similar weather on 24-27 Nov. Part of the higher share is mechanical: a short burn ends before the return has warmed.
- **Reconciling with [doc 16 §13](16-boiler-states-short-cycling-and-v3.md#13-verdicts-27-29-nov-pump-at-100--kept-flow-at-65-c-kept)** (55-68 %): that used a different burn definition (burner-on time from v3 states over whole days, including the warm-up of long cylinder reheats). Both move the same way; this per-burn, time-weighted measure is the one to track from now on.
- **Net gas:** still no measurable change.

**So radiator balancing comes before a lower flow (62-63 °C).** Balancing lowers the return at the radiators and should *lengthen* burns; a lower flow temperature alone would shorten them further and also slows the last degrees of a cylinder reheat ([doc 14](14-hot-water-stratification.md)). Order: balancing → towel rail trim → 62-63 °C trial. Burns per day are watched (3-5 Dec excluded: Hall loop test).

## Addendum (6 Dec 2026): condensing share and gas during the Hall test

From [`tools/sun6late.py`](../tools/sun6late.py):
- **Condensing share** (return below 55 °C while firing): 62-73 % on most days since 26 Nov (1 Dec 50 %, radiators and hot water only, underfloor isolated). This is the baseline for the 62-63 °C flow trial.
- **Gas vs outside:** 28 Nov 135 kWh at 4.3 °C, 29 Nov 142 at 6.8, 30 Nov 90 at 10.1, 1 Dec 58 at 13.9 (underfloor isolated), 2 Dec 132 at 9.1 (floor recovering), 3 Dec 141 at 3.4, 4 Dec 142 at 5.9, 5 Dec 97 at 8.4. No visible gas effect from shutting the Hall.
- Housekeeping: the outdoor temperature's long-term statistics show means of 36-57, so they're stored in °F although the sensor reads °C (a unit mismatch to fix in Developer tools → Statistics).

## Addendum (9 Dec 2026): flow 65 °C closed, KPIs since 3 Dec, and the control-room lagging

**Flow 65 °C: closed as a pass.** Its qualifying cold day came on Thu 3 Dec (12.1 degree days). Radiator rooms were within ~1 K and short at most ~1.5 h, except the **Play room** (5.2 h, 1.9 K; it also appears as RAMSES zone 0b), which goes into radiator balancing. Underfloor zones ran short too, but that is the hub's moderation, not flow temperature ([`tools/now9.py`](../tools/now9.py)).

**Boiler KPIs by day** ([`tools/trials9.py`](../tools/trials9.py)):

| Day | DD | Burns | Starts/DD | Median burn | Under 3 min | Condensing (time) |
|---|---|---|---|---|---|---|
| Thu 3 Dec | 12.1 | 49 | 4.0 | 5.3 | 9 | 70 % |
| Fri 4 | 9.5 | 51 | 5.4 | 5.9 | 17 | 62 % |
| Sat 5 | 7.1 | 55 | 7.8 | 4.9 | 6 | 65 % |
| Sun 6 | 6.8 | 55 | 8.1 | 4.9 | 10 | 65 % |
| Mon 7 (Hall dose) | 7.9 | 56 | 7.1 | 5.6 | 11 | 43 % |
| Tue 8 | 6.8 | 41 | 6.0 | 4.9 | 9 | 65 % |

Starts per degree day look worse on mild days (fixed hot-water and short underfloor burns over fewer degree days). Condensing fell from 77-80 % (28 Nov-2 Dec, underfloor isolated) to 62-70 % with the underfloor back: single-zone underfloor calls return hot water. Boiler flow peaks at 69-70 °C against the 65 °C setpoint (on/off overshoot before cut-out).

**Control-room lagging (3 Dec):** after a burn the boiler return now cools **7.0 K in 20 min instead of 8.5 K** (median; 17 gaps before, 12 after), about 18 % slower. The room-temperature comparison is for the 13 Dec review.

## Addendum (10 Dec 2026): lagging completed

The loft (eaves) primaries were lagged in two parts (29 Nov, then finished 10 Dec), the control-room pipework on 3 Dec and 10 Dec, and the cylinders' cold inlets on 8 Dec. Short copper tails and push-fit elbows at the wall penetrations were left bare on purpose (small, and the joints stay visible). The full before/after review uses weather-matched nights and the control-room room sensor; 13 Dec is the first look, a verdict needs 1-2 weeks after completion.

![Loft: lagged primaries and pipe runs over the insulation](images/loft-primaries-lagged-overview-2026-12-10.jpg)
*Loft: the lagged runs over the insulation.*

![Loft: lagged primaries leaving the eaves](images/loft-primaries-lagged-runs-2026-12-10.jpg)
*K-Flex on the primaries leaving the eaves.*

![Loft: lagged pipes at the wall, joints left visible](images/loft-primaries-lagged-wall-2026-12-10.jpg)
*At the wall: pipe lagged up to the fittings, joints left visible.*
