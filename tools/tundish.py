# tundish.py - read-only. Every right-tundish event since 21 Nov: time, length, right inlet pressure, reheat/draw state.
import sqlite3, datetime as dt, bisect, re
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
CR = 'control_room_esp32_control_room_'
def hm(t): return dt.datetime.fromtimestamp(t).strftime('%a %d %b %H:%M')
def mk(e):
    R = db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id "
                   "where m.entity_id=? and s.state not in ('unknown','unavailable') order by 1", (e,)).fetchall()
    return ([t for t, _ in R], [v for _, v in R])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def rng(S, a, b):
    v = [float(x) for t, x in zip(*S) if a - 60 <= t <= b + 60]
    return (min(v), max(v)) if v else (None, None)
ids = [r[0] for r in db.execute("select entity_id from states_meta where entity_id like '%tundish%'")]
print('tundish entities:', ids)
P = mk('sensor.' + CR + 'cylinder_right_inlet_pressure'); IN6 = mk('binary_sensor.' + CR + 'opto_in6_cylinder_right_valve_drive')
for side in ('right', 'left'):
    bins = [e for e in ids if e.startswith('binary_sensor.') and side in e]
    print('\n== %s tundish wet periods (from %s)' % (side.upper(), bins))
    for e in bins:
        S = mk(e); on = None; n = 0
        for t, v in zip(*S):
            if v == 'on' and on is None: on = t
            elif v == 'off' and on is not None:
                n += 1; lo, hi = rng(P, on, t) if side == 'right' else (None, None)
                print('   %2d %s  %5.1f min | right inlet %s-%s bar | right reheat %s' % (n, hm(on), (t - on) / 60, lo, hi, at(IN6, on)))
                on = None
        if on: print('   still wet since', hm(on))
    cnt = [e for e in ids if e.startswith('sensor.') and side in e and 'event' in e]
    for e in cnt:
        S = mk(e); last = None; out = []
        for t, v in zip(*S):
            try: v = float(v)
            except: continue
            if last is not None and v > last: out.append((t, v))
            last = v
        print('   counter %s: now %s; increments: %s' % (e, last, ', '.join('%s (%g)' % (hm(t), v) for t, v in out[-20:]) or 'none recorded'))
