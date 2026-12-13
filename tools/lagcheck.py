# lagcheck.py - lagging review (method 15h): per clean night 00:00-04:00, cylinder loss COEFFICIENT
# k = cooling rate / (cylinder - control room), plus control room minus outside. Periods: A to 5 Dec 19:37,
# B to 10 Dec (room +3-4 K step, door shut), C from 10 Dec (loft/eaves/control-room lagging complete).
import sqlite3, datetime as dt, bisect
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
CR = 'control_room_esp32_control_room_'
def rows(e):
    return db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id "
                      "where m.entity_id=? and s.state not in ('unknown','unavailable') order by 1", (e,)).fetchall()
def mk(e):
    R = rows(e); return ([t for t, _ in R], [v for _, v in R])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(S, t):
    try: return float(at(S, t))
    except: return None
L, R = mk('sensor.dhw_07_045307_temperature'), mk('sensor.dhw_07_040975_temperature')
ROOM, OUT_ = mk('sensor.temp_rh_sensor_control_room_temperature'), mk('sensor.back_garden_outdoor_temp_sensor_temperature')
DOOR = mk('binary_sensor.sonoff_door_contact_control_room_contact')
CALLS = [mk('binary_sensor.' + CR + x) for x in ('opto_in3_hw_relay_left', 'opto_in4_hw_relay_right', 'opto_in5_cylinder_left_valve_drive',
         'opto_in6_cylinder_right_valve_drive', 'opto_in8_radiator_relay', 'boiler_burner_on')]
start = dt.datetime.fromtimestamp(min(L[0] or [0])).date() + dt.timedelta(days=1)
B5 = dt.datetime(2026, 12, 5, 19, 37).timestamp(); C10 = dt.datetime(2026, 12, 10, 17, 0).timestamp()
print('night      per  door  room   out  room-out |  left k(1/h)  right k(1/h) | left/right K/h')
res = {}
d = start
while d <= dt.date.today():
    a = dt.datetime.combine(d, dt.time(0, 0)).timestamp(); b = a + 4 * 3600
    if b > dt.datetime.now().timestamp(): break
    clean = all(at(S, t) != 'on' for S in CALLS for t in range(int(a), int(b) + 1, 60))
    door = any(at(DOOR, t) == 'on' for t in range(int(a) - 7200, int(b) + 1, 300))
    per = 'A' if a < B5 else ('B' if a < C10 else 'C')
    rm = [f(ROOM, t) for t in range(int(a), int(b) + 1, 600)]; ou = [f(OUT_, t) for t in range(int(a), int(b) + 1, 600)]
    rm = [x for x in rm if x is not None]; ou = [x for x in ou if x is not None]
    room = sum(rm) / len(rm) if rm else None; out = sum(ou) / len(ou) if ou else None
    ks = []
    for S in (L, R):
        t0, t1 = f(S, a), f(S, b)
        if None in (t0, t1, room) or not clean: ks.append((None, None)); continue
        rate = (t0 - t1) / 4; ks.append((rate / ((t0 + t1) / 2 - room), rate))
    print('%s  %s   %s  %5s %5s  %6s  |  %12s  %12s | %s' % (d, per, 'OPEN' if door else 'shut', '%.1f' % room if room else '-', '%.1f' % out if out is not None else '-',
          '%.1f' % (room - out) if room and out is not None else '-', '%.4f' % ks[0][0] if ks[0][0] else ('calls' if not clean else '-'),
          '%.4f' % ks[1][0] if ks[1][0] else ('calls' if not clean else '-'), ' / '.join('%.2f' % k[1] if k[1] else '-' for k in ks)))
    if clean and not door:
        for i, k in enumerate(ks):
            if k[0]: res.setdefault((per, i), []).append(k[0])
    d += dt.timedelta(days=1)
print('\nmean loss coefficient, clean + door-shut nights (lower = better insulated):')
for per in 'ABC':
    for i, nm in ((0, 'left'), (1, 'right')):
        v = res.get((per, i), [])
        print('  period %s %-5s %s' % (per, nm, 'n=%d mean %.4f /h' % (len(v), sum(v) / len(v)) if v else 'no clean nights'))
