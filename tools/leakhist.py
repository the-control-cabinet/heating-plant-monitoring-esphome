# leakhist.py - nightly 26 C-corrected pressure since 12 Nov vs Hall / UFH running (read-only)
import sqlite3, datetime as dt, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
T0 = dt.datetime(2026, 11, 12).timestamp()
def ser(e):
    r = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, T0)) if s not in (None, 'unknown', 'unavailable')]
    return ([t for t, _ in r], [s for _, s in r])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
P = ser('sensor.control_room_esp32_control_room_boiler_system_pressure')
R = ser('sensor.control_room_esp32_control_room_boiler_return_temperature')
IN7 = ser('binary_sensor.control_room_esp32_control_room_opto_in7_ufh_relay')
BU = ser('binary_sensor.control_room_esp32_control_room_boiler_burner_on')
HD = ser('sensor.ufh_zone_demand_hall')
OUT = ser('sensor.back_garden_outdoor_temp_sensor_temperature')
print('rows: pressure %d, return %d, ufh relay %d, burner %d, hall demand %d, outside %d' % tuple(len(x[0]) for x in (P, R, IN7, BU, HD, OUT)))
def p26(day):
    a = dt.datetime(*day, 3, 15).timestamp(); b = a + 3600
    v = [f(s) + 0.0027 * (26 - f(at(R, t))) for t, s in zip(*P) if a <= t <= b and f(s) is not None and f(at(R, t)) is not None]
    return (st.median(v), len(v)) if v else (None, 0)
def hours_on(S, a, b):
    tot = 0.0; prev = None
    for t, s in zip(*S):
        if t >= b: break
        if prev is not None and prev[1] == 'on': tot += max(0, min(t, b) - max(prev[0], a))
        prev = (t, s)
    if prev and prev[1] == 'on': tot += max(0, b - max(prev[0], a))
    return tot / 3600
def hall(a, b):
    act = dem = 0.0; starts = 0; t = a; last = 0
    while t < b:
        v = f(at(HD, t)) or 0
        if v > 0: act += 1 / 60; dem += v / 100 / 60
        if v > 0 and last == 0: starts += 1
        last = v; t += 60
    return act, dem, starts
def omean(a, b):
    v = [f(s) for t, s in zip(*OUT) if a <= t <= b and f(s) is not None]
    return sum(v) / len(v) if v else None
days = [dt.date(2026, 11, 12) + dt.timedelta(d) for d in range((dt.date(2026, 12, 5) - dt.date(2026, 11, 12)).days + 1)]
nights = [(d, p26((d.year, d.month, d.day))) for d in days]
flags = {dt.date(2026, 11, 22): 'top-up', dt.date(2026, 11, 27): 'top-up', dt.date(2026, 11, 30): 'UFH isolated', dt.date(2026, 12, 1): 'UFH isolated',
         dt.date(2026, 12, 3): 'Hall shut 09:22', dt.date(2026, 12, 4): 'Hall shut'}
rows = []
print('\nnight -> night      p26 start  loss/day  UFH h  burner h  Hall active h  Hall demand-h  Hall starts  outside  flag')
for (d0, (pa, na)), (d1, (pb, nb)) in zip(nights, nights[1:]):
    a = dt.datetime(d0.year, d0.month, d0.day, 3, 45).timestamp(); b = a + 86400
    loss = (pa - pb) if pa is not None and pb is not None else None
    fl = flags.get(d0, '')
    if loss is not None and loss < -0.01 and not fl: fl = 'rise (top-up?)'
    if d0 == dt.date(2026, 11, 17): fl = (fl + ' load scaling off 09:14').strip()
    u, bu = hours_on(IN7, a, b), hours_on(BU, a, b)
    ha, hd, hs = hall(a, b); o = omean(a, b)
    rows.append((d0, loss, u, bu, ha, hd, hs, o, fl))
    print('%s -> %s  %8s  %8s  %5.1f  %6.1f  %8.1f  %10.2f  %8d  %7s  %s' % (d0.strftime('%d %b'), d1.strftime('%d %b'), '%.3f' % pa if pa else '-',
          '%.3f' % loss if loss is not None else '-', u, bu, ha, hd, hs, '%.1f' % o if o is not None else '-', fl))
def corr(x, y):
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y)); sxx = sum((a - mx) ** 2 for a in x); syy = sum((b - my) ** 2 for b in y)
    return sxy / (sxx * syy) ** 0.5 if sxx and syy else float('nan'), (sxy / sxx if sxx else float('nan')), my - (sxy / sxx if sxx else 0) * mx
clean = [r for r in rows if r[1] is not None and not r[8].replace('load scaling off 09:14', '').strip()]
hallshut = [r for r in rows if r[1] is not None and r[8].startswith('Hall shut')]
print('\nclean full-UFH intervals: %d' % len(clean))
for name, i in (('UFH relay h', 2), ('burner h', 3), ('Hall active h', 4), ('Hall demand-h', 5), ('Hall starts', 6), ('outside', 7)):
    xs = [(r[i], r[1]) for r in clean if r[i] is not None]
    if len(xs) > 3:
        c, slope, icpt = corr([x for x, _ in xs], [y for _, y in xs])
        print('  loss vs %-14s r=%+.2f  slope %.4f per unit  intercept (loss at zero) %.3f bar/day' % (name, c, slope, icpt))
pre = [r[1] for r in clean if r[0] < dt.date(2026, 11, 17)]; post = [r[1] for r in clean if r[0] >= dt.date(2026, 11, 17)]
if pre and post: print('\nmean loss before 17 Nov %.3f (n=%d), from 17 Nov %.3f (n=%d)' % (sum(pre) / len(pre), len(pre), sum(post) / len(post), len(post)))
hp = [r[5] for r in clean if r[0] < dt.date(2026, 11, 17)]; hq = [r[5] for r in clean if r[0] >= dt.date(2026, 11, 17)]
if hp and hq: print('mean Hall demand-h before 17 Nov %.2f, from 17 Nov %.2f' % (sum(hp) / len(hp), sum(hq) / len(hq)))
if hallshut: print('Hall-shut intervals: ' + ', '.join('%s %.3f' % (r[0].strftime('%d %b'), r[1]) for r in hallshut))
