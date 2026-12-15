# tue15.py - read-only morning review, Tue 15 Dec. Vent-cap night 2 + install checks + trials.
import sqlite3, datetime as dt, bisect, json, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
CR = 'control_room_esp32_control_room_'
def mk(e):
    R = db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id "
                   "where m.entity_id=? and s.state not in ('unknown','unavailable') order by 1", (e,)).fetchall()
    return ([t for t, _ in R], [v for _, v in R])
def attrs(e, t):
    R = db.execute("select a.shared_attrs from states s join states_meta m on s.metadata_id=m.metadata_id join state_attributes a "
                   "on s.attributes_id=a.attributes_id where m.entity_id=? and s.last_updated_ts<? order by s.last_updated_ts desc limit 1", (e, t)).fetchone()
    return json.loads(R[0]) if R else {}
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(S, t):
    try: return float(at(S, t))
    except: return None
def avg(S, t, w=900):
    v = [f(S, x) for x in range(int(t - w), int(t + w) + 1, 60)]; v = [x for x in v if x is not None]
    return sum(v) / len(v) if v else None
def hrs(S, a, b, val='on'): return sum(1 for t in range(int(a), int(b), 60) if at(S, t) == val) / 60
now = dt.datetime.now(); T = now.timestamp()
mid = now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
P, RET = mk('sensor.' + CR + 'boiler_system_pressure'), mk('sensor.' + CR + 'boiler_return_temperature')
OUT, BU = mk('sensor.back_garden_outdoor_temp_sensor_temperature'), mk('binary_sensor.' + CR + 'boiler_burner_on')
PU, IN7 = mk('binary_sensor.understairs_ufh_pump_running'), mk('binary_sensor.' + CR + 'opto_in7_ufh_relay')
NS = mk('sensor.heating_leak_rate_norm')

print('== 1. LEAK NIGHTS (03:45 -> 03:45). Weather + heating hours FIRST. exp = 0.003 + 0.0072 x UFH pump h')
notes = {'09': 'TOP-UP (excluded)', '12': 'sealed valves Sat', '13': 'TEST 0 UFH off', '14': 'VENT CAPS n1 (shut 10:19 Sun)', '15': 'VENT CAPS n2 (shut all night)'}
d0 = now.replace(hour=3, minute=45, second=0, microsecond=0)
rows = []
for back in range(9, -1, -1):
    t = (d0 - dt.timedelta(days=back)).timestamp(); p, r = avg(P, t), avg(RET, t)
    if p is not None and r is not None: rows.append((t, p, r, p + 0.0027 * (26 - r)))
print('   %-7s %6s %6s %6s %6s | %6s %5s %6s | %7s %6s %7s %7s | %s' % ('to', 'out av', 'out mn', 'burn h', 'pump h', 'p raw', 'ret', 'p corr', 'loss', 'exp', 'resid', 'sensor', 'note'))
for (t0, p0, r0, c0), (t1, p1, r1, c1) in zip(rows, rows[1:]):
    if t1 - t0 > 90000: continue
    loss = (c0 - c1) * (2.213 / ((c0 + c1) / 2 + 1.013)) ** 2
    bh, ph = hrs(BU, t0, t1), hrs(PU, t0, t1); ex = 0.003 + 0.0072 * ph
    om = [f(OUT, t) for t in range(int(t0), int(t1), 1800)]; om = [x for x in om if x is not None]
    sv = [v for ts, v in zip(*NS) if t1 - 3 * 3600 <= ts <= t1 + 8 * 3600]; d = dt.datetime.fromtimestamp(t1)
    print('   %-7s %6.1f %6.1f %6.1f %6.1f | %6.3f %5.1f %6.3f | %7.3f %6.3f %+7.3f %7s | %s' % (d.strftime('%a %d'), sum(om) / len(om) if om else 0,
          min(om) if om else 0, bh, ph, p1, r1, c1, loss, ex, loss - ex, sv[-1] if sv else '-', notes.get(d.strftime('%d'), '')))
