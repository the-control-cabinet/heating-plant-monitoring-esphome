# trials9.py - check-in on the running trials (read-only):
# (1) boiler KPIs by day since 26 Nov: degree days, burns, starts/DD, median burn, condensing share of burn TIME (flow 65 + pump P1 + towel rail)
# (2) control room lagging recheck: control room - outdoor by day, and boiler return cool-down after burns
# (3) Dining weekday mornings vs its 19.5 °C setpoint (Dining/Play room trial)
import sqlite3, json, datetime as dt, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
NOW = dt.datetime.now(); T0 = dt.datetime(2026, 11, 26).timestamp(); CR = 'control_room_esp32_control_room_'
def ids(like): return [e for (e,) in db.execute("select entity_id from states_meta where entity_id like ? order by 1", (like,))]
def ser(e, t0=T0, num=True):
    r = []
    for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, t0)):
        if s in (None, 'unknown', 'unavailable'): continue
        if num:
            try: r.append((t, float(s)))
            except ValueError: pass
        else: r.append((t, s))
    return ([t for t, _ in r], [v for _, v in r])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
OUT = ser('sensor.back_garden_outdoor_temp_sensor_temperature'); BU = ser('binary_sensor.' + CR + 'boiler_burner_on', num=False)
R = ser('sensor.' + CR + 'boiler_return_temperature'); F = ser('sensor.' + CR + 'boiler_flow_temperature')
def mean_over(S, a, b, step=600):
    v = [at(S, t) for t in range(int(a), int(b), step) if at(S, t) is not None]
    return sum(v) / len(v) if v else None
print('=== 1) Boiler KPIs by day (exclude 30 Nov-2 Dec isolation test; 7-8 Dec Hall boost/blocks noted) ===')
print('day         out°C  DD    burns  starts/DD  median  <3min  firing h  condensing(time)  flow max')
for d in range((NOW - dt.datetime(2026, 11, 26)).days, 0, -1):
    day = (NOW - dt.timedelta(days=d)).replace(hour=0, minute=0, second=0, microsecond=0); a = day.timestamp(); b = a + 86400
    o = mean_over(OUT, a, b); dd = max(0.0, 15.5 - o) if o is not None else None
    burns = []; on = None
    for t, s in zip(*BU):
        if t < a or t > b: continue
        if s == 'on' and on is None: on = t
        elif s == 'off' and on is not None: burns.append((on, t)); on = None
    fm = cm = 0; fmax = 0
    for s0, s1 in burns:
        for t in range(int(s0), int(s1), 60):
            fm += 1; r = at(R, t); f = at(F, t)
            if r is not None and r < 55: cm += 1
            if f is not None and f < 95: fmax = max(fmax, f)
    dur = [(y - x) / 60 for x, y in burns]
    note = ' isolation' if dt.date(2026, 11, 30) <= day.date() <= dt.date(2026, 12, 2) else (' Hall boost' if day.date() == dt.date(2026, 12, 7) else '')
    if dur and o is not None:
        print('%s  %5.1f  %4.1f   %3d    %6s     %4.1f    %3d     %5.1f       %3.0f %%          %4.1f%s' % (day.strftime('%a %d %b'), o, dd, len(dur), '%.1f' % (len(dur) / dd) if dd and dd > 0.5 else '-', st.median(dur), sum(x < 3 for x in dur), sum(dur) / 60, 100 * cm / fm if fm else 0, fmax, note))

print('\n=== 2) Control room lagging (tube 29 Nov loft, control room 3 Dec ~14:50 / tape ~16:50) ===')
cand = [e for e in ids('sensor.%control_room%temperature%') if 'boiler' not in e and 'cylinder' not in e and 'dhw' not in e]
print('  room sensors found: ' + ', '.join(cand))
if cand:
    CT = ser(cand[0])
    for d in range((NOW - dt.datetime(2026, 11, 26)).days, 0, -1):
        day = (NOW - dt.timedelta(days=d)).replace(hour=0, minute=0, second=0, microsecond=0); a = day.timestamp(); b = a + 86400
        c, o = mean_over(CT, a, b), mean_over(OUT, a, b)
        if c is not None and o is not None: print('  %s  room %.1f  outside %.1f  difference %+.1f K' % (day.strftime('%a %d'), c, o, c - o))
print('  return cool-down 20 min after a burn ends (burner off throughout, K):')
for lbl, a, b in (('before 3 Dec 14:50', T0, dt.datetime(2026, 12, 3, 14, 50).timestamp()), ('after 3 Dec 16:50', dt.datetime(2026, 12, 3, 16, 50).timestamp(), NOW.timestamp())):
    drops = []; last_off = None
    for t, s in zip(*BU):
        if not (a <= t <= b): continue
        if s == 'off': last_off = t
        elif s == 'on' and last_off is not None and t - last_off >= 1200:
            r0, r1 = at(R, last_off + 60), at(R, last_off + 1260)
            if r0 is not None and r1 is not None: drops.append(r0 - r1)
            last_off = None
    if drops: print('    %s: median %.1f K over %d gaps' % (lbl, st.median(drops), len(drops)))

print('\n=== 3) Dining weekday mornings (setpoint 19.5 from 26 Nov) ===')
dc = ids('climate.%dining%')
print('  climate: ' + ', '.join(dc))
if dc:
    rows = db.execute("select s.last_updated_ts, sa.shared_attrs from states s join states_meta m on s.metadata_id=m.metadata_id left join state_attributes sa on s.attributes_id=sa.attributes_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (dc[0], T0)).fetchall()
    pts = []
    for t, a_ in rows:
        try:
            j = json.loads(a_); pts.append((t, j.get('current_temperature'), j.get('temperature')))
        except Exception: pass
    T = ([t for t, c, s in pts if c is not None], [c for t, c, s in pts if c is not None])
    for d in range((NOW - dt.datetime(2026, 11, 26)).days, -1, -1):
        day = (NOW - dt.timedelta(days=d)).replace(hour=0, minute=0, second=0, microsecond=0)
        if day.weekday() >= 5: continue
        vals = ['%s %s' % (h, at(T, day.replace(hour=int(h[:2]), minute=int(h[3:])).timestamp())) for h in ('06:30', '07:00', '07:30', '08:00')]
        if day.replace(hour=8) < NOW: print('  %s  %s' % (day.strftime('%a %d'), ' | '.join(vals)))
