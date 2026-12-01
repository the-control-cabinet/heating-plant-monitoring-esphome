# 19 Control-room ESP: Home Assistant connection drops (22-29 Nov 2026)

**Status: cause found (two problems); fix on trial from 29 Nov 15:34.** Jump to [test 3](#test-3-what-the-1-s-heartbeat-showed-28-29-nov-2026).

## Symptom
Every entity on the control-room board went unavailable together for 1-2 s, then came back, many times a day (14 between 18:44 and 08:03 on 22-23 Nov; one of ~3 minutes when the router restarted). The board itself never restarted (uptime kept climbing) and its Wi-Fi signal was strong (−29 dBm). Missing samples matter here: alerts that read flow and return during a drop printed 0.0 °C.

## Evidence gathered
- **Home Assistant log (debug on the ESPHome integration):** the board closed the connection itself after a short silence; Home Assistant reconnected within ~0.2 s.
- **Router log:** no Wi-Fi disconnects or roams for the board; it stayed on the same access point throughout.
- **On-board counters (diagnostic firmware, 23 Nov 19:58):** Wi-Fi disconnects and API disconnects counted separately, plus loop time. Result over the first evening: 4 API drops, 0 Wi-Fi drops; loop time a normal 2-3 ms.
- **Wi-Fi power saving off (23 Nov 22:35):** no help: 22 API drops in 10.3 h, still 0 Wi-Fi drops.
- **Night-time tasks:** drops ran at the same rate all day (31 in 13.6 h on 24 Nov), so not Home Assistant backups or overnight jobs.
- **Other boards:** two Bluetooth proxies also showed connection resets, so it may not be this board alone.

## The lead
On 24 Nov at 22:08 the board was flashed with two extra diagnostic sensors that publish every 2 seconds ([doc 05](05-dhw-cylinders-expansion-and-tundish.md)). Nothing else changed. Drops fell from **~2.3 an hour to ~0.4 an hour**, and stayed there for two days (apart from a manual router restart). That points at the connection's quiet periods: with constant traffic the keep-alive path is rarely needed, and the drops mostly stop.

## Next
1. Catch the board's own log line at a drop to see which side's keep-alive fails.
2. Compare with the Bluetooth proxies' disconnect counts.
3. Decide between a permanent fix (shorter keep-alive, a small regular publish) and removing the cause.
4. Then remove the diagnostic sensors and counters, and turn power saving back to its default. All are flagged in the firmware header.

The firmware in [`config/esphome/esp32-control-room-heating.yaml`](../config/esphome/esp32-control-room-heating.yaml) is the diagnostic build that's running now.

## Test 2: traffic or sampling? (from 27 Nov 2026, 09:13)
The 24 Nov peak sensors changed two things at once: steady traffic to Home Assistant **and** 20 ms ADC sampling keeping the board's main loop busy. Baseline with them on: **0.43 drops an hour** (6 in 14 h, 26-27 Nov), 0 Wi-Fi drops.

One change: both peak sensors removed (their job was done: water hammer ruled out) and a **heartbeat** added, a diagnostic sensor that sends a changing value every second, the same message rate with no fast sampling.
- Drops stay near 0.4/h → **traffic** is the cure; a heartbeat (or a shorter keep-alive) becomes the permanent fix.
- Drops return to ~2/h → the **sampling/loop activity** was the cure; loop timing is the next lead.

Caveat, recorded honestly: the ESPHome dashboard had already updated itself, so this flash also took the board from 2026.11.0 to 2026.11.1. The 2026.11.1 notes touch nothing on this board. The rest of the fleet followed at ~10:35 the same day.

**Result: the heartbeat was not the fix.** 0.6 drops an hour from 27 Nov 11:00 to 28 Nov 09:45 (14 in 22.7 h), ~1.8/h on the morning of 29 Nov; still 0 Wi-Fi drops and no reboots. Steady traffic is not the cure, and "the lead" above was a coincidence: the fall after 24 Nov came with other changes. The heartbeat stayed in as an instrument, which is what found the cause.

## Test 3: what the 1 s heartbeat showed (28-29 Nov 2026)
A value that changes every second makes any gap in delivery visible, to the second, in Home Assistant's history.

**Problem A: Home Assistant itself froze for 10-11 s about every 10 minutes.** In 5 h of heartbeat history there were 46 delivery gaps over 3 s and 15 over 8 s. In the long ones the board's values all arrived late in one burst (every value present), so the board was running and **Home Assistant wasn't processing**. Each long gap ended at the same second as Home Assistant warnings: *"Update of media_player.… is taking over 10 seconds"* and *"Failed to execute an ADB command"*. The **Android TV (ADB) integration** (three Fire TV sticks and a Google TV) blocked Home Assistant's event loop while it waited for sleeping devices. After a freeze, queued mDNS packets were processed together, so the library saw "repeated announcements" from every ESP board at once and probed them all: a side effect, not a cause. **Fix: ADB entries disabled (29 Nov 13:15): gaps over 8 s fell from 15 in 5 h to 2 in 2.2 h, none on the 10-minute pattern.** Long term: Android TV Remote for the Google TV; ADB only where it is really needed.

**Problem B: this board's own stalls.** The drops continued after ADB was off (5 in 2.2 h). At each one, the board's stream stalled for **4-9 s**, then only 2-3 queued values arrived and the session closed (values after the reconnect jump: the rest were lost). Only this board drops, and it sent far more than any other: **~7 messages a second** (boiler current, three pin voltages and electrical state every 1 s, three fast pressures every 2 s, the heartbeat every 1 s). A short stall fills its send queue. The heartbeat added traffic, which fits the rise in drops after test 2.

**The fix on trial (flashed 29 Nov 15:34):** the same logic, far less traffic to Home Assistant (≈7 → ≈1.7 messages a second):
- boiler current and the three pin voltages stay at 1 s on the board (the state logic needs them) and go to Home Assistant as 5 s / 10 s averages under the same names (the alerts are unaffected);
- the electrical state is sent only when it changes;
- the three "(fast)" pressures are board-only (nothing in Home Assistant used them; the 1-minute main pressures are unchanged);
- the heartbeat stays as the stall detector for the verdict;
- a passive recorder keeps the board's newest warning and newest network log line as two text sensors, so the board's side of a drop survives the reconnect.

**First result:** 15:34-19:25: stalls still happen (up to 14.6 s) but the session **survives them**; **1 drop in 3.5 h** (17:51), against ~2.3/h in the 2.2 h before; one more at 18:33 was a router restart. The recorder caught no error from the board at warning level for 17:51; it keeps only the newest line, and a routine "API cleared warning" message replaced it 13 s later, so the final build keeps the last three lines with times. Verdict on 30 Nov (24 h), then a tidy build (diagnostics out, `flash_chip: mxic` to save IRAM as the board itself suggests).

**Also from this work:** the 1 s diagnostics had grown Home Assistant's database to 6.7 GB (pin voltages ~600-730k rows each in 10 days). Their history was purged and the file repacked to 5.6 GB; four alert-only sensors were excluded from history.

**Lessons**
- **A 1 s heartbeat is a cheap, exact instrument** for delivery gaps: it separates "the device stopped" (values missing) from "the receiver stopped" (values arrive late, all present).
- **One slow integration can freeze the whole hub.** Check the hub's own warnings before blaming a device.
- **Traffic is a cost, not a cure.** Send controllers' fast diagnostics to the hub only as averages.
- **Retire a lead when the test refutes it**, and say so.

## Verdict and tidy build (29 Nov-1 Dec 2026)

**Verdict (30 Nov 13:05): fixed.**

| Build | Window | Drops | Rate |
|---|---|---|---|
| Old build, ADB off | 13:15-15:34, 2.3 h | 5 | ~2.2/h |
| Traffic-cut build | 21.5 h | 2 real (a third at 18:33 was a router restart, excluded) | ~0.09/h, ~96 % fewer |

- None in the last 15.8 h of that window; the largest heartbeat gap was 15.8 s.
- Two 76-79 s delivery gaps in the evening with no disconnect: Home Assistant busy with large audit queries, not the board.
- With ADB disabled there were no periodic ~10-minute freezes, confirming the ADB integration as problem A.

**Tidy build, flashed 30 Nov 17:18** (`config/esphome/esp32-control-room-heating.yaml`). The traffic-cut logic is kept and the diagnostics are retired:
- **Removed:** the 1 s heartbeat, Wi-Fi/API counters, loop time, BSSID.
- **Added:** `flash_chip: mxic`.
- **New "last network log" text sensor:** keeps the newest 3 timestamped entries (ANSI codes and prefixes stripped, routine noise ignored). Entries cover API client connected/gone and Wi-Fi link connected/lost. Times come from Home Assistant, falling back to uptime.

ESPHome removes the entities a build no longer provides; Home Assistant moves them to its deleted entities.

**Since:**
- 15.2 h clean overnight.
- One API reconnect at 1 Dec 11:39:58, logged as "api.connection: Buffer full, ping queued" and then the client gone and back within 15 s. No reboot (uptime 23.3 h at 16:38).
- One drop in ~18 h is within the fixed rate; the log now says *why* when it happens.
- Note: "HA client" also fires when the ESPHome log viewer connects. It will be renamed "API client" at the next change.