if rows: print('   TODAY 03:45 corrected %.3f bar -> %s' % (rows[-1][3], 'TOP UP TO 1.2 TODAY (< 0.8)' if rows[-1][3] < 0.8 else 'no top-up today (>= 0.8); top up Wed with the caps reopening'))
print('   now: raw %s bar at return %s C' % (at(P, T), at(RET, T)))

print('\n== 2. RIGHT HW RELAY (13:036609) since 18:00 yesterday vs IN6 valve drive + right outlet')
for e in ('binary_sensor.bdr_13_036609_active', 'binary_sensor.' + CR + 'opto_in6_cylinder_right_valve_drive', 'binary_sensor.bdr_13_073145_active', 'binary_sensor.' + CR + 'opto_in5_cylinder_left_valve_drive'):
    S = mk(e); ch = [(dt.datetime.fromtimestamp(t).strftime('%a %H:%M'), v) for t, v in zip(*S) if t > mid - 6 * 3600]
    print('   %-58s %s' % (e.split('.')[1].replace(CR, ''), ch[-12:] if ch else 'NO CHANGES (last %s)' % (S[1][-1] if S[1] else '-')))
RO = mk('sensor.' + CR + 'hot_water_cylinder_right_outlet_temperature')
print('   right outlet 05:30/06:30/07:30/now: %s' % ([at(RO, mid + h * 3600) for h in (5.5, 6.5, 7.5)] + [at(RO, T)]))

print('\n== 3. INSTALL CHECKS (new packages, morning after)')
d = attrs('sensor.boiler_burns_today_detail', T); print('   burns today %s | classes %s' % (at(mk('sensor.boiler_burns_today_detail'), T), d.get('classes')))
y = attrs('sensor.boiler_burns_today_detail', mid - 1); print('   YESTERDAY closed: day %s classes %s' % (y.get('day'), y.get('classes')))
for e in ('sensor.boiler_short_burns_today', 'sensor.ufh_alone_burns_today', 'sensor.boiler_average_burn_today', 'sensor.ufh_primary_change_30_min',
          'binary_sensor.fdd_f24_mixing_valve_not_mixing', 'binary_sensor.fdd_f25_ufh_zone_valve_passing', 'binary_sensor.plant_data_quality_issue',
          'sensor.heating_leak_expected', 'sensor.heating_leak_residual', 'sensor.ufh_pump_running_24h'):
    S = mk(e); print('   %-50s %s' % (e, at(S, T)))
print('   DQ issues now: %s' % attrs('binary_sensor.plant_data_quality_issue', T + 1).get('issues'))
DQ = mk('binary_sensor.plant_data_quality_issue'); print('   DQ changes since 23:00: %s' % [(dt.datetime.fromtimestamp(t).strftime('%H:%M'), v) for t, v in zip(*DQ) if t > mid - 3600])
F25 = mk('sensor.ufh_primary_change_30_min'); v = [float(x) for t, x in zip(*F25) if t > T - 86400]
print('   F25 input last 24h: n=%d min %.2f max %.2f' % (len(v), min(v), max(v)) if v else '   F25 input: NO DATA')

print('\n== 4. GAS SPLIT - YESTERDAY FULL DAY (value at 23:59)')
G = {}
for k in ('actual', 'ufh_estimate', 'radiators_estimate', 'hot_water_estimate', 'kitchen_estimate', 'lounge_estimate', 'dining_room_estimate', 'hall_estimate', 'family_room_estimate', 'utility_room_estimate'):
    G[k] = f(mk('sensor.gas_today_' + k), mid - 60)
