# 22 System volume and expansion vessel (1 Dec 2026)

**The sealed heating system holds about 225 L (range 190-250 L). On paper the boiler's built-in 8 L vessel is short: about 10 L is needed at today's 65 °C flow and about 14 L at an 80 °C design temperature. In practice the pressure only rises 0.2-0.35 bar from cold to hot, because the underfloor runs mixed at ~50 °C. An external ~12 L vessel would give proper margin. This is separate from the slow leak: the pressure never passes ~1.5 bar, and the boiler relief valve opens at 3 bar.**

![Summary](images/system-volume-and-leak-summary.png)

![Schedule](images/radiator-and-underfloor-schedule.png)

## Settings the figures assume
| Setting | Value |
|---|---|
| Boiler | Ideal Logic+ System S30, internal vessel 8 L at 0.75 bar, relief valve 3 bar |
| Flow temperature | 65 °C (since 28 Nov) |
| Underfloor mixing valve | ~50 °C |
| Pump minimum speed | P1 (100 %) |
| Cold fill | 1.0-1.3 bar (check uses 1.0) |
| Radiator output at 65 °C | rated (ΔT50) × 0.68: mean water ~57 °C, room 20 °C |

## Radiators and towel rails (measured 1 Dec)
Type from the depth (8 cm = 21, 10 cm = 22) and the top grille; sizes are height × length of the case only. Water and output are typical catalogue figures:
- type 21: 1,450 W and 5.2 L per metre;
- type 22: 1,800 W and 5.8 L per metre;
- chrome ladders: typical figures for a 1700 mm rail.

| Room | Emitter | Water (L) | Rated (W) | At 65 °C (W) |
|---|---|---|---|---|
| Play Room | 22, 600 × 1100 | 6.4 | 1,980 | 1,340 |
| Landing | 2 × 21, 600 × 600 | 6.2 | 1,740 | 1,180 |
| Master Bedroom | 22, 600 × 900 | 5.2 | 1,620 | 1,100 |
| Bedroom 2 | 21, 600 × 900 | 4.7 | 1,305 | 880 |
| Bedroom 3 | 21, 600 × 900 | 4.7 | 1,305 | 880 |
| Office | 21, 600 × 800 | 4.2 | 1,160 | 780 |
| Studio | 22, 600 × 600 | 3.5 | 1,080 | 730 |
| Guest Bedroom | 22, 600 × 600 | 3.5 | 1,080 | 730 |
| Master En-suite | chrome ladder, 1700 × 600 (no TRV, interim open load) | 9.0 | 780 | 530 |
| Guest Bathroom | chrome ladder, 1700 × 600 | 9.0 | 780 | 530 |
| Bedroom 2 En-suite | chrome ladder, 1700 × 500 | 7.5 | 650 | 440 |
| Bedroom 3 En-suite | chrome ladder, 1700 × 500 | 7.5 | 650 | 440 |
| Office En-suite | chrome ladder, 1700 × 500 | 7.5 | 650 | 440 |
| **Total (14)** | | **~79** | **~14,800** | **~10,000** |

Every emitter has an Evohome TRV except the Master En-suite rail.

## Underfloor
| Zone | Floor (m²) | Loops | Pipe (m) | Water (L) |
|---|---|---|---|---|
| Lounge | 31.7 | 2 | ~230 | ~26 |
| Kitchen | 27.4 | 2 | ~175 | ~20 |
| Family Room | 16.2 | 2 | ~130 | ~15 |
| Hall/WC | 15.5 | 1 | ~115 | ~13 |
| Dining | 11.5 | 1 | ~85 | ~10 |
| Utility | 4.5 | 1 | ~40 | ~5 |
| **Total** | **~107** | **9** | **~780** | **~88** |

**Assumed:** 16 × 2 mm PE-X (0.113 L/m) at 150 mm spacing (6.7 m of pipe per m²), plus 10 m of tails per loop; the Kitchen counted at 85 % for units. At this spacing the Lounge and Hall/WC loops exceed ~100 m, so they are probably laid wider and hold 10-15 L less. The installer's loop lengths would settle it.

## Cylinder coils, boiler and pipework
| Part | Basis | Water (L) |
|---|---|---|
| Cylinder coils | 2 × Centerstore 250 L indirect, ~7 L each (typical; the manual's coil table was unreadable) | ~14 |
| Boiler and underfloor manifold group | estimate | ~5 |
| 28 mm pipe | ~10 m × 0.54 L/m | ~5 |
| 22 mm pipe | ~60 m × 0.32 L/m | ~19 |
| 15 mm pipe | ~100 m × 0.145 L/m (~7 m per emitter) | ~15 |

The push-fit plastic runs are treated like copper, since the bore is similar. The pipework is the widest range, ~25-40 L.

## Total and vessel check
| | Water (L) |
|---|---|
| Underfloor | ~88 |
| Radiators and towel rails | ~79 |
| Pipework | ~39 |
| Cylinder coils | ~14 |
| Boiler and manifold | ~5 |
| **Total** | **~225 (190-250)** |

The vessel needed is the expansion volume divided by (1 − P₁/P₂), using absolute pressures: P₁ = fill 1.0 bar (2.0 bar absolute), P₂ = 2.65 bar working maximum (3.65 bar absolute).

| | At 65 °C | At 80 °C |
|---|---|---|
| Expansion from 10 °C | 1.96 % → ~4.4 L | 2.9 % → ~6.5 L |
| Vessel needed | ~10 L | ~14 L |
| Fitted | 8 L | 8 L |

**Inhibitor dose:** about 2-2.5 L of a typical concentrate at 1 L per 100 L.

**To confirm** (largest effect first): underfloor loop lengths or spacing, coil volume, pipe runs.

## Outputs against demand (for later)
At 65 °C the radiator circuit delivers ~10 kW and the underfloor ~107 m². These room-by-room outputs are the basis for checking which rooms are under-radiated and how low the flow temperature can go under weather compensation ([OpenTherm plan](07-opentherm-and-pid-plan.md)).
