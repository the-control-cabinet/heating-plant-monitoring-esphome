# bleed.py - read-only. Pressure around today's work (12:00-now): every minute's corrected pressure step > 0.01, plus pumps/heating state.
import sqlite3, datetime as dt, bisect
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
CR = 'control_room_esp32_control_room_'
now = dt.datetime.now(); T = now.timestamp(); mid = now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
def hm(t): return dt.datetime.fromtimestamp(t).strftime('%H:%M')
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
P, RET, BU = mk('sensor.' + CR + 'boiler_system_pressure'), mk('sensor.' + CR + 'boiler_return_temperature'), mk('binary_sensor.' + CR + 'boiler_burner_on')
RAD, IN7 = mk('binary_sensor.bdr_13_258561_active'), mk('binary_sensor.' + CR + 'opto_in7_ufh_relay')
print(' time  raw    ret   corr   step  | burner rad-relay ufh-relay')
prev = None
for t in range(int(mid + 12 * 3600), int(T), 120):
    p, r = f(P, t), f(RET, t)
    if p is None or r is None: continue
    c = p + 0.0027 * (26 - r)
    flag = '  <-- drop' if prev is not None and c - prev < -0.01 else ''
    if t % 600 == 0 or flag:
        print('%s  %.3f  %4.1f  %.3f  %s  | %s %s %s%s' % (hm(t), p, r, c, '%+.3f' % (c - prev) if prev is not None else '     ', at(BU, t), at(RAD, t), at(IN7, t), flag))
    prev = c
print('now: raw %.3f at return %.1f -> corrected %.3f' % (f(P, T), f(RET, T), f(P, T) + 0.0027 * (26 - f(RET, T))))