print('   ', {k: G[k] for k in G})
try:
    print('   circuits %.1f vs meter %.1f kWh' % (G['ufh_estimate'] + G['radiators_estimate'] + G['hot_water_estimate'], G['actual']))
    z = {k.replace('_estimate', ''): G[k] for k in G if k not in ('actual', 'ufh_estimate', 'radiators_estimate', 'hot_water_estimate') and G[k] is not None}
    tz = sum(z.values()); print('   UFH zones share: ' + ', '.join('%s %.0f%%' % (k, 100 * v / tz) for k, v in sorted(z.items(), key=lambda x: -x[1])) + ' (sum %.1f vs UFH %.1f)' % (tz, G['ufh_estimate']))
except Exception as e: print('   split calc failed:', e)
print('   radiator zones yesterday:', attrs('sensor.gas_today_radiator_zones', mid - 60))

print('\n== 5. AIR CHECK - manifold flow minus return while pumping, by UFH zones calling (gap widening at same zones = air)')
MF, MR = mk('sensor.understairs_ufh_manifold_flow_temperature'), mk('sensor.understairs_ufh_manifold_return_temperature')
Z = [mk('sensor.ufh_zone_demand_' + z) for z in ('kitchen', 'lounge', 'dining_room', 'hall', 'family_room', 'utility_room')]
for back in range(7, -1, -1):
    a = mid - back * 86400; b = min(a + 86400, T); g = {'1': [], '2-3': [], '4+': []}
    for t in range(int(a), int(b), 120):
        if at(PU, t) != 'on': continue
        fl, rt = f(MF, t), f(MR, t)
        if fl is None or rt is None or fl < 30: continue
        n = sum(1 for S in Z if (f(S, t) or 0) > 0)
        if n: g['1' if n == 1 else '2-3' if n <= 3 else '4+'].append(fl - rt)
    print('   %s  ' % dt.datetime.fromtimestamp(a).strftime('%a %d') + '  '.join('%s zones: %s' % (k, ('%.1f K (%d min)' % (st.median(v), 2 * len(v))) if v else '-') for k, v in g.items()))
TH = mk('binary_sensor.understairs_ufh_manifold_flow_too_hot'); print('   F22 too-hot entity states seen (7 d):', sorted(set(v for t, v in zip(*TH) if t > T - 7 * 86400))[:6])
EV = mk('sensor.ufh_manifold_too_hot_events_today'); print('   F22 events per day (max):', [(dt.datetime.fromtimestamp(mid - b * 86400).strftime('%d'), max([float(x) for t, x in zip(*EV) if mid - b * 86400 <= t < mid - b * 86400 + 86400] or [-1])) for b in range(7, -1, -1)])

print('\n== 6. CYLINDER INLET PEAKS (daily max bar; right limit ~4.1)')
for side in ('right', 'left'):
    S = mk('sensor.' + CR + 'cylinder_%s_inlet_pressure' % side); out = []
    for b in range(9, -1, -1):
        a = mid - b * 86400; v = [float(x) for t, x in zip(*S) if a <= t < a + 86400]
        out.append('%s %.2f' % (dt.datetime.fromtimestamp(a).strftime('%d'), max(v)) if v else '-')
    print('   %-5s %s' % (side, '  '.join(out)))

print('\n== 7. WATER METER (TUF) - daily litres + long-draw ratio since the v2.1 flash (factor refit stays due early Jan)')
U, RA = mk('sensor.utility_room_esp32_utility_room_mains_water_used'), mk('sensor.water_meter_ratio_long_draws')
for b in range(9, -1, -1):
    a = mid - b * 86400; r = [x for t, x in zip(*RA) if a <= t < a + 86400]
    u0, u1 = f(U, a), f(U, min(a + 86400, T))
    print('   %s used %s  long-draw ratio %s' % (dt.datetime.fromtimestamp(a).strftime('%a %d'), ('%.0f' % (u1 - u0)) if u0 is not None and u1 is not None else '-', r[-3:] if r else '-'))
print('   (meter "used" units as reported; a negative/huge value = counter reset that day)')
