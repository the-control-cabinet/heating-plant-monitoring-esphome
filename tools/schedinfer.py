# schedinfer.py - (1) the schedules as actually run: every setpoint change per UFH zone over the detailed history
# (~10 days), grouped by weekday; (2) steady-state 'can it keep up': hours when the setpoint had been unchanged for
# >= 6 h and the room was still > 1 K below it (from long-term hourly stats), by outside band. Read-only.
import sqlite3, datetime as dt
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
Z = ['dining_room', 'kitchen', 'family_room', 'lounge', 'hall', 'utility_room']
SKIP = {dt.date(2026, 11, 30), dt.date(2026, 12, 1), dt.date(2026, 12, 2), dt.date(2026, 12, 12), dt.date(2026, 12, 13)}
def rows(e):
    out = []; last = None
    for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id "
                           "where m.entity_id=? and s.state not in ('unknown','unavailable') order by 1", (e,)):
        try: v = float(s)
        except: continue
        if v != last: out.append((t, v)); last = v
    return out
print('== 1. Setpoint changes as run (time -> setpoint), by day')
for z in Z:
    R = rows('sensor.ufh_zone_setpoint_' + z); byday = {}
    for t, v in R:
        d = dt.datetime.fromtimestamp(t); byday.setdefault(d.strftime('%a %d'), []).append('%s %.1f' % (d.strftime('%H:%M'), v))
    print('\n' + z)
    for k in list(byday)[-9:]: print('  %s: %s' % (k, '  '.join(byday[k])))
meta = {sid: (i, u) for i, sid, u in db.execute("select id, statistic_id, unit_of_measurement from statistics_meta")}
def hourly(sid):
    if sid not in meta: return {}
    i, u = meta[sid]
    return {int(t): ((m - 32) * 5 / 9 if (u and 'F' in u) else m) for t, m in db.execute("select start_ts, mean from statistics where metadata_id=? and mean is not null", (i,))}
OH = hourly('sensor.back_garden_outdoor_temp_sensor_temperature')
OD = {}
for t, v in OH.items(): OD.setdefault(dt.datetime.fromtimestamp(t).date(), []).append(v)
OD = {k: sum(v) / len(v) for k, v in OD.items()}
band = lambda o: 0 if o < 5 else (1 if o < 9 else 2)
print('\n== 2. Steady-state shortfall: setpoint unchanged >= 6 h, room > 1 K below it (hours short / steady hours), by outside band')
print('zone          cold(<5)      mid(5-9)      mild(>=9)')
for z in Z:
    T, S = hourly('sensor.ufh_zone_temperature_' + z), hourly('sensor.ufh_zone_setpoint_' + z)
    c = [[0, 0] for _ in range(3)]
    for t in sorted(S):
        if all(S.get(t - h * 3600) == S[t] for h in range(1, 7)) and t in T:
            day = dt.datetime.fromtimestamp(t).date()
            if day in SKIP or day not in OD or S[t] <= 12.5: continue
            b = band(OD[day]); c[b][1] += 1; c[b][0] += (S[t] - T[t]) > 1
    print('%-12s ' % z + '  '.join('%3.0f%% of %4d' % (100 * x[0] / x[1], x[1]) if x[1] else '      -     ' for x in c))
print('(steady periods at a comfort setpoint only; recovery after a setback is excluded by the 6 h rule)')
