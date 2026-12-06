# overshoot.py - why some UFH pump runs overshoot 50 C and others hold (read-only, last 3 days)
import sqlite3, time, bisect
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
t0 = time.time() - 3 * 86400
def ser(e):
    r = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, t0)) if s not in (None, 'unknown', 'unavailable')]
    return ([t for t, _ in r], [s for _, s in r])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
FL = ser('sensor.understairs_ufh_manifold_flow_temperature')
RT = ser('sensor.understairs_ufh_manifold_return_temperature')
PU = ser('binary_sensor.understairs_ufh_pump_running')
BF = ser('sensor.control_room_esp32_control_room_boiler_flow_temperature')
BU = ser('binary_sensor.control_room_esp32_control_room_boiler_burner_on')
zn = ('kitchen', 'dining_room', 'family_room', 'lounge', 'hall', 'utility_room')
Z = {z: ser('sensor.ufh_zone_demand_' + z) for z in zn}
optos = [r[0] for r in db.execute("select entity_id from states_meta where entity_id like 'binary_sensor.control_room_esp32_control_room_opto_in%' order by 1")]
O = {o: ser(o) for o in optos}
short = {o: o.replace('binary_sensor.control_room_esp32_control_room_opto_', '') for o in optos}
print('control-room inputs found:', ', '.join(short.values()))
# pump runs
runs = []; on = None
for t, s in zip(*PU):
    if s == 'on' and on is None: on = t
    elif s == 'off' and on is not None: runs.append((on, t)); on = None
if on: runs.append((on, time.time()))
rows = []
for a, b in runs:
    if b - a < 300: continue
    pts = [(t, f(v)) for t, v in zip(*FL) if a <= t <= b and f(v) is not None]
    if not pts: continue
    tp, pk = max(pts, key=lambda p: p[1])
    late = [v for t, v in pts if t >= a + 600]
    settle = sorted(late)[len(late) // 2] if late else None
    gap = a - max([e for s_, e in runs if e <= a] or [a - 99999])
    nz = sum(1 for z in zn if (f(at(Z[z], tp)) or 0) > 0)
    oset = ' '.join(short[o] for o in optos if at(O[o], tp) == 'on')
    rows.append((a, (b - a) / 60, pk, (tp - a) / 60, settle, f(at(BF, tp)), f(at(RT, tp)), nz, gap / 60, at(BU, tp), oset))
print('\nstart         run_min  peak  peak_at_min  median_after10min  boiler_flow  return  zones_calling  gap_before_min  burner  inputs_on_at_peak')
for r in rows:
    print('%s  %6.0f  %5.1f  %6.1f  %8s  %8s  %6s  %3d  %8.0f  %4s  %s' % (time.strftime('%a %H:%M', time.localtime(r[0])), r[1], r[2], r[3],
          '%.1f' % r[4] if r[4] else '-', '%.1f' % r[5] if r[5] else '-', '%.1f' % r[6] if r[6] else '-', r[7], r[8], r[9], r[10]))
def summ(lbl, sel):
    if not sel: print(lbl, 'none'); return
    m = lambda i: sum(x[i] for x in sel if x[i] is not None) / max(1, sum(1 for x in sel if x[i] is not None))
    print('%-28s n=%2d  peak_at %.1f min  boiler %.1f  zones %.1f  gap_before %.0f min  run %.0f min' % (lbl, len(sel), m(3), m(5), m(7), m(8), m(1)))
    for o in optos:
        print('    %-30s on at peak in %d of %d' % (short[o], sum(1 for x in sel if short[o] in x[10].split()), len(sel)))
print()
summ('OVERSHOOT (peak > 55 C)', [r for r in rows if r[2] > 55])
summ('HELD (peak <= 52 C)', [r for r in rows if r[2] <= 52])
