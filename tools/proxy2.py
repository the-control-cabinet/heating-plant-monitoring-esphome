# proxy2.py - read-only. Tighter pump-hour stand-ins: the HCC80R's own outputs (the pump follows the HCC80R).
import sqlite3, datetime as dt, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
CR = 'control_room_esp32_control_room_'
now = dt.datetime.now(); T = now.timestamp(); mid = now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
def mk(e):
    R = db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id "
                   "where m.entity_id=? and s.state not in ('unknown','unavailable') order by 1", (e,)).fetchall()
    return ([t for t, _ in R], [v for _, v in R])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(S, t):
    try: return float(at(S, t))
    except: return None
H = [mk('sensor.hcc80r_output_%d_demand_%s' % (i, n)) for i, n in ((1, 'kitchen'), (2, 'lounge'), (3, 'dining_room'), (4, 'hall'), (5, 'family_room'), (6, 'utility'))]
PUMP, IN7 = mk('binary_sensor.understairs_ufh_pump_running'), mk('binary_sensor.' + CR + 'opto_in7_ufh_relay')
print('day       | actual | C: any HCC80R output > 0 | D: C or relay | E: C and relay | errors C / D / E')
err = {'C': [], 'D': [], 'E': []}
for d in range(8, 0, -1):
    a, b = mid - d * 86400 + 3.75 * 3600, mid - (d - 1) * 86400 + 3.75 * 3600
    if b > T: continue
    n = {'A': 0, 'C': 0, 'D': 0, 'E': 0}
    for t in range(int(a), int(b), 60):
        h = any((f(S, t) or 0) > 0 for S in H); r = at(IN7, t) == 'on'
        n['A'] += at(PUMP, t) == 'on'; n['C'] += h; n['D'] += h or r; n['E'] += h and r
    act = n['A'] / 60
    if act > 0:
        for k in 'CDE': err[k].append(n[k] / 60 - act)
    print('to %s    | %5.2f  | %5.2f                    | %5.2f         | %5.2f          | %+.2f / %+.2f / %+.2f' % (
        dt.datetime.fromtimestamp(b).strftime('%a %d'), act, n['C'] / 60, n['D'] / 60, n['E'] / 60, n['C'] / 60 - act, n['D'] / 60 - act, n['E'] / 60 - act))
for k in 'CDE':
    e = err[k]; print('   %s: mean error %+.2f h, spread (sd) %.2f h' % (k, st.mean(e), st.pstdev(e)))
