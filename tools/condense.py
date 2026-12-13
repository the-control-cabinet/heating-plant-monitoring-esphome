# condense.py v2 (radiators = RAMSES BDR 13:258561) - condensing share of firing time per day and per circuit (boiler return below 54 °C = condensing;
# natural gas dew point ~55 °C, 1 K margin). Also mean return while firing. Read-only.
import sqlite3, datetime as dt, bisect
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
CR = 'control_room_esp32_control_room_'
def mk(e):
    R = db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id "
                   "where m.entity_id=? and s.state not in ('unknown','unavailable') order by 1", (e,)).fetchall()
    return ([t for t, _ in R], [v for _, v in R])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
BU, RET, FLO = mk('binary_sensor.' + CR + 'boiler_burner_on'), mk('sensor.' + CR + 'boiler_return_temperature'), mk('sensor.' + CR + 'boiler_flow_temperature')
C = {k: mk('binary_sensor.' + CR + v) for k, v in (('ufh', 'opto_in7_ufh_relay'), ('left', 'opto_in5_cylinder_left_valve_drive'), ('right', 'opto_in6_cylinder_right_valve_drive'))}
C['rads'] = mk('binary_sensor.bdr_13_258561_active')   # v2: IN8 = boiler live for any circuit; radiators from RAMSES
start = dt.datetime.fromtimestamp(BU[0][0]).date() + dt.timedelta(days=1) if BU[0] else dt.date.today()
print('day         firing_h  condensing%  mean_ret  mean_flow | condensing % by circuit (firing min): ufh  rads  hw  shared')
tot = {}
d = start
while d <= dt.date.today():
    a = dt.datetime.combine(d, dt.time(0)).timestamp(); b = min(a + 86400, dt.datetime.now().timestamp())
    n = c = 0; rs = fs = 0.0; by = {}
    t = a
    while t < b:
        if at(BU, t) == 'on':
            try: r = float(at(RET, t)); fl = float(at(FLO, t))
            except: t += 60; continue
            on = [k for k in C if at(C[k], t) == 'on']
            if 'left' in on and 'rads' in on: on.remove('rads')   # rad BDR also fires for left reheats
            k = 'shared' if len(on) > 1 else ({'left': 'hw', 'right': 'hw'}.get(on[0], on[0]) if on else 'none')
            x = by.setdefault(k, [0, 0]); x[0] += 1; x[1] += r < 54
            n += 1; c += r < 54; rs += r; fs += fl
            y = tot.setdefault(k, [0, 0]); y[0] += 1; y[1] += r < 54
        t += 60
    if n:
        cell = lambda k: ('%3.0f%%(%3d)' % (100 * by[k][1] / by[k][0], by[k][0])) if k in by else '     -    '
        print('%s  %6.1f    %6.0f %%    %6.1f    %6.1f  | %s %s %s %s' % (d.strftime('%a %d %b'), n / 60, 100 * c / n, rs / n, fs / n, cell('ufh'), cell('rads'), cell('hw'), cell('shared')))
    d += dt.timedelta(days=1)
print('\nwhole period by circuit:', '  '.join('%s %.0f%% of %.1f h' % (k, 100 * v[1] / v[0], v[0] / 60) for k, v in sorted(tot.items())))
