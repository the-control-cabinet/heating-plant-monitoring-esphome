# f26b.py - read-only. F26 sizing: radiator relay-ON minutes (7 days) split by WHY the relay was on:
#   'real' = at least one zone below setpoint and demanding; 'F26 only' = every demanding zone at/above setpoint.
# F26-only minutes split by how far above setpoint (<=0.5 K = TRV vs zone sensor offset; > 1.5 K = setpoint just dropped (setback)).
# Also zones 01 / 05: what their climate entities report (no demand seen in 7 days).
import sqlite3, datetime as dt, bisect, json, re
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
T = dt.datetime.now().timestamp(); A = T - 7 * 86400
RAD = mk('binary_sensor.bdr_13_258561_active'); IN5 = mk('binary_sensor.control_room_esp32_control_room_opto_in5_cylinder_left_valve_drive')
Z = {}
for e in ALL:
    m = re.match(r'^sensor\..*01_064696_([0-9a-f]{2})_heat_demand$', e)
    if m:
        k = m.group(1); ce = next((c for c in ('climate.01_064696_' + k, 'climate.rad_01_064696_' + k) if c in ALL), None)
        Z[k] = (mk(e), mka(ce, 'current_temperature') if ce else ([], []), mka(ce, 'temperature') if ce else ([], []), ce)
cnt = {'relay on': 0, 'left cylinder reheat (IN5)': 0, 'real (a zone below setpoint)': 0, 'F26 only, <=0.5 K over': 0, 'F26 only, 0.5-1.5 K': 0, 'F26 only, >1.5 K (setback lag)': 0, 'no zone demanding': 0}
who = {}
for t in range(int(A), int(T), 60):
    if at(RAD, t) != 'on': continue
    cnt['relay on'] += 1
    if at(IN5, t) == 'on': cnt['left cylinder reheat (IN5)'] += 1; continue
    dem = []
    for k, (D, CT, SP, _) in Z.items():
        d, ct, sp = f(D, t), f(CT, t), f(SP, t)
        if d and ct is not None and sp is not None: dem.append((k, ct - sp))
    if not dem: cnt['no zone demanding'] += 1; continue
    if any(x < 0 for _, x in dem): cnt['real (a zone below setpoint)'] += 1; continue
    mx = min(x for _, x in dem)
    cnt['F26 only, <=0.5 K over' if mx <= 0.5 else 'F26 only, 0.5-1.5 K' if mx <= 1.5 else 'F26 only, >1.5 K (setback lag)'] += 1
    for k, _ in dem: who[k] = who.get(k, 0) + 1
print('== Radiator relay ON minutes, last 7 days (left-cylinder reheats also switch this relay)')
for k, v in cnt.items(): print('   %-34s %5d min  (%.0f/day)' % (k, v, v / 7))
print('   zones demanding in F26-only minutes:', dict(sorted(who.items(), key=lambda x: -x[1])))
print('\n== Zones 01 / 05 now')
for k in ('01', '05'):
    ce = Z.get(k, (None, None, None, None))[3]
    st = db.execute("select s.state, a.shared_attrs from states s join states_meta m on s.metadata_id=m.metadata_id left join state_attributes a on s.attributes_id=a.attributes_id where m.entity_id=? order by s.last_updated_ts desc limit 1", (ce,)).fetchone() if ce else None
    at_ = json.loads(st[1]) if st and st[1] else {}
    print('   %s %s state=%s current=%s setpoint=%s keys=%s' % (k, ce, st[0] if st else '-', at_.get('current_temperature'), at_.get('temperature'), sorted(at_)[:14]))
    print('      related entities:', [e for e in ALL if '01_064696_' + k in e])
