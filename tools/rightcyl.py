# rightcyl.py - right cylinder: do bottom-probe drops line up with tundish discharge / inlet pressure events? (read-only, 4 nights)
import sqlite3, time, datetime as dt, bisect
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
def ser(e, t0, t1):
    r = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts between ? and ? order by 1", (e, t0, t1)) if s not in (None, 'unknown', 'unavailable')]
    return ([t for t, _ in r], [s for _, s in r])
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
tun = [r[0] for r in db.execute("select entity_id from states_meta where entity_id like 'binary_sensor.%tundish%' order by 1")]
inl = [r[0] for r in db.execute("select entity_id from states_meta where entity_id like 'sensor.%' and entity_id like '%inlet%pressure%' order by 1")]
print('tundish sensors:', ', '.join(tun)); print('inlet pressure sensors:', ', '.join(inl))
for n in range(4):
    a = dt.datetime(2026, 12, 2 + n, 21, 0).timestamp(); b = a + 10 * 3600
    print('\n=== night %s 21:00-07:00 ===' % time.strftime('%a %d', time.localtime(a)))
    for lbl, probe in (('L', 'sensor.dhw_07_045307_temperature'), ('R', 'sensor.dhw_07_040975_temperature')):
        P = [(t, f(s)) for t, s in zip(*ser(probe, a, b)) if f(s) is not None]
        steps = [(t1, v0 - v1) for (t0, v0), (t1, v1) in zip(P, P[1:]) if v0 - v1 >= 0.4]
        print('   %s bottom: %s -> %s; drops >= 0.4 K: %s' % (lbl, P[0][1] if P else '-', P[-1][1] if P else '-', ', '.join('%s (-%.1f)' % (time.strftime('%H:%M', time.localtime(t)), d) for t, d in steps[:10]) or 'none'))
    for e in tun:
        S = ser(e, a, b); ev = [time.strftime('%H:%M', time.localtime(t)) + ' ' + s for t, s in zip(*S)]
        if ev: print('   %s: %s' % (e.replace('binary_sensor.', ''), ', '.join(ev[:12])))
    for e in inl:
        S = [(t, f(s)) for t, s in zip(*ser(e, a, b)) if f(s) is not None]
        if S:
            v = [x for _, x in S]
            print('   %s: start %.2f  min %.2f  max %.2f  end %.2f bar' % (e.replace('sensor.', '')[-40:], v[0], min(v), max(v), v[-1]))
