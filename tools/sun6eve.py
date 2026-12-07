# sun6eve.py - Sunday evening data pull (read-only): Stage 3 open questions + block 1 first numbers
import sqlite3, time, datetime as dt, bisect, statistics as st
from collections import Counter
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
def ser(e, t0, t1=None, keep_unavail=False):
    t1 = t1 or time.time()
    r = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? and s.last_updated_ts<=? order by 1", (e, t0, t1)) if s is not None and (keep_unavail or s not in ('unknown', 'unavailable'))]
    return ([t for t, _ in r], [s for _, s in r])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
def hm(t): return time.strftime('%H:%M:%S', time.localtime(t))
def day(y, m, d): return dt.datetime(y, m, d).timestamp()
CR = 'binary_sensor.control_room_esp32_control_room_'
now = time.time()
print('=== 1) PUMP START DELAY: "Actuators opening" -> "Pump running" (since the v3 flash, 6 Dec 10:15) ===')
CS = ser('sensor.understairs_ufh_controller_state', day(2026, 12, 6) + 10.25 * 3600)
print('   states seen:', dict(Counter(CS[1])))
d = []; t_open = None
for t, s in zip(*CS):
    if s == 'Actuators opening' and t_open is None: t_open = t
    elif s == 'Pump running' and t_open is not None: d.append((t_open, t - t_open)); t_open = None
    elif s == 'Pump off': t_open = None
for t, x in d[:15]: print('   %s  actuators opening for %3.0f s before the pump started' % (hm(t), x))
if d: print('   n=%d  median %.0f s  min %.0f  max %.0f' % (len(d), st.median([x for _, x in d]), min(x for _, x in d), max(x for _, x in d)))
print('\n=== 2) HOW OFTEN THE HCC80R / ZONE DEMANDS UPDATE (Stage 3 open question) ===')
ents = [r[0] for r in db.execute("select entity_id from states_meta where entity_id like 'sensor.%' and (entity_id like '%hcc80r%' or entity_id like 'sensor.ufh_zone_demand_%' or entity_id like '%ufh_valve_demand%' or entity_id like 'sensor.bdr_13_039497_relay_demand' or entity_id like '%02_%relay_demand%' or entity_id like '%ufc%') order by 1")]
for e in ents:
    T = ser(e, now - 24 * 3600, keep_unavail=True)[0]
    if len(T) > 2:
        g = [b - a for a, b in zip(T, T[1:])]
        print('   %-58s updates %4d/24h  median gap %5.0f s  max gap %6.0f s' % (e, len(T), st.median(g), max(g)))
    else: print('   %-58s %d updates in 24 h' % (e, len(T)))
print('\n=== 3) PUMP vs UFH RELAY: Sat (Hall shut) vs Sun so far (Hall on) ===')
PU_all = ser('binary_sensor.understairs_ufh_pump_running', day(2026, 12, 5) - 3600)
R7_all = ser(CR + 'opto_in7_ufh_relay', day(2026, 12, 5) - 3600)
for lbl, a, b in (('Sat 5', day(2026, 12, 5), day(2026, 12, 6)), ('Sun 6 to now', day(2026, 12, 6), now)):
    x = y = z = 0; t = a
    while t < b:
        p, r = at(PU_all, t) == 'on', at(R7_all, t) == 'on'
        x += p and not r; y += r and not p; z += p and r; t += 15
    tot = y + z
    print('   %-13s relay on %.1f h, with pump %.1f h (%.0f %%); relay on + pump off %.1f h; pump on + relay off %.1f h' % (lbl, tot * 15 / 3600, z * 15 / 3600, 100 * z / tot if tot else 0, y * 15 / 3600, x * 15 / 3600))
print('\n=== 4) BURNS BY WHAT WAS CALLING: Sat vs Sun so far ===')
BU = ser(CR + 'boiler_burner_on', day(2026, 12, 5))
calls = {n: ser(CR + 'opto_' + n, day(2026, 12, 5) - 7200) for n in ('in7_ufh_relay', 'in3_hw_relay_left', 'in4_hw_relay_right', 'in1_boiler_call')}
RAD = ser(CR + 'opto_in8_radiator_relay', day(2026, 12, 5) - 7200)
burns = []; on = None
for t, s in zip(*BU):
    if s == 'on' and on is None: on = t
    elif s == 'off' and on is not None: burns.append((on, t - on)); on = None
for lbl, a, b in (('Sat 5', day(2026, 12, 5), day(2026, 12, 6)), ('Sun 6', day(2026, 12, 6), now)):
    g = {}
    for t, L in burns:
        if not (a <= t < b): continue
        c = [n for n in ('in7_ufh_relay', 'in3_hw_relay_left', 'in4_hw_relay_right') if at(calls[n], t + 20) == 'on']
        if not c: k = 'radiators or none' if at(calls['in1_boiler_call'], t + 20) == 'on' else 'NO CALL'
        elif c == ['in7_ufh_relay']: k = 'UFH only'
        else: k = '+'.join(x.replace('in7_ufh_relay', 'UFH').replace('in3_hw_relay_left', 'HW left').replace('in4_hw_relay_right', 'HW right') for x in c)
        g.setdefault(k, []).append(L / 60)
    print('   ' + lbl)
    for k, v in sorted(g.items(), key=lambda kv: -len(kv[1])):
        print('      %-20s starts %3d  median burn %5.1f min  under 3 min %3d' % (k, len(v), st.median(v), sum(1 for x in v if x < 3)))
print('\n=== 5) BURNER STARTS WITH NO CALL AT ALL (last 3 days) ===')
for t, L in burns:
    if t < now - 3 * 86400: continue
    if not any(at(calls[n], t + 20) == 'on' for n in calls) and at(RAD, t + 20) != 'on':
        print('   %s %s  burn %.1f min  boiler flow %s' % (time.strftime('%a', time.localtime(t)), hm(t), L / 60, at(ser('sensor.control_room_esp32_control_room_boiler_flow_temperature', t - 600, t + 60), t)))
print('\n=== 6) MANIFOLD "TOO HOT" (> 60 C, pump running) and peaks: Sat vs Sun ===')
FL = ser('sensor.understairs_ufh_manifold_flow_temperature', day(2026, 12, 5))
for lbl, a, b in (('Sat 5', day(2026, 12, 5), day(2026, 12, 6)), ('Sun 6', day(2026, 12, 6), now)):
    v = [f(s) for t, s in zip(*FL) if a <= t < b and at(PU_all, t) == 'on' and f(s) is not None and f(s) < 90]
    TH = ser('binary_sensor.understairs_ufh_manifold_flow_too_hot', a, b)
    print('   %-6s pumping readings %5d  max %.1f  share > 60 C %.1f %%  too-hot events %d' % (lbl, len(v), max(v) if v else 0, 100 * sum(1 for x in v if x > 60) / len(v) if v else 0, sum(1 for s in TH[1] if s == 'on')))
print('\n=== 7) HALL (block 1) since 10:18: demand hours, Hall temperature ===')
HD = ser('sensor.ufh_zone_demand_hall', day(2026, 12, 6) + 10.3 * 3600)
x = 0; t = day(2026, 12, 6) + 10.3 * 3600
while t < now:
    if (f(at(HD, t)) or 0) > 0: x += 1
    t += 60
print('   Hall calling %.1f h since 10:18; demand changes: %s' % (x / 60, ' '.join('%s=%s' % (time.strftime('%H:%M', time.localtime(t)), s) for t, s in list(zip(*HD))[:20])))
