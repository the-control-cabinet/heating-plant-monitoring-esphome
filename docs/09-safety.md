# 09 · Safety

[← Back to README](../README.md)

- **Mains:** opto inputs and current clamps are on 230 V circuits. Isolate at the consumer unit or spur, prove dead, and keep the enclosures closed. Current clamps are non-invasive but still sit inside mains enclosures.
- **No gas work.** Nothing here touches the gas train. OpenTherm connects to low-voltage terminals only. The boiler's own safety limits stay in force.
- **Unvented cylinders:** expansion vessels, relief valves and pressure-reducing valves are **safety devices**. Their replacement is plumber work by a competent (G3-qualified) installer. The high-limit cut-out must be wired in series with each cylinder's zone valve: **verified on both cylinders (29 Oct 2026)**.
- **Pressure fittings:** transducers go on the right side of the reducing valve and are rated for the pressure (150 psi on the mains side, 5 bar on the primary).
- **Monitoring only:** apart from the planned OpenTherm stage (with a fail-safe interlock), nothing in this repo commands the plant.
- **Isolation points:** the junction box, timer and BDR91s are all on the **Boiler B6 30 mA RCBO**. Each cylinder's wiring panel also carries the **immersion supply** from the **Water heater B16 30 mA RCBO**: isolate both before opening a cylinder panel.
- **Induced voltage:** long parallel runs can show tens of volts on dead conductors with a high-impedance meter. Cross-check (timer and relays dark) rather than relying on one reading.
- **Shared enclosures:** where 230 V and logic wiring share the opto enclosure, the logic cable is mains-rated and segregated by a barrier.

## Open safety items (1 Dec 2026)

| Item | Found | Status |
|---|---|---|
| **Boiler supply flex has no earth core (no CPC)** | Junction box survey, Oct 2026 | ⚠️ Open, high priority. Gas Safe engineer to replace the flex with one carrying a CPC and prove the boiler's earth path. Until then, no work inside the boiler casing ([Evohome A4](https://github.com/the-control-cabinet/evohome-heating-controls-ramses-integration/blob/main/docs/A4-junction-box-survey-and-wiring.md)) |
| Junction box earth bar | Survey, Oct 2026 | ⏳ Fitted at the next isolation of the boiler circuit, with the Stage 1b tidy |
| No automatic bypass (the boiler manual requires one with TRVs on every radiator) | Survey + manual, Oct-Nov 2026 | ⏳ Plumber. Towel rail left open as an interim flow path ([doc 18](18-bypass-trials-open-loads.md)) |
| Right cylinder's expansion relief valve seat passing (8 tundish events 22-29 Nov) | Tundish sensors | ⏳ G3-qualified plumber ([doc 05](05-dhw-cylinders-expansion-and-tundish.md)) |
| Boiler's 8 L vessel short on paper for ~225 L of system water | Radiator and underfloor survey, 1 Dec | ⏳ Plumber to confirm; keep the flow temperature at 65 °C meanwhile ([doc 22](22-system-volume-and-expansion.md)) |
