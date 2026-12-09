# wed9.py - (1) Tue->Wed leak with the 10:22 top-up taken out; (2) when the LEFT cylinder probe rises at night
# with no valve drive, was the boiler firing (zone valve letting by?) (read-only)
import sqlite3, datetime as dt, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
NOW = dt.datetime.now(); T0 = (NOW - dt.timedelta(days=13)).timestamp()
CR = 'control_room_esp32_control_room_'
def ser(e, t0=T0):
    r = []
    for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, t0)):
        if s not in (None, 'unknown', 'unavailable'): r.append((t, s))
    return ([t for t, _ in r], [s for _, s in r])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
P = ser('sensor.' + CR + 'boiler_system_pressure'); R = ser('sensor.' + CR + 'boiler_return_temperature')
BU = ser('binary_sensor.' + CR + 'boiler_burner_on')
def corr(a, b):
    v = [f(p) + 0.0027 * (26 - f(at(R, t))) for t, p in zip(*P) if a <= t < b and f(p) is not None and f(at(R, t)) is not None]
    raw = [f(p) for t, p in zip(*P) if a <= t < b and f(p) is not None]
    return (st.median(v) if v else None, st.median(raw) if raw else None, len(v))
D = dt.datetime(2026, 12, 8)
print('=== 1) Top-up step at 10:22 Tue (boiler pressure, 2-min medians around it) ===')
for m in range(-20, 30, 2):
    t = D.replace(hour=10, minute=22).timestamp() + m * 60
    c, raw, n = corr(t, t + 120)
    if c is not None: print('  %s  raw %.3f  return %s °C  corrected %.3f  burner %s' % (dt.datetime.fromtimestamp(t).strftime('%H:%M'), raw, '%.1f' % f(at(R, t + 60)) if at(R, t + 60) else '-', c, at(BU, t + 60)))
NT = ser('sensor.boiler_pressure_nightly_26c', (NOW - dt.timedelta(days=3)).timestamp())
print('  nightly 26C values: ' + ', '.join('%s %s' % (dt.datetime.fromtimestamp(t).strftime('%a %H:%M'), s) for t, s in zip(*NT)))

print('\n=== 2) LEFT cylinder probe rises 22:00-06:00 (no valve drive): was the boiler firing / which valves open? ===')
L = ser('sensor.dhw_07_045307_temperature'); RV = ser('binary_sensor.' + CR + 'opto_in6_cylinder_right_valve_drive')
IN7 = ser('binary_sensor.' + CR + 'opto_in7_ufh_relay')
rad = [e for (e,) in db.execute("select entity_id from states_meta where entity_id like 'binary_sensor." + CR + "opto_%' order by 1")]
print('  opto inputs available: ' + ', '.join(x.split('opto_')[1] for x in rad))
RAD = {x.split('opto_')[1]: ser(x) for x in rad}
for d in range(12, 0, -1):
    a = (NOW - dt.timedelta(days=d)).replace(hour=22, minute=0, second=0, microsecond=0).timestamp(); b = a + 8 * 3600
    pts = [(t, f(s)) for t, s in zip(*L) if a <= t <= b and f(s) is not None]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if v1 - v0 >= 0.3:
            fire = any(at(BU, t) == 'on' for t in range(int(t1) - 1800, int(t1), 60))
            opn = sorted(k for k, S in RAD.items() if any(at(S, t) == 'on' for t in range(int(t1) - 1800, int(t1), 60)))
            print('  %s  %.1f -> %.1f °C  burner in last 30 min: %s  inputs on: %s' % (dt.datetime.fromtimestamp(t1).strftime('%a %d %H:%M'), v0, v1, 'YES' if fire else 'no', ', '.join(opn) if opn else 'none'))
