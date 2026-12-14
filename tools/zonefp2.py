# zonefp2.py - read-only. Zone fingerprint WEIGHTED by demand: each hot-flow minute (UFH valve open + pump) counts demand/100
# for that zone, so a zone at 15 % counts 0.15 min, at 90 % 0.9 min (~ its actuator open time). Done twice: hub zone demand
# (sensor.ufh_zone_demand_*) and the HCC80R's own output demand (sensor.hcc80r_output_*, found by pattern).
import sqlite3, datetime as dt, bisect, statistics as st, re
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
HUB = {z: mk('sensor.ufh_zone_demand_' + z) for z in ['dining_room', 'kitchen', 'family_room', 'lounge', 'hall', 'utility_room']}
hc = [r[0] for r in db.execute("select entity_id from states_meta where entity_id like 'sensor.hcc80r_output_%' order by entity_id")]
print('HCC80R output sensors found:', ', '.join(hc) if hc else 'none')
HCC = {re.sub(r'^sensor\.hcc80r_output_', '', e): mk(e) for e in hc}
T = dt.datetime.now().replace(hour=3, minute=45, second=0, microsecond=0)
nights = []
for back in range(8, 0, -1):
    a, b = (T - dt.timedelta(days=back)).timestamp(), (T - dt.timedelta(days=back - 1)).timestamp()
    c = [avg(P, t) + 0.0027 * (26 - avg(RET, t)) for t in (a, b)]
    loss = (c[0] - c[1]) * (2.213 / (sum(c) / 2 + 1.013)) ** 2
    if loss < -0.05: continue
    hot = [t for t in range(int(a), int(b), 60) if at(I7, t) == 'on' and at(PU, t) == 'on']
    nights.append((dt.datetime.fromtimestamp(b).strftime('%a %d'), loss, hot))
def table(label, SRC):
    names = list(SRC)
    rows = [(n, l, [sum(max(f(SRC[z], t) or 0, 0) / 100 for t in hot) / 60 for z in names]) for n, l, hot in nights]
    print('\n== %s: demand-weighted hot-flow hours per night' % label)
    print('   %-7s %6s ' % ('night', 'loss') + ' '.join('%9s' % z[-9:] for z in names))
    for n, l, zh in rows: print('   %-7s %6.3f ' % (n, l) + ' '.join('%9.2f' % h for h in zh))
    y = [r[1] for r in rows]; my = st.mean(y); syy = sum((v - my) ** 2 for v in y)
    tot = [sum(r[2]) for r in rows]
    for i, z in enumerate(names + ['ALL ZONES (sum)']):
        x = tot if i == len(names) else [r[2][i] for r in rows]
        mx = st.mean(x); sxx = sum((v - mx) ** 2 for v in x); sxy = sum((p - mx) * (q - my) for p, q in zip(x, y))
        print('   %-28s r = %s   share of weighted hours %s' % (z, '%+.2f' % (sxy / (sxx * syy) ** 0.5) if sxx and syy else '  n/a',
              '%.0f %%' % (100 * sum(x) / max(sum(tot), 1e-9)) if i < len(names) else ''))
    # leave-one-out: does any single zone predict BETTER than the sum? (it should, if one loop leaks)
table('Hub zone demand', HUB)
if HCC: table('HCC80R output demand', HCC)
print('\nRead: one zone clearly above ALL ZONES (sum) = that loop; all similar and the sum best = common path (upstream) or total flow.')
