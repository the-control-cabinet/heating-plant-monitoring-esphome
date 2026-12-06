# slug.py - test the two overshoot causes on every UFH pump start (read-only, last 4 days)
#  A restart slug: zone valve open (UFH relay on) while the pump is off -> hot water through the mixing
#    fitting -> manifold flow probe warms during the stop -> early peak when the pump restarts.
#  B low flow: few actuators open -> mixing valve can't hold -> high temperature that persists.
import sqlite3, time, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
t0 = time.time() - 4 * 86400
def ser(e):
    r = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, t0)) if s not in (None, 'unknown', 'unavailable')]
    return ([t for t, _ in r], [s for _, s in r])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
PU = ser('binary_sensor.understairs_ufh_pump_running')
FL = ser('sensor.understairs_ufh_manifold_flow_temperature')
IN7 = ser('binary_sensor.control_room_esp32_control_room_opto_in7_ufh_relay')
BF = ser('sensor.control_room_esp32_control_room_boiler_flow_temperature')
zn = {'kitchen': 2, 'dining_room': 1, 'family_room': 2, 'lounge': 2, 'hall': 1, 'utility_room': 1}
Z = {z: ser('sensor.ufh_zone_demand_' + z) for z in zn}
def frac_on(S, a, b, step=15):
    n = on = 0; t = a
    while t < b:
        n += 1; on += at(S, t) == 'on'; t += step
    return on / n if n else 0
def fl_window(a, b):
    return [f(s) for t, s in zip(*FL) if a <= t <= b and f(s) is not None and f(s) < 90]
ev = []; last_off = None; prev = None
for t, s in zip(*PU):
    if prev == 'on' and s == 'off': last_off = t
    if prev == 'off' and s == 'on' and last_off is not None:
        gap = t - last_off
        if 30 <= gap <= 4 * 3600:
            relay = frac_on(IN7, last_off, t)
            f_gap_start, f_gap_end = f(at(FL, last_off + 20)), f(at(FL, t - 5))
            early = fl_window(t, t + 180); late = fl_window(t + 300, t + 600)
            loops = sum(n for z, n in zn.items() if (f(at(Z[z], t + 60)) or 0) > 0)
            if early:
                ev.append(dict(t=t, gap=gap / 60, relay=relay, rise=(f_gap_end - f_gap_start) if f_gap_start and f_gap_end else None,
                               peak=max(early), late=st.median(late) if late else None, bf=f(at(BF, t)), loops=loops))
    prev = s
print('pump starts analysed: %d' % len(ev))
print('\nstart       gap_min  relay_on_in_gap  probe_change_in_gap  peak_0-3min  median_5-10min  boiler_flow  loops_open')
for e in ev:
    print('%s  %6.1f  %6.0f%%  %8s  %7.1f  %8s  %6s  %3d' % (time.strftime('%a %H:%M', time.localtime(e['t'])), e['gap'], 100 * e['relay'],
          '%+.1f' % e['rise'] if e['rise'] is not None else '-', e['peak'], '%.1f' % e['late'] if e['late'] else '-', '%.1f' % e['bf'] if e['bf'] else '-', e['loops']))
def grp(lbl, sel, key):
    v = [e[key] for e in sel if e[key] is not None]
    print('  %-46s n=%2d  mean %s' % (lbl, len(v), '%.1f' % (sum(v) / len(v)) if v else '-'))
print('\nA) restart slug: is the early peak / probe warming tied to the zone valve being open during the stop?')
op = [e for e in ev if e['relay'] >= 0.5 and 1 <= e['gap'] <= 20]; cl = [e for e in ev if e['relay'] < 0.1 and 1 <= e['gap'] <= 20]
grp('stop 1-20 min, relay ON  -> probe change in stop', op, 'rise'); grp('stop 1-20 min, relay OFF -> probe change in stop', cl, 'rise')
grp('stop 1-20 min, relay ON  -> peak 0-3 min', op, 'peak'); grp('stop 1-20 min, relay OFF -> peak 0-3 min', cl, 'peak')
print('\nB) low flow: does the settled temperature (5-10 min) rise as fewer loops are open?')
for lo, hi in ((1, 2), (3, 4), (5, 7), (8, 9)):
    grp('loops open %d-%d -> median 5-10 min' % (lo, hi), [e for e in ev if lo <= e['loops'] <= hi], 'late')
hb = [e for e in ev if e['bf'] and e['bf'] >= 63 and e['late']]
for lo, hi in ((1, 2), (3, 4), (5, 9)):
    grp('boiler flow >= 63 C, loops %d-%d -> median 5-10 min' % (lo, hi), [e for e in hb if lo <= e['loops'] <= hi], 'late')
