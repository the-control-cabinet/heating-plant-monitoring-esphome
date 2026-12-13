# heatloss3.py - per UFH zone from long-term hourly stats, using the UFH zone temperature + setpoint sensors for every
# zone (one consistent source): (1) work-per-degree index overall and by outside band; (2) 'can it keep up?':
# share of high-demand hours (demand >= 80 %) when the room was still > 0.5 K below setpoint, by band. Read-only.
import sqlite3, datetime as dt
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
SKIP = {dt.date(2026, 11, 30), dt.date(2026, 12, 1), dt.date(2026, 12, 2), dt.date(2026, 12, 12), dt.date(2026, 12, 13)}
Z = ['dining_room', 'kitchen', 'family_room', 'lounge', 'hall', 'utility_room']
meta = {sid: (i, u) for i, sid, u in db.execute("select id, statistic_id, unit_of_measurement from statistics_meta")}
def hourly(sid):
    if sid not in meta: return {}
    i, u = meta[sid]; out = {}
    for t, m in db.execute("select start_ts, mean from statistics where metadata_id=? and mean is not null", (i,)):
        out[int(t)] = (m - 32) * 5 / 9 if (u and 'F' in u) else m
    return out
def daily(H):
    d = {}
    for t, v in H.items(): d.setdefault(dt.datetime.fromtimestamp(t).date(), []).append(v)
    return {k: sum(v) / len(v) for k, v in d.items() if len(v) >= 20}
OH = hourly('sensor.back_garden_outdoor_temp_sensor_temperature'); OD = daily(OH)
band = lambda o: 0 if o < 5 else (1 if o < 9 else 2)
print('zone          days  index | cold(<5)  mid(5-9) mild(>=9) | high-demand hours short of setpoint: cold   mid   mild   (mean shortfall K)')
for z in Z:
    TH, SH, DH = hourly('sensor.ufh_zone_temperature_' + z), hourly('sensor.ufh_zone_setpoint_' + z), hourly('sensor.ufh_zone_demand_' + z)
    TD, DD = daily(TH), daily(DH)
    pts = [(TD[d] - OD[d], DD[d], OD[d]) for d in DD if d in TD and d in OD and d not in SKIP and TD[d] - OD[d] > 2]
    if len(pts) < 5: print('%-12s too few days (%d) temp=%s setpoint=%s demand=%s' % (z, len(pts), bool(TH), bool(SH), bool(DH))); continue
    k = lambda P: sum(x * y for x, y, _ in P) / sum(x * x for x, _, _ in P) if P else None
    B = [[p for p in pts if band(p[2]) == b] for b in range(3)]
    f = lambda v: ('%5.2f(%2d)' % (k(v), len(v))) if v else '    -    '
    sh = [[0, 0, 0.0] for _ in range(3)]
    for t, dmd in DH.items():
        day = dt.datetime.fromtimestamp(t).date()
        if day in SKIP or dmd < 80 or t not in TH or t not in SH or day not in OD: continue
        b = band(OD[day]); sh[b][0] += 1
        gap = SH[t] - TH[t]
        if gap > 0.5: sh[b][1] += 1; sh[b][2] += gap
    g = lambda x: ('%3.0f%%(%3d,%.1f)' % (100 * x[1] / x[0], x[0], x[2] / x[1] if x[1] else 0)) if x[0] else '      -      '
    print('%-12s %4d  %5.2f | %s %s %s | %s %s %s' % (z, len(pts), k(pts), f(B[0]), f(B[1]), f(B[2]), g(sh[0]), g(sh[1]), g(sh[2])))
print('\nshort-of-setpoint cells: % of hours at >= 80 % demand with the room > 0.5 K below setpoint (hours counted, mean shortfall K).')
print('High and rising in the cold = the floor cannot keep up (flow / sludge / emitter); low = the room reaches setpoint, it just needs the heat.')
