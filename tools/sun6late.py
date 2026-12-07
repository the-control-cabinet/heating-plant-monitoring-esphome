# sun6late.py - Sunday late review (read-only): plug drop-outs, cylinder standing losses, condensing share, gas vs weather
import sqlite3, time, datetime as dt, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
def ser(e, t0, t1=None, all_states=False):
    t1 = t1 or time.time()
    r = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? and s.last_updated_ts<=? order by 1", (e, t0, t1)) if s is not None and (all_states or s not in ('unknown', 'unavailable'))]
    return ([t for t, _ in r], [s for _, s in r])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
def day(y, m, d, H=0, M=0): return dt.datetime(y, m, d, H, M).timestamp()
now = time.time(); CR = 'control_room_esp32_control_room_'
print('=== 1) LIGHT PLUGS: unavailable spells, last 2 days ===')
for p in ('family_room', 'play_room', 'garage_pinball_machines', 'garage_fruit_machines', 'garage_worktop', 'hall', 'sonos_a', 'sonos_b', 'kitchen'):
    S = ser('switch.sonoff_iplug_' + p, now - 2 * 86400, all_states=True)
    spells = []; st0 = None
    for t, s in zip(*S):
        if s == 'unavailable' and st0 is None: st0 = t
        elif s != 'unavailable' and st0 is not None: spells.append((st0, t)); st0 = None
    if st0: spells.append((st0, now))
    print('   %-26s %d spells: %s' % (p, len(spells), ', '.join('%s-%s' % (time.strftime('%a %H:%M', time.localtime(a)), time.strftime('%H:%M', time.localtime(b))) for a, b in spells[:6]) or '-'))
print('\n=== 2) CYLINDER STANDING LOSS overnight (bottom probe, no valve call, no draws), K per hour ===')
for lbl, probe, valve in (('left', 'sensor.dhw_07_045307_temperature', 'in5_cylinder_left_valve_drive'), ('right', 'sensor.dhw_07_040975_temperature', 'in6_cylinder_right_valve_drive')):
    for d0 in (day(2026, 12, 3, 23), day(2026, 12, 4, 23), day(2026, 12, 5, 23)):
        a, b = d0, d0 + 6 * 3600
        V = ser('binary_sensor.' + CR + 'opto_' + valve, a - 3600, b)
        W = ser('binary_sensor.utility_room_esp32_utility_room_water_draw_active', a - 600, b)
        P = [(t, f(s)) for t, s in zip(*ser(probe, a, b)) if f(s) is not None]
        if len(P) < 2: print('   %-5s %s: no data' % (lbl, time.strftime('%a', time.localtime(a)))); continue
        busy = any(at(V, t) == 'on' for t in range(int(a), int(b), 300)); draws = sum(1 for s in W[1] if s == 'on')
        rate = (P[0][1] - P[-1][1]) / ((P[-1][0] - P[0][0]) / 3600)
        print('   %-5s night of %s 23:00-05:00: %.1f -> %.1f C, %.2f K/h  %s' % (lbl, time.strftime('%a %d', time.localtime(a)), P[0][1], P[-1][1], rate, ('(valve on)' if busy else '') + (' (%d draws)' % draws if draws else '')))
print('\n=== 3) CONDENSING SHARE: burner on, boiler return < 55 C, by day ===')
BU = ser('binary_sensor.' + CR + 'boiler_burner_on', day(2026, 11, 29))
RT = ser('sensor.' + CR + 'boiler_return_temperature', day(2026, 11, 29))
for d in range(29, 37):
    a = day(2026, 11, 29) + (d - 29) * 86400; b = a + 86400
    if a > now: break
    n = c = 0; t = a
    while t < min(b, now):
        if at(BU, t) == 'on':
            r = f(at(RT, t))
            if r is not None: n += 1; c += r < 55
        t += 30
    print('   %s  firing %.1f h  condensing (return < 55 C) %.0f %%' % (time.strftime('%a %d %b', time.localtime(a)), n * 30 / 3600, 100 * c / n if n else 0))
print('\n=== 4) GAS per day vs outside (long-term statistics) ===')
gm = [r for r in db.execute("select id, statistic_id from statistics_meta where statistic_id like '%gas%' and (statistic_id like '%consumption%' or statistic_id like '%energy%') order by 2")]
print('   gas statistics found:', ', '.join(s.split('.')[-1][:40] + '...' if len(s) > 50 else s for _, s in gm[:6]))
om = db.execute("select id from statistics_meta where statistic_id='sensor.back_garden_outdoor_temp_sensor_temperature'").fetchone()
for mid, sid in gm[:2]:
    rows = db.execute("select start_ts, sum from statistics where metadata_id=? and start_ts>=? order by start_ts", (mid, day(2026, 11, 26))).fetchall()
    daily = {}
    for t, s in rows:
        k = time.strftime('%a %d %b', time.localtime(t))
        if s is not None: daily.setdefault(k, []).append(s)
    print('   ' + ('...' + sid[-30:] if len(sid) > 34 else sid))
    for k, v in daily.items():
        ot = None
        if om:
            d0 = dt.datetime.strptime(k + ' 2026', '%a %d %b %Y').timestamp()
            o = db.execute("select avg(mean) from statistics where metadata_id=? and start_ts>=? and start_ts<?", (om[0], d0, d0 + 86400)).fetchone()[0]
            ot = o
        print('      %s  %.1f kWh  outside mean %s' % (k, max(v) - min(v), '%.1f C' % ot if ot is not None else '-'))
