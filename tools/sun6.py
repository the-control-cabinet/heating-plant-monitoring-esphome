# sun6.py - Sunday 6 Dec morning check (read-only)
import sqlite3, time, datetime as dt, bisect, json
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
def ser(e, t0, t1=None):
    t1 = t1 or time.time()
    r = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? and s.last_updated_ts<=? order by 1", (e, t0, t1)) if s not in (None, 'unknown', 'unavailable')]
    return ([t for t, _ in r], [s for _, s in r])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
def hhmm(t): return time.strftime('%H:%M', time.localtime(t))
def ts(y, m, d, H=0, M=0): return dt.datetime(y, m, d, H, M).timestamp()
now = time.time(); sat0 = ts(2026, 12, 5); sun0 = ts(2026, 12, 6)
CR = 'binary_sensor.control_room_esp32_control_room_'
print('=== 1) LEAK TRACKER ===')
for t, s in zip(*ser('sensor.boiler_pressure_nightly_26c', sat0)): print('  ', hhmm(t), time.strftime('%d %b', time.localtime(t)), s)
for t, s in zip(*ser('sensor.heating_leak_rate', sat0)): print('   heating_leak_rate', time.strftime('%d %H:%M', time.localtime(t)), s)
print('\n=== 2) HOT WATER (Sat 06:00 - now): cylinder bottom (Evohome) max per window, valve drives ===')
cyl = [r[0] for r in db.execute("select entity_id from states_meta where entity_id like 'sensor.%' and (entity_id like '%cs92%' or entity_id like '%dhw%temp%' or entity_id like '%cylinder%bottom%' or entity_id like '%hot_water%temperature%') order by 1")]
print('   candidate cylinder sensors:', ', '.join(cyl[:12]))
for v in ('in5_cylinder_left_valve_drive', 'in6_cylinder_right_valve_drive'):
    S = ser(CR + 'opto_' + v, ts(2026, 12, 5, 6))
    on = None; spans = []
    for t, s in zip(*S):
        if s == 'on' and on is None: on = t
        elif s == 'off' and on is not None: spans.append('%s-%s' % (hhmm(on), hhmm(t))); on = None
    if on: spans.append(hhmm(on) + '-now')
    print('   %-32s %s' % (v, ', '.join(spans) or 'none'))
for e in cyl:
    S = ser(e, ts(2026, 12, 5, 6))
    v = [(t, f(s)) for t, s in zip(*S) if f(s) is not None]
    if not v: continue
    for lbl, a, b in (('Sat 06-12', ts(2026,12,5,6), ts(2026,12,5,12)), ('Sat 12-18', ts(2026,12,5,12), ts(2026,12,5,18)), ('Sat 18-24', ts(2026,12,5,18), sun0), ('Sun 00-now', sun0, now)):
        w = [x for t, x in v if a <= t < b]
        if w: print('   %-55s %-10s max %.1f  min %.1f' % (e, lbl, max(w), min(w)))
print('\n=== 3) PUMP vs UFH RELAY mismatch (Sat 00:00-24:00) ===')
PU = ser('binary_sensor.understairs_ufh_pump_running', sat0 - 3600, sun0)
R7 = ser(CR + 'opto_in7_ufh_relay', sat0 - 3600, sun0)
a = b = c = 0; t = sat0
while t < sun0:
    p, r = at(PU, t) == 'on', at(R7, t) == 'on'
    a += p and not r; b += r and not p; c += p and r; t += 15
print('   pump on, relay off (cold circulation): %.1f h' % (a * 15 / 3600))
print('   relay on, pump off (boiler call, no loop flow): %.1f h' % (b * 15 / 3600))
print('   both on: %.1f h' % (c * 15 / 3600))
print('\n=== 4) LAST NIGHT 22:00-00:15: UFH relay, zone demands, hub/valve demand ===')
t0, t1 = ts(2026, 12, 5, 22), ts(2026, 12, 6, 0, 15)
for t, s in zip(*ser(CR + 'opto_in7_ufh_relay', t0, t1)): print('   %s  UFH relay %s' % (hhmm(t), s))
for z in ('kitchen', 'dining_room', 'family_room', 'lounge', 'hall', 'utility_room'):
    S = ser('sensor.ufh_zone_demand_' + z, t0, t1)
    if S[0]: print('   %-12s %s' % (z, '  '.join('%s=%s' % (hhmm(t), s) for t, s in zip(*S))))
    else:
        v = at(ser('sensor.ufh_zone_demand_' + z, t0 - 86400, t0), t0)
        print('   %-12s unchanged (%s at 22:00)' % (z, v))
cand = [r[0] for r in db.execute("select entity_id from states_meta where entity_id like 'sensor.%' and (entity_id like '%f9%' or entity_id like '%valve_demand%' or entity_id like '%hub%demand%' or entity_id like '%hcc80r%boiler%' or entity_id like '%relay_demand%' or entity_id like '%heat_demand%') order by 1")]
for e in cand:
    S = ser(e, t0, t1)
    if S[0]: print('   %-60s %s' % (e, '  '.join('%s=%s' % (hhmm(t), s) for t, s in list(zip(*S))[:14])))
print('\n=== 5) OVERNIGHT burner starts 00:15-07:00 and their calls ===')
BU = ser(CR + 'boiler_burner_on', ts(2026, 12, 6, 0, 15), ts(2026, 12, 6, 7))
for t, s in zip(*BU):
    if s == 'on':
        calls = [n for n in ('in7_ufh_relay', 'in3_hw_relay_left', 'in4_hw_relay_right', 'in1_boiler_call') if at(ser(CR + 'opto_' + n, t - 7200, t + 60), t + 30) == 'on']
        print('   %s burner on; calls: %s' % (hhmm(t), ', '.join(calls) or 'NONE'))
print('\n=== 6) CHRISTMAS LIGHTS: plug changes since 06:50 ===')
for p in ('family_room', 'play_room', 'garage_pinball_machines', 'garage_fruit_machines', 'garage_worktop', 'hall', 'sonos_a', 'sonos_b', 'kitchen'):
    S = ser('switch.sonoff_iplug_' + p, ts(2026, 12, 6, 6, 50))
    print('   %-26s %s' % (p, '  '.join('%s %s' % (hhmm(t), s) for t, s in zip(*S)) or 'no change'))
print('\n=== 7) UNDERSTAIRS controller states since flash (distinct) + first Actuators opening ===')
S = ser('sensor.understairs_ufh_controller_state', sat0 + 18 * 3600)
from collections import Counter
print('  ', dict(Counter(S[1])))
ao = [hhmm(t) for t, s in zip(*S) if s == 'Actuators opening'][:5]
print('   Actuators opening at:', ', '.join(ao) or 'not seen')
print('\n=== 8) WATER METER long-draw sensor (last_samples should not reset to 0) ===')
r = db.execute("""select s.last_updated_ts, s.state, sa.shared_attrs from states s join states_meta m on s.metadata_id=m.metadata_id
                  left join state_attributes sa on s.attributes_id=sa.attributes_id where m.entity_id='sensor.water_meter_ratio_long_draws'
                  and s.last_updated_ts>=? order by 1""", (sat0 + 17 * 3600,)).fetchall()
seen = set()
for t, s, a in r:
    try: A = json.loads(a or '{}')
    except Exception: A = {}
    k = (s, A.get('last_samples'), A.get('last_long_draw'))
    if k in seen: continue
    seen.add(k); print('   %s ratio %s last_samples %s last_long_draw %s' % (time.strftime('%d %H:%M', time.localtime(t)), s, A.get('last_samples'), A.get('last_long_draw')))
