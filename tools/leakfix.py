# leakfix.py - read-only. CORRECTED nightly loss: temperature-correct each 03:45 pressure, take the DIFFERENCE, then scale the
# difference to the 1.2 bar basis (the earlier mon14/test0 scripts wrongly scaled the absolute pressure, which flattens everything).
import sqlite3, datetime as dt, bisect, json
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
CR = 'control_room_esp32_control_room_'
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
def avg(S, t, w=900):
    v = [f(S, x) for x in range(int(t - w), int(t + w) + 1, 60)]; v = [x for x in v if x is not None]
    return sum(v) / len(v) if v else None
P, RET = mk('sensor.' + CR + 'boiler_system_pressure'), mk('sensor.' + CR + 'boiler_return_temperature')
MR, MF = mk('sensor.understairs_ufh_manifold_return_temperature'), mk('sensor.understairs_ufh_manifold_flow_temperature')
OUT = mk('sensor.back_garden_outdoor_temp_sensor_temperature'); BU = mk('binary_sensor.' + CR + 'boiler_burner_on')
NS = mk('sensor.heating_leak_rate_norm')
today = dt.datetime.now().replace(hour=3, minute=45, second=0, microsecond=0)
notes = {'09': 'TOP-UP (excluded)', '12': 'sealed valves Sat 10:15-16:44', '13': 'TEST 0: UFH off Fri 22:41-Sun 03:50', '14': 'VENT CAPS night 1 (shut from 10:19 Sun)'}
rows = []
for back in range(9, -1, -1):
    t = (today - dt.timedelta(days=back)).timestamp()
    p, r = avg(P, t), avg(RET, t)
    lp = (avg(MR, t) + avg(MF, t)) / 2 if avg(MR, t) is not None and avg(MF, t) is not None else None
    if p is not None and r is not None: rows.append((t, p, r, p + 0.0027 * (26 - r), lp))
print('== Corrected leak nights (03:45). Weather + heating hours first.')
print('   %-7s %6s %6s %6s | %6s %5s %6s %6s | %7s %6s %7s %7s | %s' % ('to', 'out av', 'out mn', 'burn h', 'p raw', 'ret', 'p corr', 'loops', 'loss', 'exp', 'resid', 'sensor', 'note'))
for (t0, p0, r0, c0, l0), (t1, p1, r1, c1, l1) in zip(rows, rows[1:]):
    if t1 - t0 > 90000: continue
    k = ((2.213) / ((c0 + c1) / 2 + 1.013)) ** 2
    loss = (c0 - c1) * k
    bh = sum(1 for t in range(int(t0), int(t1), 60) if at(BU, t) == 'on') / 60
    om = [f(OUT, t) for t in range(int(t0), int(t1), 1800)]; om = [x for x in om if x is not None]
    sv = [v for ts, v in zip(*NS) if t1 - 3 * 3600 <= ts <= t1 + 8 * 3600]
    d = dt.datetime.fromtimestamp(t1)
    print('   %-7s %6.1f %6.1f %6.1f | %6.3f %5.1f %6.3f %6s | %7.3f %6.3f %+7.3f %7s | %s' % (d.strftime('%a %d'), sum(om) / len(om) if om else 0, min(om) if om else 0, bh,
          p1, r1, c1, '%.1f' % l1 if l1 is not None else '-', loss, 0.006 + 0.0048 * bh, loss - (0.006 + 0.0048 * bh), sv[-1] if sv else '-', notes.get(d.strftime('%d'), '')))
# Test 0 recomputed with the loop correction (loops vs boiler return)
sat = [x for x in rows if dt.datetime.fromtimestamp(x[0]).strftime('%d') == '12']; sun = [x for x in rows if dt.datetime.fromtimestamp(x[0]).strftime('%d') == '13']
if sat and sun and sat[0][4] is not None and sun[0][4] is not None:
    (t0, p0, r0, c0, l0), (t1, p1, r1, c1, l1) = sat[0], sun[0]
    k = ((2.213) / ((c0 + c1) / 2 + 1.013)) ** 2
    raw = (c0 - c1) * k; extra = (l1 - r1) - (l0 - r0)
    print('\n== TEST 0 RECOMPUTED (Sat 03:45 -> Sun 03:45): raw %.3f; loops vs boiler return changed %+.1f K -> loop-corrected %.3f (40 %% of the water)' % (raw, extra, raw - 0.0027 * 0.4 * extra * k))
print('\nexp = 0.006 + 0.0048 x burner h (weak 4-night fit, made with the SENSOR figures). sensor = heating_leak_rate_norm reported that morning.')
