# pr2.py - read-only. (1) Play Room 0b: zone sensors found by regex (tue15b's LIKE pattern was one underscore short).
# (2) Air check restricted to real heating: pump on AND UFH zone valve (IN7) on for the last 20 min AND primary > 50 C.
import sqlite3, datetime as dt, bisect, statistics as st, re, json
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
ALL = [r[0] for r in db.execute("select entity_id from states_meta")]
def mk(e):
    R = db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.state not in ('unknown','unavailable') order by 1", (e,)).fetchall()
    return ([t for t, _ in R], [v for _, v in R])
def mka(e, key):
    R = db.execute("select s.last_updated_ts, a.shared_attrs from states s join states_meta m on s.metadata_id=m.metadata_id join state_attributes a on s.attributes_id=a.attributes_id where m.entity_id=? order by 1", (e,)).fetchall()
    o = ([], [])
    for t, j in R:
        v = json.loads(j).get(key)
        if v is not None: o[0].append(t); o[1].append(v)
    return o
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(S, t):
    try: return float(at(S, t))
    except: return None
now = dt.datetime.now(); T = now.timestamp(); mid = now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
RAD = mk('binary_sensor.bdr_13_258561_active')
dem = {}
for e in ALL:
    m = re.match(r'^sensor\..*01_064696_([0-9a-f]{2})_heat_demand$', e)
    if m: dem[m.group(1)] = mk(e)
print('== PLAY ROOM (0b) - radiator relay ON minutes; zones found:', sorted(dem))
for a in (mid - 86400, mid):
    tot = {k: 0.0 for k in dem}; mins = 0
    for t in range(int(a), int(min(a + 86400, T)), 60):
        if at(RAD, t) != 'on': continue
        mins += 1
        for k, S in dem.items(): tot[k] += f(S, t) or 0
    s = sum(tot.values()) or 1
    print('   %s relay on %d min | demand share: %s' % (dt.datetime.fromtimestamp(a).strftime('%a %d'), mins, ', '.join('%s %.0f%%' % (k, 100 * v / s) for k, v in sorted(tot.items(), key=lambda x: -x[1]) if v)))
ce = next((e for e in ('climate.01_064696_0b', 'climate.rad_01_064696_0b') if e in ALL), None)
if ce and '0b' in dem:
    CT, SP, D = mka(ce, 'current_temperature'), mka(ce, 'temperature'), dem['0b']
    print('   0b (%s) hourly  room / setpoint / demand / radiator relay:' % ce)
    for h in range(int(mid - 12 * 3600), int(T), 3600):
        print('     %s  %s / %s / %s / %s' % (dt.datetime.fromtimestamp(h).strftime('%a %H:%M'), at(CT, h), at(SP, h), at(D, h), at(RAD, h)))
print('\n== AIR CHECK - pump on + UFH valve (IN7) on for 20 min + primary > 50 C (real heating only)')
CR = 'control_room_esp32_control_room_'
PU, IN7 = mk('binary_sensor.understairs_ufh_pump_running'), mk('binary_sensor.' + CR + 'opto_in7_ufh_relay')
PR = mk('sensor.understairs_ufh_primary_flow_temperature')
MF, MR = mk('sensor.understairs_ufh_manifold_flow_temperature'), mk('sensor.understairs_ufh_manifold_return_temperature')
Z = [mk('sensor.ufh_zone_demand_' + z) for z in ('kitchen', 'lounge', 'dining_room', 'hall', 'family_room', 'utility_room')]
for back in range(8, -1, -1):
    a = mid - back * 86400; b = min(a + 86400, T); g = {'1': [], '2-3': [], '4+': []}
    for t in range(int(a), int(b), 120):
        if any(at(PU, t - m * 60) != 'on' or at(IN7, t - m * 60) != 'on' for m in (0, 5, 10, 15, 20)): continue
        if (f(PR, t) or 0) < 50: continue
        fl, rt = f(MF, t), f(MR, t)
        if fl is None or rt is None: continue
        n = sum(1 for S in Z if (f(S, t) or 0) > 0)
        if n: g['1' if n == 1 else '2-3' if n <= 3 else '4+'].append((fl - rt, fl))
    print('   %s  ' % dt.datetime.fromtimestamp(a).strftime('%a %d') + '  '.join('%s: %s' % (k, ('%.1f K @%.0f C (%d min)' % (st.median([x for x, _ in v]), st.median([y for _, y in v]), 2 * len(v))) if v else '-') for k, v in g.items()))
