# fri18b.py - read-only. (1) which side fired the 05:02 floor-drift alert, and the floor history; (2) mains sensor night
# trend; (3) Play Room trial: same-time EVENING baselines (Dining 17-20h) for the last 14 evenings with outside temp.
import sqlite3, datetime as dt, bisect, json, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
now = dt.datetime.now(); T = now.timestamp(); mid = now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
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
print('== 1. INLET FLOOR sensors (state + attributes) and the 05:02 alert run')
for (e,) in db.execute("select entity_id from states_meta where entity_id like '%inlet%floor%' or entity_id like '%floor_trend%'"):
    r = db.execute("select s.state, a.shared_attrs, s.last_updated_ts from states s join states_meta m on s.metadata_id=m.metadata_id left join state_attributes a on s.attributes_id=a.attributes_id where m.entity_id=? order by s.last_updated_ts desc limit 1", (e,)).fetchone()
    if r:
        a = {k: v for k, v in json.loads(r[1] or '{}').items() if k not in ('friendly_name', 'icon', 'unit_of_measurement', 'device_class', 'state_class')}
        print('   %-55s %s (%s) %s' % (e, r[0], dt.datetime.fromtimestamp(r[2]).strftime('%a %H:%M'), str(a)[:300]))
for t, j in db.execute("select e.time_fired_ts, d.shared_data from events e join event_types y on e.event_type_id=y.event_type_id left join event_data d on e.data_id=d.data_id where y.event_type='automation_triggered' and e.time_fired_ts>? order by 1", (mid,)):
    d = json.loads(j or '{}')
    if 'floor' in d.get('entity_id', ''): print('   alert run %s: %s' % (dt.datetime.fromtimestamp(t).strftime('%H:%M'), d))
print('\n== 2. MAINS sensor night median 02:00-05:00, last 14 nights (creep check) + left/right vs expected at 05:00')
M = mk('sensor.esp32_utility_room_mains_water_pressure_2')
VL, VR = mk('sensor.cylinder_left_inlet_vs_expected'), mk('sensor.cylinder_right_inlet_vs_expected')
for d in range(13, -1, -1):
    a, b = mid - d * 86400 + 2 * 3600, mid - d * 86400 + 5 * 3600
    v = [float(x) for t, x in zip(*M) if a <= t <= b and x.replace('.', '', 1).replace('-', '', 1).isdigit()]
    print('   %s  mains median %s | left vs exp %s | right vs exp %s' % (dt.datetime.fromtimestamp(b).strftime('%a %d'), '%.3f' % st.median(v) if v else '-', at(VL, b), at(VR, b)))
print('\n== 3. PLAY ROOM: Dining at 17/18/19/20h each evening, outside mean 15-21h, minutes 0b called 15-21h (trial from Tue 15; Wed 16 void)')
DT, D0 = mk('sensor.ufh_zone_temperature_dining_room'), mk('sensor.01_064696_0b_heat_demand')
OUT = mk('sensor.back_garden_outdoor_temp_sensor_temperature')
for d in range(14, 0, -1):
    b0 = mid - d * 86400
    o = [f(OUT, t) for t in range(int(b0 + 15 * 3600), int(b0 + 21 * 3600), 1800)]; o = [x for x in o if x is not None]
    pc = sum(1 for t in range(int(b0 + 15 * 3600), int(b0 + 21 * 3600), 60) if (f(D0, t) or 0) > 0)
    tag = 'TRIAL' if d <= 3 else ''
    if d == 2: tag = 'VOID (service)'
    print('   %s  out %4.1f | Dining 17 %s 18 %s 19 %s 20 %s | 0b called %3d min %s' % (dt.datetime.fromtimestamp(b0).strftime('%a %d'), sum(o) / len(o) if o else 0,
          at(DT, b0 + 17 * 3600), at(DT, b0 + 18 * 3600), at(DT, b0 + 19 * 3600), at(DT, b0 + 20 * 3600), pc, tag))
