# now9.py (read-only): (1) when each UFH zone starts calling each morning (optimum start vs schedule), Dining alone?
# (2) Play room: how much it heats and whether it helps Dining; (3) flow 65 qualifying day (Thu 3 Dec): did rooms reach setpoint?
# (4) diagnostics review: restart counters, control-room disconnect counters, RAMSES log size
import sqlite3, json, datetime as dt, bisect, os, glob
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
NOW = dt.datetime.now()
def ids(like): return [e for (e,) in db.execute("select entity_id from states_meta where entity_id like ? order by 1", (like,))]
def ser(e, t0):
    r = []
    for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, t0)):
        try: r.append((t, float(s)))
        except (TypeError, ValueError): pass
    return ([t for t, _ in r], [v for _, v in r])
def attrs(e, t0):
    out = []
    for t, a in db.execute("select s.last_updated_ts, sa.shared_attrs from states s join states_meta m on s.metadata_id=m.metadata_id left join state_attributes sa on s.attributes_id=sa.attributes_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, t0)):
        try: j = json.loads(a); out.append((t, j.get('current_temperature'), j.get('temperature')))
        except Exception: pass
    return out
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
T7 = (NOW - dt.timedelta(days=9)).timestamp()
ZN = ['dining_room', 'kitchen', 'family_room', 'lounge', 'utility_room', 'hall']
Z = {z: ser('sensor.ufh_zone_demand_' + z, T7) for z in ZN}
print('=== 1) First call each morning (demand > 0 after 03:00) per UFH zone, and minutes Dining called ALONE before others ===')
print('day      ' + ''.join('%-13s' % z[:12] for z in ZN) + 'Dining alone')
for d in range(8, -1, -1):
    day = (NOW - dt.timedelta(days=d)).replace(hour=3, minute=0, second=0, microsecond=0)
    if day.replace(hour=9) > NOW: continue
    cells = []
    for z in ZN:
        first = None
        for t in range(int(day.timestamp()), int(day.replace(hour=10).timestamp()), 60):
            if (at(Z[z], t) or 0) > 0: first = t; break
        cells.append(dt.datetime.fromtimestamp(first).strftime('%H:%M') if first else '  -  ')
    alone = sum(1 for t in range(int(day.timestamp()), int(day.replace(hour=10).timestamp()), 60)
                if (at(Z['dining_room'], t) or 0) > 0 and not any((at(Z[z], t) or 0) > 0 for z in ZN if z != 'dining_room'))
    print('%s ' % day.strftime('%a %d') + ''.join('%-13s' % c for c in cells) + '%d min' % alone)

print('\n=== 2) Play room (radiator zone): heat demand hours per day and Dining 08:00 ===')
pd = [e for e in ids('sensor.%play_room%heat_demand%') + ids('sensor.%play_room%demand%')][:1]
pc = (ids('climate.%play_room%') or [None])[0]
dc = 'climate.dining_room'
DT = attrs(dc, T7); D = ([t for t, c, s in DT if c is not None], [c for t, c, s in DT if c is not None])
print('  play room demand entity: %s, climate: %s' % (pd[0] if pd else 'none found', pc))
if pd:
    P = ser(pd[0], T7)
    for d in range(8, 0, -1):
        day = (NOW - dt.timedelta(days=d)).replace(hour=0, minute=0, second=0, microsecond=0)
        h = sum(1 for t in range(int(day.timestamp()), int(day.timestamp()) + 86400, 300) if (at(P, t) or 0) > 0) / 12
        print('  %s  play room calling %.1f h   Dining 08:00 %s' % (day.strftime('%a %d'), h, at(D, day.replace(hour=8).timestamp())))

print('\n=== 3) Flow 65 qualifying day Thu 3 Dec (DD 12.1): each heated zone, hours at least 0.5 K below setpoint 06:00-22:00 ===')
a = dt.datetime(2026, 12, 3, 6).timestamp(); b = dt.datetime(2026, 12, 3, 22).timestamp()
for c in [e for e in ids('climate.%') if not e.startswith('climate.rf_')]:
    pts = attrs(c, a - 7200)
    if not pts: continue
    T = ([t for t, cu, s in pts if cu is not None], [cu for t, cu, s in pts if cu is not None]); S = ([t for t, cu, s in pts if s is not None], [s for t, cu, s in pts if s is not None])
    short = 0; worst = 0
    for t in range(int(a), int(b), 300):
        cu, s = at(T, t), at(S, t)
        if cu is not None and s is not None and s >= 15:
            g = s - cu
            if g >= 0.5: short += 1
            worst = max(worst, g)
    if S[0] and max(S[1]) >= 15: print('  %-28s short %.1f h, worst %.1f K below' % (c.split('.')[1], short / 12, worst))

print('\n=== 4) Diagnostics still on: have they caught anything in the last 7 days? ===')
T7b = (NOW - dt.timedelta(days=7)).timestamp()
for e in ids('input_number.esp_restarts_%'):
    S = ser(e, T7b); print('  %-40s now %s, change in 7 days %s' % (e.split('.')[1], S[1][-1] if S[1] else '?', (S[1][-1] - S[1][0]) if len(S[1]) > 1 else 0))
for e in [x for x in ids('sensor.control_room_esp32_control_room_%') if any(k in x for k in ('disconnect', 'loop', 'bssid', 'api_'))]:
    S = ser(e, T7b); print('  %-60s first %s, last %s' % (e.split('.')[1], S[1][0] if S[1] else '-', S[1][-1] if S[1] else '-'))
for p in glob.glob('/config/*.log') + glob.glob('/config/packet*.log*') + glob.glob('/config/ramses*'):
    try: print('  %-40s %.1f MB' % (p, os.path.getsize(p) / 1e6))
    except OSError: pass
