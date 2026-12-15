# playtrial.py - read-only. Play Room 18.5 C trial (from Tue 15 Dec): one row per day, before and during.
# Judged on DINING (the draught): 07:00 / 08:00 room temp, lowest 06:00-09:00, setpoint at 08:00, Dining UFH demand + gas;
# plus radiator relay minutes + radiators kWh, and the Play Room's own 07:00 / 17:00 temp vs setpoint. Run now and Mon 21.
import sqlite3, datetime as dt, bisect, json
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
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
DT, DS, DD = mk('sensor.ufh_zone_temperature_dining_room'), mk('sensor.ufh_zone_setpoint_dining_room'), mk('sensor.ufh_zone_demand_dining_room')
DG, RG = mk('sensor.gas_today_dining_room_estimate'), mk('sensor.gas_today_radiators_estimate')
RAD, OUT = mk('binary_sensor.bdr_13_258561_active'), mk('sensor.back_garden_outdoor_temp_sensor_temperature')
PT, PS = mka('climate.01_064696_0b', 'current_temperature'), mka('climate.01_064696_0b', 'temperature')
now = dt.datetime.now(); T = now.timestamp(); mid = now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
print('%-7s %5s | %5s %5s %5s %5s %5s %6s | %6s %6s | %11s %11s %5s' % ('day', 'out', 'D0700', 'D0800', 'Dmin', 'Dset', 'Ddem', 'Dgas', 'radmin', 'radkWh', 'P0700/set', 'P1700/set', 'P max'))
for b in range(14, -1, -1):
    a = mid - b * 86400; e = min(a + 86400, T)
    om = [f(OUT, t) for t in range(int(a), int(e), 1800)]; om = [x for x in om if x is not None]
    dm = [f(DT, t) for t in range(int(a + 6 * 3600), int(min(a + 9 * 3600, e)), 300)]; dm = [x for x in dm if x is not None]
    dd = [f(DD, t) for t in range(int(a), int(e), 600)]; dd = [x for x in dd if x is not None]
    rm = sum(1 for t in range(int(a), int(e), 60) if at(RAD, t) == 'on')
    ps = [f(PT, t) for t in range(int(a), int(e), 1800)]; ps = [x for x in ps if x is not None]
    g = lambda S, h: ('%.1f' % f(S, a + h * 3600)) if f(S, a + h * 3600) is not None and a + h * 3600 <= T else '-'
    print('%-7s %5s | %5s %5s %5s %5s %5s %6s | %6d %6s | %5s/%-5s %5s/%-5s %5s%s' % (dt.datetime.fromtimestamp(a).strftime('%a %d'),
          '%.1f' % (sum(om) / len(om)) if om else '-', g(DT, 7), g(DT, 8), '%.1f' % min(dm) if dm else '-', g(DS, 8),
          '%.0f' % (sum(dd) / len(dd)) if dd else '-', g(DG, 23.98), rm, g(RG, 23.98), g(PT, 7), g(PS, 7), g(PT, 17), g(PS, 17),
          '%.1f' % max(ps) if ps else '-', '   <- TRIAL' if a >= dt.datetime(2026, 12, 15).timestamp() else ''))
print('Dgas/radkWh exist from 13 Dec (gas split v7). Today\'s row is partial. Trial judged Mon 21 at like-for-like outside temps.')
