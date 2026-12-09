# wed9b.py - (1) is the pressure still falling fast after the top-up (de-aeration)? (2) mains water: the night MINIMUM
# (the proper leak check); (3) transducer zero vs manifold temperature, fitted for the v4.3 correction (read-only)
import sqlite3, datetime as dt, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
NOW = dt.datetime.now(); CR = 'control_room_esp32_control_room_'
def ser(e, t0):
    r = []
    for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, t0)):
        try: r.append((t, float(s)))
        except (TypeError, ValueError): pass
    return ([t for t, _ in r], [v for _, v in r])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
T3 = (NOW - dt.timedelta(days=3)).timestamp()
P = ser('sensor.' + CR + 'boiler_system_pressure', T3); R = ser('sensor.' + CR + 'boiler_return_temperature', T3)
print('=== 1) Corrected pressure through the last three nights (system cold/still 00:00-05:30) ===')
for d in (2, 1, 0):
    day = (NOW - dt.timedelta(days=d)).replace(hour=0, minute=0, second=0, microsecond=0)
    row = []
    for h in (0, 1, 2, 3, 4, 5):
        t = (day + dt.timedelta(hours=h)).timestamp()
        v = [p + 0.0027 * (26 - at(R, tt)) for tt, p in zip(*P) if t - 600 <= tt < t + 600 and at(R, tt) is not None]
        row.append('%02d:00 %.3f' % (h, st.median(v)) if v else '%02d:00   -  ' % h)
    print('  %s  %s' % (day.strftime('%a %d'), ' | '.join(row)))
print('  (top-up Tue 10:22; a fall of more than ~0.005 bar across one night = still de-aerating)')

print('\n=== 2) Mains water: lowest 30-min average flow 00:30-05:30 each night ===')
ent = [e for (e,) in db.execute("select entity_id from states_meta where entity_id like 'sensor.%mains_water_flow%' order by 1")]
for e in ent[:2]:
    S = ser(e, (NOW - dt.timedelta(days=12)).timestamp())
    unit = db.execute("select 1").fetchone()
    out = []
    for d in range(11, -1, -1):
        day = (NOW - dt.timedelta(days=d)).replace(hour=0, minute=30, second=0, microsecond=0)
        if day.replace(hour=5, minute=30) > NOW: continue
        best = None; t = day.timestamp()
        while t < day.replace(hour=5).timestamp():
            v = [at(S, tt) for tt in range(int(t), int(t + 1800), 60) if at(S, tt) is not None]
            if v:
                m = sum(v) / len(v); best = m if best is None else min(best, m)
            t += 600
        if best is not None: out.append('%s %.3f' % (day.strftime('%d'), best))
    print('  %s: %s' % (e.split('.')[1], ' | '.join(out) if out else 'no data'))
print('  (all near 0 = no hidden mains leak; a steady non-zero floor every night = water leaving somewhere)')

print('\n=== 3) Transducer zero vs manifold return temperature (handle shut, last 36 h), for v4.3 ===')
T36 = (NOW - dt.timedelta(hours=36)).timestamp()
TP = ser('sensor.understairs_ufh_manifold_pressure', T36); MR = ser('sensor.understairs_ufh_manifold_return_temperature', T36)
xs, ys = [], []
for t, v in zip(*TP):
    r = at(MR, t)
    if r is not None and abs(v) < 0.2: xs.append(r); ys.append(v)
if len(xs) > 20:
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    sxx = sum((x - mx) ** 2 for x in xs); b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx; a = my - b * mx
    res = [y - (a + b * x) for x, y in zip(xs, ys)]; sd = (sum(e * e for e in res) / (len(xs) - 2)) ** 0.5
    rr = 1 - sum(e * e for e in res) / sum((y - my) ** 2 for y in ys)
    print('  n=%d, return %.1f-%.1f °C: reading = %.4f %+.5f x (return - 0) bar  -> %.4f bar/K, zero at 25 °C %.4f' % (len(xs), min(xs), max(xs), a, b, b, a + 25 * b))
    print('  R² %.2f, scatter after correction ±%.4f bar (1 s.d.)' % (rr, sd))
else:
    print('  not enough points (%d)' % len(xs))
