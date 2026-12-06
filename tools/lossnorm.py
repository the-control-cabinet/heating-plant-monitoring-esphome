# lossnorm.py - nightly pressure loss per hour of UFH relay / burner, before vs during the Hall test (read-only)
import sqlite3, datetime as dt
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
def ser(e, t0):
    return [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, t0)) if s is not None]
def hours_on(S, a, b):
    tot = 0.0; cur = None; last = None
    for t, s in S:
        if t > b: break
        if last is not None and last[1] == 'on':
            tot += max(0, min(t, b) - max(last[0], a))
        last = (t, s)
    if last and last[1] == 'on' and last[0] < b: tot += b - max(last[0], a)
    return tot / 3600
t0 = dt.datetime(2026, 11, 24).timestamp()
IN7 = ser('binary_sensor.control_room_esp32_control_room_opto_in7_ufh_relay', t0)
BU = ser('binary_sensor.control_room_esp32_control_room_boiler_burner_on', t0)
PU = ser('binary_sensor.understairs_ufh_pump_running', t0)
zones = {z: ser('sensor.ufh_zone_demand_' + z, t0) for z in ('kitchen', 'dining_room', 'family_room', 'lounge', 'hall', 'utility_room')}
def zmean(S, a, b):
    vals = []; t = a
    while t < b:
        v = None
        for tt, s in S:
            if tt > t: break
            v = s
        try: vals.append(float(v))
        except (TypeError, ValueError): pass
        t += 1800
    return sum(vals) / len(vals) if vals else None
iv = [('29 Nov 02:30 -> 30 Nov 02:30', (2026, 11, 29, 2, 30), (2026, 11, 30, 2, 30), 0.035, 'full UFH (baseline)'),
      ('2 Dec 03:45 -> 3 Dec 03:45', (2026, 12, 2, 3, 45), (2026, 12, 3, 3, 45), 0.044, 'full UFH (control night)'),
      ('3 Dec 03:45 -> 4 Dec 03:45', (2026, 12, 3, 3, 45), (2026, 12, 4, 3, 45), 0.027, 'Hall shut from ~10:00'),
      ('4 Dec 03:45 -> 5 Dec 03:45', (2026, 12, 4, 3, 45), (2026, 12, 5, 3, 45), 0.018, 'Hall shut all day')]
print('interval                       loss   UFH relay h  burner h  loss per UFH h  per burner h | zone mean demand % kit din fam lou hal utl | note')
for name, a, b, loss, note in iv:
    A, B = dt.datetime(*a).timestamp(), dt.datetime(*b).timestamp()
    u, bu = hours_on(IN7, A, B), hours_on(BU, A, B)
    z = ' '.join('%3.0f' % (zmean(S, A, B) or 0) for S in zones.values())
    print('%-30s %.3f  %6.1f       %6.1f    %.4f        %.4f  | %s | %s' % (name, loss, u, bu, loss / u if u else 0, loss / bu if bu else 0, z, note))
