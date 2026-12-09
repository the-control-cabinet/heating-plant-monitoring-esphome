# hallcurve.py - the Hall through the boost day: how fast the floor heats the room, and how slowly it lets go (read-only)
import sqlite3, json, datetime as dt, bisect
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
D = dt.datetime(2026, 12, 7); A = D.replace(hour=5).timestamp(); NOW = dt.datetime.now().timestamp()
def ser(e):
    r = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, A - 3600)) if s not in (None, 'unknown', 'unavailable')]
    return ([t for t, _ in r], [s for _, s in r])
def attrs(e):
    out = []
    for t, a in db.execute("select s.last_updated_ts, sa.shared_attrs from states s join states_meta m on s.metadata_id=m.metadata_id left join state_attributes sa on s.attributes_id=sa.attributes_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, A - 3600)):
        try:
            j = json.loads(a); out.append((t, j.get('current_temperature'), j.get('temperature')))
        except Exception: pass
    return out
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
HT = attrs('climate.rf_hall') or attrs('climate.hall')
HD = ser('sensor.ufh_zone_demand_hall'); REL = ser('binary_sensor.control_room_esp32_control_room_opto_in7_ufh_relay')
PU = ser('binary_sensor.understairs_ufh_pump_running'); MF = ser('sensor.understairs_ufh_manifold_flow_temperature')
OUT = ser('sensor.back_garden_outdoor_temp_sensor_temperature')
T = ([t for t, c, s in HT if c is not None], [c for t, c, s in HT if c is not None]); SP = ([t for t, c, s in HT if s is not None], [s for t, c, s in HT if s is not None])
print('Hall rows %d, outside rows %d' % (len(HT), len(OUT[0])))
print('\ntime   Hall °C  set °C  demand %   heat-min*  manifold °C  outside °C')
print('                                    (* minutes of the last 30 with relay + pump on and the Hall calling)')
t = A
while t <= NOW:
    hm = 0; mf = []; u = t - 1800
    while u < t:
        if (f(at(HD, u)) or 0) > 0 and at(REL, u) == 'on' and at(PU, u) == 'on':
            hm += 1; v = f(at(MF, u))
            if v is not None: mf.append(v)
        u += 60
    print('%s   %5s   %5s   %5s     %3d       %5s       %5s' % (dt.datetime.fromtimestamp(t).strftime('%H:%M'),
          '%.1f' % f(at(T, t)) if at(T, t) is not None else '-', '%.1f' % f(at(SP, t)) if at(SP, t) is not None else '-',
          '%.0f' % f(at(HD, t)) if at(HD, t) is not None else '-', hm, '%.1f' % (sum(mf) / len(mf)) if mf else '-',
          '%.1f' % f(at(OUT, t)) if at(OUT, t) is not None else '-'))
    t += 1800
def rate(a, b):
    va, vb = f(at(T, a)), f(at(T, b))
    return (vb - va) / ((b - a) / 3600) if va is not None and vb is not None else None
b0, b1 = D.replace(hour=9, minute=24).timestamp(), D.replace(hour=17, minute=30).timestamp()
r1 = rate(b0, b1)
heat_h = sum(1 for u in range(int(b0), int(b1), 60) if (f(at(HD, u)) or 0) > 0 and at(REL, u) == 'on' and at(PU, u) == 'on') / 60
print('\nBoost 09:24-17:30: Hall %+.2f K/h (%.1f -> %.1f °C) with %.1f h of actual heating: %+.2f K per heating hour' % (r1, f(at(T, b0)), f(at(T, b1)), heat_h, (f(at(T, b1)) - f(at(T, b0))) / heat_h if heat_h else 0))
if NOW > b1 + 3600:
    r2 = rate(b1, NOW); print('After the boost 17:30-%s: Hall %+.2f K/h (%.1f -> %.1f °C)' % (dt.datetime.fromtimestamp(NOW).strftime('%H:%M'), r2, f(at(T, b1)), f(at(T, NOW))))
    pk = max(((f(v), t) for t, v in zip(*T) if t >= b1), default=None)
    if pk: print('Hall peak after the boost ended: %.1f °C at %s (the floor keeps giving heat after the water stops)' % (pk[0], dt.datetime.fromtimestamp(pk[1]).strftime('%H:%M')))
