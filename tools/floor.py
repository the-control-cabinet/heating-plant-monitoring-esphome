# floor.py - read-only. Right inlet overnight floor jumped to +0.45 vs expected (7-night avg -0.05). Nightly 02:00-05:00 view, last 8 nights.
import sqlite3, datetime as dt, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
CR = 'control_room_esp32_control_room_'
mid = dt.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
def hm(t): return dt.datetime.fromtimestamp(t).strftime('%H:%M')
def mk(e):
    R = db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id "
                   "where m.entity_id=? and s.state not in ('unknown','unavailable') order by 1", (e,)).fetchall()
    return ([t for t, _ in R], [v for _, v in R])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def vals(S, a, b):
    v = []
    for t, x in zip(*S):
        if a <= t <= b:
            try: v.append(float(x))
            except: pass
    return v
PL, PR = mk('sensor.' + CR + 'cylinder_left_inlet_pressure'), mk('sensor.' + CR + 'cylinder_right_inlet_pressure')
M, EX = mk('sensor.esp32_utility_room_mains_water_pressure_2'), mk('sensor.mains_pressure_expected_at_cylinders')
VL, VR = mk('sensor.cylinder_left_inlet_vs_expected'), mk('sensor.cylinder_right_inlet_vs_expected')
I5, I6 = mk('binary_sensor.' + CR + 'opto_in5_cylinder_left_valve_drive'), mk('binary_sensor.' + CR + 'opto_in6_cylinder_right_valve_drive')
OR = mk('sensor.' + CR + 'hot_water_cylinder_right_outlet_temperature')
print('night to | mains 02-05 min/med | expected | LEFT inlet min, vs-exp min | RIGHT inlet min, vs-exp min | right: last reheat end, then lowest inlet before 05:00 | right outlet 05:00')
for d in range(8, -1, -1):
    a, b = mid - d * 86400 + 2 * 3600, mid - d * 86400 + 5 * 3600
    m = vals(M, a, b); e = vals(EX, a, b); l = vals(PL, a, b); r = vals(PR, a, b); vl = vals(VL, a, b); vr = vals(VR, a, b)
    ends = [t for t, v in zip(*I6) if v == 'off' and b - 86400 * 0.5 <= t <= b]
    le = ends[-1] if ends else None
    after = vals(PR, le, b) if le else []
    def g(x, fn): return '%.2f' % fn(x) if x else '  - '
    print('%s   | %s / %s | %s | %s, %s | %s, %s | %s, then min %s | %s' % (dt.datetime.fromtimestamp(b).strftime('%a %d'), g(m, min), g(m, st.median), g(e, st.median),
          g(l, min), g(vl, min), g(r, min), g(vr, min), hm(le) if le else 'none since 17:00', g(after, min), at(OR, b)))
