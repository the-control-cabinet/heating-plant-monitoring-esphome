# cooldown.py [start HH:MM day-offset] - test 0 cold day (downstairs Heating Off from Fri 22:41): per-zone cooldown.
# Fits (room - outside) = A * exp(-t / tau) on hourly points; tau = how long the room+floor take to lose 63 % of
# their lead over outside. Finds the downstairs zone climate entities itself (current_temperature attribute).
import sqlite3, datetime as dt, json, math, sys, bisect
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
now = dt.datetime.now()
A = (now - dt.timedelta(days=1 if now.hour >= 12 else 2)).replace(hour=22, minute=41, second=0, microsecond=0)   # Fri 22:41
B = min(now, A + dt.timedelta(hours=29, minutes=9))   # to Sun 03:50 (back to Auto)
WANT = ['dining', 'kitchen', 'family', 'lounge', 'hall', 'utility']
ents = [r[0] for r in db.execute("select entity_id from states_meta where entity_id like 'climate.%'")]
ents = [e for e in ents if any(w in e for w in WANT)]
print('window %s -> %s | zones found: %s' % (A.strftime('%a %H:%M'), B.strftime('%a %H:%M'), ', '.join(ents) or 'NONE'))
def series(e, attr=None):
    out = []
    for t, s, a in db.execute("select s.last_updated_ts, s.state, sa.shared_attrs from states s join states_meta m on s.metadata_id=m.metadata_id "
                              "left join state_attributes sa on s.attributes_id=sa.attributes_id where m.entity_id=? and s.last_updated_ts between ? and ? order by 1",
                              (e, A.timestamp() - 3600, B.timestamp())):
        try: out.append((t, float(json.loads(a)[attr]) if attr else float(s)))
        except: pass
    return out
OUT_T = series('sensor.back_garden_outdoor_temp_sensor_temperature')
def at(S, t):
    ts = [x for x, _ in S]; i = bisect.bisect_right(ts, t) - 1
    return S[i][1] if i >= 0 else None
print('outside: min %.1f max %.1f' % (min(v for _, v in OUT_T), max(v for _, v in OUT_T)) if OUT_T else 'NO outside data')
print('\nzone            start  end   drop  tau(h)  loss %/h of lead   (hourly: room)')
for e in ents:
    S = series(e, 'current_temperature')
    if len(S) < 5: print(e, 'too few points'); continue
    pts = []; t = A.timestamp() + 3600
    while t <= B.timestamp():
        r, o = at(S, t), at(OUT_T, t)
        if r is not None and o is not None and r - o > 1: pts.append(((t - A.timestamp()) / 3600, math.log(r - o), r))
        t += 3600
    if len(pts) < 4: print(e, 'too few points'); continue
    mx = sum(p[0] for p in pts) / len(pts); my = sum(p[1] for p in pts) / len(pts)
    sl = sum((p[0] - mx) * (p[1] - my) for p in pts) / sum((p[0] - mx) ** 2 for p in pts)
    tau = -1 / sl if sl < 0 else float('inf')
    print('%-15s %5.1f %5.1f %5.1f %7.0f %8.1f   %s' % (e.split('.')[1][:15], pts[0][2], pts[-1][2], pts[0][2] - pts[-1][2], tau, 100 * (1 - math.exp(sl)),
          ' '.join('%.1f' % p[2] for p in pts[::3])))
print('\n(longer tau = slower to cool and slower to reheat: optimum start lead time scales with it)')
