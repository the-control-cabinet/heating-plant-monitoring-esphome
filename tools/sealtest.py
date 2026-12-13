# sealtest.py - read-only read-out of the sealed manifold test. usage: python3 /tmp/sealtest.py HH:MM [HH:MM]
#   first time = when the manifold valves were shut (today or yesterday), optional second = when reopened.
# Every 15 min: manifold pressure (raw + 10-min), manifold flow/return temp, boiler pressure, UFH pump, zones calling.
# Summary: manifold change per hour, against the boiler side, and the temperature change over the same time.
import sqlite3, datetime as dt, bisect, sys
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
now = dt.datetime.now()
def parse(s):
    h, m = map(int, s.split(':')); t = now.replace(hour=h, minute=m, second=0, microsecond=0)
    return (t - dt.timedelta(days=1) if t > now else t).timestamp()
if len(sys.argv) < 2: raise SystemExit('usage: python3 /tmp/sealtest.py HH:MM [HH:MM]  (time the valves were shut, optional time reopened)')
A = parse(sys.argv[1]); B = parse(sys.argv[2]) if len(sys.argv) > 2 else now.timestamp()
if B < A: B += 86400
CR = 'control_room_esp32_control_room_'
E = {'man_raw': 'sensor.understairs_ufh_manifold_pressure', 'man_10': 'sensor.understairs_ufh_manifold_pressure_10_min',
     'flow_C': 'sensor.understairs_ufh_manifold_flow_temperature', 'ret_C': 'sensor.understairs_ufh_manifold_return_temperature',
     'boiler': 'sensor.' + CR + 'boiler_system_pressure', 'pump': 'binary_sensor.understairs_ufh_pump_running', 'zones': 'sensor.ufh_zones_calling'}
def ser(e):
    r = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, A - 3600)) if s not in (None, 'unknown', 'unavailable')]
    return ([t for t, _ in r], [s for _, s in r])
S = {k: ser(v) for k, v in E.items()}
def at(k, t):
    i = bisect.bisect_right(S[k][0], t) - 1
    return S[k][1][i] if i >= 0 else None
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
print('time   man_raw  man_10   flow_C  ret_C   boiler  pump  zones')
t = A - 900
while t <= B + 900:
    print('%s  %7s  %7s  %6s  %6s  %6s  %-4s  %s' % (dt.datetime.fromtimestamp(t).strftime('%H:%M'), *[('%.3f' % f(at(k, t))) if f(at(k, t)) is not None and k in ('man_raw', 'man_10', 'boiler') else ('%.1f' % f(at(k, t)) if f(at(k, t)) is not None and k in ('flow_C', 'ret_C') else str(at(k, t))) for k in ('man_raw', 'man_10', 'flow_C', 'ret_C', 'boiler', 'pump', 'zones')]))
    t += 900
a1, b1 = A + 1800, B - 300      # skip the first 30 min (settling after the valves close)
m0, m1 = f(at('man_10', a1)), f(at('man_10', b1)); r0, r1 = f(at('ret_C', a1)), f(at('ret_C', b1)); p0, p1 = f(at('boiler', a1)), f(at('boiler', b1))
pumpruns = sum(1 for tt, s in zip(*S['pump']) if A <= tt <= B and s == 'on')
if None not in (m0, m1):
    h = (b1 - a1) / 3600
    print('\nsealed %.1f h (from 30 min after shutting): manifold %.3f -> %.3f = %+.3f bar (%+.4f bar/h)' % (h, m0, m1, m1 - m0, (m1 - m0) / h))
    if None not in (r0, r1): print('manifold return %.1f -> %.1f °C (%+.1f K) - a sealed volume also moves with temperature' % (r0, r1, r1 - r0))
    if None not in (p0, p1): print('boiler side meanwhile %.3f -> %.3f (%+.3f bar)' % (p0, p1, p1 - p0))
    print('UFH pump starts while sealed: %d %s' % (pumpruns, '(should be 0)' if pumpruns else ''))
