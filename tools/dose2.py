import sqlite3, datetime as dt, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
CR = 'control_room_esp32_control_room_'
def mk(e):
    R = db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.state not in ('unknown','unavailable') order by 1", (e,)).fetchall()
    return ([t for t, _ in R], [v for _, v in R])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(S, t):
    try: return float(at(S, t))
    except: return None
def avg(S, t, w=900):
    v = [f(S, x) for x in range(int(t - w), int(t + w) + 1, 60)]; v = [x for x in v if x is not None]
    return sum(v) / len(v) if v else None
P, RET = mk('sensor.' + CR + 'boiler_system_pressure'), mk('sensor.' + CR + 'boiler_return_temperature')
PU, I7 = mk('binary_sensor.understairs_ufh_pump_running'), mk('binary_sensor.' + CR + 'opto_in7_ufh_relay')
T = dt.datetime.now().replace(hour=3, minute=45, second=0, microsecond=0)
rows = []
for back in range(8, 0, -1):
    t0, t1 = (T - dt.timedelta(days=back)).timestamp(), (T - dt.timedelta(days=back - 1)).timestamp()
    c = [avg(P, t) + 0.0027 * (26 - avg(RET, t)) for t in (t0, t1)]
    loss = (c[0] - c[1]) * (2.213 / (sum(c) / 2 + 1.013)) ** 2
    if loss < -0.05: continue
    m = range(int(t0), int(t1), 60)
    valve = sum(at(I7, t) == 'on' for t in m) / 60                                   # primary hot: zone valve open (A, B)
    both = sum(at(I7, t) == 'on' and at(PU, t) == 'on' for t in m) / 60
    pumponly = sum(at(I7, t) != 'on' and at(PU, t) == 'on' for t in m) / 60          # secondary pumped, primary closed (C-F only)
    valveonly = sum(at(I7, t) == 'on' and at(PU, t) != 'on' for t in m) / 60         # primary hot, pump off (A, B only)
    rows.append((dt.datetime.fromtimestamp(t1).strftime('%a %d'), loss, valve, both, pumponly, valveonly))
print('%-7s %6s %8s %6s %9s %10s' % ('night', 'loss', 'valve h', 'both h', 'pump-only', 'valve-only'))
for r in rows: print('%-7s %6.3f %8.1f %6.1f %9.1f %10.1f' % r)
def fit(i, name):
    x = [r[i] for r in rows]; y = [r[1] for r in rows]; mx, my = st.mean(x), st.mean(y)
    sxx = sum((a - mx) ** 2 for a in x); syy = sum((b - my) ** 2 for b in y); sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    if sxx and syy: print('loss vs %-11s r = %+.2f   slope %.4f bar per h' % (name, sxy / (sxx * syy) ** 0.5, sxy / sxx))
print(); fit(2, 'valve h'); fit(3, 'both h'); fit(4, 'pump-only'); fit(5, 'valve-only')
