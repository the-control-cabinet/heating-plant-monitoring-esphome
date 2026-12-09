# sweep8.py - sweep of the other running checks (read-only): tundish discharges, mains water at night,
# Hall sensor sanity in block 2, condensing share, burns per day. Entities found by name pattern.
import sqlite3, json, datetime as dt, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
NOW = dt.datetime.now(); T0 = (NOW - dt.timedelta(days=12)).timestamp()
def ids(like): return [e for (e,) in db.execute("select entity_id from states_meta where entity_id like ? order by 1", (like,))]
def ser(e, t0=T0):
    r = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, t0)) if s not in (None, 'unknown', 'unavailable')]
    return ([t for t, _ in r], [s for _, s in r])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
fmt = lambda t: dt.datetime.fromtimestamp(t).strftime('%a %d %H:%M')

print('=== 1) Tundish discharges (binary sensors with "tundish" in the name), last 12 days ===')
for e in [x for x in ids('binary_sensor.%tundish%')]:
    S = ser(e); on = [t for t, s in zip(*S) if s == 'on']
    print('  %s: %d discharge(s)%s' % (e.split('.')[1], len(on), (': ' + ', '.join(fmt(t) for t in on[-12:])) if on else ''))

print('\n=== 2) Mains water overnight 01:00-05:00 (any sensor with water + flow in the name) ===')
for e in [x for x in ids('sensor.%water%flow%') if 'health' not in x][:4]:
    S = ser(e); line = []
    for d in range(10, -1, -1):
        day = (NOW - dt.timedelta(days=d)).replace(hour=1, minute=0, second=0, microsecond=0)
        a, b = day.timestamp(), day.replace(hour=5).timestamp()
        v = [f(s) for t, s in zip(*S) if a <= t <= b and f(s) is not None]
        if v: line.append('%s max %.2f' % (day.strftime('%d'), max(v)))
    print('  %s: %s' % (e.split('.')[1], ' | '.join(line) if line else 'no data'))

print('\n=== 3) Hall sensor in block 2 (is it live?) ===')
rows = db.execute("select s.last_updated_ts, sa.shared_attrs from states s join states_meta m on s.metadata_id=m.metadata_id left join state_attributes sa on s.attributes_id=sa.attributes_id where m.entity_id='climate.rf_hall' and s.last_updated_ts>=? order by 1", ((NOW - dt.timedelta(hours=40)).timestamp(),)).fetchall()
pts = []
for t, a in rows:
    try: pts.append((t, json.loads(a).get('current_temperature')))
    except Exception: pass
pts = [(t, v) for t, v in pts if v is not None]
last = None
for t, v in pts:
    if v != last: print('  %s  %.1f °C' % (fmt(t), v)); last = v
print('  updates in 40 h: %d, distinct values: %d' % (len(pts), len(set(v for _, v in pts))))

print('\n=== 4) Boiler by day: burns, firing h, condensing share (return < 55 °C while firing), median burn ===')
BU = ser('binary_sensor.control_room_esp32_control_room_boiler_burner_on'); R = ser('sensor.control_room_esp32_control_room_boiler_return_temperature')
for d in range(6, -1, -1):
    day = (NOW - dt.timedelta(days=d)).replace(hour=0, minute=0, second=0, microsecond=0); a = day.timestamp(); b = a + 86400
    burns = []; on = None
    for t, s in zip(*BU):
        if t < a or t > b: continue
        if s == 'on' and on is None: on = t
        elif s == 'off' and on is not None: burns.append((on, t)); on = None
    fm = cm = 0
    for s0, s1 in burns:
        t = s0
        while t < s1:
            fm += 1; r = f(at(R, t))
            if r is not None and r < 55: cm += 1
            t += 60
    dur = [(y - x) / 60 for x, y in burns]
    if dur: print('  %s  burns %2d  firing %4.1f h  condensing %3.0f %%  median burn %4.1f min  under 3 min %d' % (day.strftime('%a %d'), len(dur), sum(dur) / 60, 100 * cm / fm if fm else 0, st.median(dur), sum(x < 3 for x in dur)))
