# usecases.py - history back-fill for the 12 Dec use cases: gas split by circuit, pasteurisation,
# UFH pump without heat (proxy before the primary probe), top-ups, expansion vessel swing.
import sqlite3, datetime as dt, bisect, json
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
CR = 'control_room_esp32_control_room_'
def rows(e):
    return db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id "
                      "where m.entity_id=? and s.state not in ('unknown','unavailable') order by 1", (e,)).fetchall()
E = {'burn': 'binary_sensor.' + CR + 'boiler_burner_on', 'in7': 'binary_sensor.' + CR + 'opto_in7_ufh_relay',
     'in8': 'binary_sensor.' + CR + 'opto_in8_radiator_relay', 'in5': 'binary_sensor.' + CR + 'opto_in5_cylinder_left_valve_drive',
     'in6': 'binary_sensor.' + CR + 'opto_in6_cylinder_right_valve_drive', 'pump': 'binary_sensor.understairs_ufh_pump_running',
     'p': 'sensor.' + CR + 'boiler_system_pressure', 'tr': 'sensor.' + CR + 'boiler_return_temperature',
     'L': 'sensor.dhw_07_045307_temperature', 'R': 'sensor.dhw_07_040975_temperature'}
R = {k: rows(v) for k, v in E.items()}
for k, v in E.items():
    if not R[k]: print('NO DATA', v)
T = {k: [t for t, _ in R[k]] for k in R}
def at(k, t):
    i = bisect.bisect_right(T[k], t) - 1
    return R[k][i][1] if i >= 0 else None
def on(k, t): return at(k, t) == 'on'
def f(k, t):
    try: return float(at(k, t))
    except: return None
start = max(min(T['burn'] or [0]), min(T['p'] or [0]))
now = dt.datetime.now(); day0 = dt.datetime.fromtimestamp(start).replace(hour=0, minute=0, second=0, microsecond=0) + dt.timedelta(days=1)
FR = 15.5
rr = db.execute("select s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id like 'sensor.octopus_energy_gas_%_current_rate' "
                "and s.state not in ('unknown','unavailable') order by s.last_updated_ts desc limit 1").fetchone()
RATE = float(rr[0]) if rr else None
print('gas unit rate (Octopus current rate): %s' % ('%.4f GBP/kWh' % RATE if RATE else 'NOT FOUND - GBP columns blank'))
print('history available from', dt.datetime.fromtimestamp(start).strftime('%d %b %H:%M'), '| firing rate used %.1f kW (gas = burner h x rate)' % FR)
print('\nday     | burner h: ufh  rads  left right shared | est kWh: ufh rads  hw  shared | GBP: ufh  rads   hw shared | h>=60C: left right | pump on, ufh relay off h')
tot = {}
d = day0
while d < now:
    a = d.timestamp(); b = min((d + dt.timedelta(days=1)).timestamp(), now.timestamp())
    c = dict(ufh=0, rads=0, left=0, right=0, shared=0); hl = hr = pw = 0; t = a
    while t < b:
        if on('burn', t):
            n = [on('in7', t), on('in8', t), on('in5', t), on('in6', t)]
            if sum(n) >= 2: c['shared'] += 1
            elif n[0]: c['ufh'] += 1
            elif n[1]: c['rads'] += 1
            elif n[2]: c['left'] += 1
            elif n[3]: c['right'] += 1
        if (f('L', t) or 0) >= 60: hl += 1
        if (f('R', t) or 0) >= 60: hr += 1
        if on('pump', t) and not on('in7', t): pw += 1
        t += 60
    h = {k: v / 60 for k, v in c.items()}
    k = {'ufh': h['ufh'] * FR, 'rads': h['rads'] * FR, 'hw': (h['left'] + h['right']) * FR, 'shared': h['shared'] * FR}
    for x in k: tot[x] = tot.get(x, 0) + k[x]
    g = (lambda v: '%5.2f' % (v * RATE)) if RATE else (lambda v: '    -')
    print('%s | %5.1f %5.1f %5.1f %5.1f %5.1f | %5.0f %5.0f %4.0f %5.0f | %s %s %s %s | %5.1f %5.1f | %5.1f' % (d.strftime('%a %d'), h['ufh'], h['rads'], h['left'], h['right'], h['shared'],
          k['ufh'], k['rads'], k['hw'], k['shared'], g(k['ufh']), g(k['rads']), g(k['hw']), g(k['shared']), hl / 60, hr / 60, pw / 60))
    d += dt.timedelta(days=1)
T_ = sum(tot.values()) or 1
print('share of gas: ' + '  '.join('%s %.0f %%%s' % (x, 100 * v / T_, (' (GBP %.2f)' % (v * RATE)) if RATE else '') for x, v in tot.items()))

print('\n== Top-ups found (pressure +0.10 bar within 10 min, return warmed < 2 K, burner off)')
found = 0; t = start + 600; last = 0
while t < now.timestamp():
    p, tr = f('p', t), f('tr', t)
    if p is not None and tr is not None and not on('burn', t) and t - last > 1800:
        win = [(f('p', x), f('tr', x)) for x in range(int(t - 600), int(t), 60)]
        win = [w for w in win if None not in w]
        if win and p - min(w[0] for w in win) > 0.10 and tr - min(w[1] for w in win) < 2:
            print('  %s  +%.2f bar -> %.2f' % (dt.datetime.fromtimestamp(t).strftime('%a %d %b %H:%M'), p - min(w[0] for w in win), p)); found += 1; last = t
    t += 60
if not found: print('  none in this history')

print('\n== Expansion vessel: pressure rise per K of boiler return, each day (warm-up spells, burner on, no top-up)')
d = day0
while d < now:
    a = d.timestamp(); b = min((d + dt.timedelta(days=1)).timestamp(), now.timestamp())
    xs = []; ys = []; t = a
    while t < b:
        p, tr = f('p', t), f('tr', t)
        if p is not None and tr is not None: xs.append(tr); ys.append(p)
        t += 300
    if len(xs) > 20 and max(xs) - min(xs) > 15:
        mx = sum(xs) / len(xs); my = sum(ys) / len(ys)
        sl = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
        print('  %s  %.4f bar/K over %.0f-%.0f C (n=%d)' % (d.strftime('%a %d'), sl, min(xs), max(xs), len(xs)))
    d += dt.timedelta(days=1)
print('  (a steady rise in bar/K over weeks = vessel losing its air charge; a top-up day reads high, ignore it)')
