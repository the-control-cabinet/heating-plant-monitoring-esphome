# leftnight.py - why does the LEFT cylinder probe rise overnight? Valve drive periods 22:00-06:00 vs probe (read-only)
import sqlite3, datetime as dt, bisect
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
NOW = dt.datetime.now(); T0 = (NOW - dt.timedelta(days=13)).timestamp()
def ser(e):
    r = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, T0)) if s not in (None, 'unknown', 'unavailable')]
    return ([t for t, _ in r], [s for _, s in r])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
CR = 'control_room_esp32_control_room_'
for lbl, v, p in (('LEFT', 'in5_cylinder_left_valve_drive', 'sensor.dhw_07_045307_temperature'), ('RIGHT', 'in6_cylinder_right_valve_drive', 'sensor.dhw_07_040975_temperature')):
    V = ser('binary_sensor.' + CR + 'opto_' + v); P = ser(p)
    print('\n=== %s: valve drive ON periods 22:00-06:00, and the probe before -> after (rows %d / %d) ===' % (lbl, len(V[0]), len(P[0])))
    for d in range(12, -1, -1):
        a = (NOW - dt.timedelta(days=d)).replace(hour=22, minute=0, second=0, microsecond=0); b = a + dt.timedelta(hours=8)
        if a > NOW: continue
        per = []; on = None
        if at(V, a.timestamp()) == 'on': on = a.timestamp()
        for t, s in zip(*V):
            if t < a.timestamp() or t > b.timestamp(): continue
            if s == 'on' and on is None: on = t
            elif s == 'off' and on is not None: per.append((on, t)); on = None
        if on is not None: per.append((on, min(b.timestamp(), NOW.timestamp())))
        txt = ', '.join('%s-%s (%s -> %s °C)' % (dt.datetime.fromtimestamp(x).strftime('%H:%M'), dt.datetime.fromtimestamp(y).strftime('%H:%M'), at(P, x - 60), at(P, y + 600)) for x, y in per)
        print('  night of %s: %s' % (a.strftime('%a %d %b'), txt if txt else 'no valve drive'))
