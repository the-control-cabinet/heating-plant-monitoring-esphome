# cylloss2.py - read-only. Cylinder standing loss per night: cooling rate of each cylinder's CS92 (Evohome) sensor between 00:30
# and 05:00 on nights with no reheat on that side and no draw (outlet NTC not rising), converted to kWh/day and £/day (250 L,
# 4.186 kJ/kgK, boiler 90 %, gas 8.53 p/kWh). v2: left = dhw_07_045307, right = dhw_07_040975 (register 9 Dec); windows with ANY burner firing excluded.
# Lagging phases: P3 cylinder cold inlets 8 Dec, P4 far DHW outlets 10 Dec (the cylinders themselves were factory-insulated).
import sqlite3, datetime as dt, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
CR = 'control_room_esp32_control_room_'
def mk(e):
    R = db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.state not in ('unknown','unavailable') order by 1", (e,)).fetchall()
    return ([t for t, _ in R], [v for _, v in R])
def f(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    try: return float(S[1][i]) if i >= 0 else None
    except: return None
side = {'sensor.dhw_07_045307_temperature': 'left', 'sensor.dhw_07_040975_temperature': 'right'}   # from the register (9 Dec)
cs = list(side)
I5, I6 = mk('binary_sensor.' + CR + 'opto_in5_cylinder_left_valve_drive'), mk('binary_sensor.' + CR + 'opto_in6_cylinder_right_valve_drive')
BU = mk('binary_sensor.' + CR + 'boiler_burner_on')
print('CS92 sensors:', ', '.join('%s = %s' % (e, side[e]) for e in cs))
OUTS = {'left': mk('sensor.' + CR + 'hot_water_cylinder_left_outlet_temperature'), 'right': mk('sensor.' + CR + 'hot_water_cylinder_right_outlet_temperature')}
VALVE = {'left': I5, 'right': I6}
res = {'left': [], 'right': []}
print('%-9s %-6s %6s %6s %8s %9s %7s' % ('night', 'side', 'T0', 'T1', 'K/h', 'kWh/day', 'p/day'))
for back in range(11, 1, -1):
    d = (dt.datetime.now() - dt.timedelta(days=back)).replace(hour=23, minute=0, second=0, microsecond=0)
    a, b = d.timestamp(), d.timestamp() + 4.5 * 3600
    for e in cs:
        sd = side[e]
        S = mk(e)
        if any(v == 'on' and a - 1800 <= t <= b for t, v in zip(*VALVE[sd])): continue     # reheat in or just before window
        if sd == 'left' and any(v == 'on' and a - 1800 <= t <= b for t, v in zip(*BU)): continue   # left valve passes: ANY firing warms it
        O = OUTS[sd]
        ov = [f(O, t) for t in range(int(a), int(b), 600)]
        if any(x is not None and y is not None and y - x > 1.0 for x, y in zip(ov, ov[1:])): continue   # a draw
        t0, t1 = f(S, a), f(S, b)
        if t0 is None or t1 is None or t0 < 40: continue
        kh = (t0 - t1) / 4.5
        kwh = 250 * 4.186 * kh * 24 / 3600
        res[sd].append((d, kh, kwh, t0))
        print('%-9s %-6s %6.1f %6.1f %8.2f %9.2f %7.1f' % (d.strftime('%a %d'), sd, t0, t1, kh, kwh, kwh / 0.9 * 8.53))
print()
for sd in ('left', 'right'):
    v = res[sd]
    if not v: print('%s: no clean nights' % sd); continue
    pre = [x for x in v if x[0].date() < dt.date(2026, 12, 8)]; post = [x for x in v if x[0].date() >= dt.date(2026, 12, 10)]
    def s(xs): return ('%.2f K/h, %.1f kWh/day, %.0f p/day (n=%d)' % (st.mean(x[1] for x in xs), st.mean(x[2] for x in xs), st.mean(x[2] for x in xs) / 0.9 * 8.53, len(xs))) if xs else 'n/a'
    print('%-5s all: %s' % (sd, s(v))); print('      before 8 Dec: %s | from 10 Dec: %s' % (s(pre), s(post)))
print('\nCaveat: CS92 sits in a pocket part-way up; the rate depends on cylinder temperature (hotter = faster) - compare at similar T0.')
