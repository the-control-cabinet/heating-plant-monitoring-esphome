# splitfit.py v3 - read-only. Regression over all half-hours. Uses the supplier's half-hourly readings. Splits gas burned during SHARED calls between underfloor and radiators/hot water using measured heat,
# not burner time. Method: in meter windows where ONLY the underfloor called, fit k = kWh gas per (K x min) of manifold
# flow-minus-return while the UFH pump runs. Then in shared minutes, UFH gas = k x its K.min; the rest goes to the other
# circuits calling. Checks whether k is stable (and whether it depends on how many zones are open) before trusting it.
import sqlite3, datetime as dt, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
C = 'binary_sensor.control_room_esp32_control_room_'
def mk(e):
    R = db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? "
                   "and s.state not in ('unknown','unavailable') order by 1", (e,)).fetchall()
    return ([t for t, _ in R], [v for _, v in R])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(S, t):
    try: return float(at(S, t))
    except: return None
import json
# v2 windows: half-hourly supplier readings stored in the attributes of the 'previous accumulative consumption' sensor
pid = [r[0] for r in db.execute("select entity_id from states_meta where entity_id like 'sensor.octopus_energy_gas_%previous_accumulative_consumption_kwh'")]
if not pid: raise SystemExit('previous accumulative gas sensor not found')
HH = {}
for (js,) in db.execute("select a.shared_attrs from states s join states_meta m on s.metadata_id=m.metadata_id join state_attributes a on s.attributes_id=a.attributes_id "
                        "where m.entity_id=?", (pid[0],)):
    try: ch = json.loads(js).get('charges') or []
    except Exception: continue
    for c in ch:
        try:
            st0 = dt.datetime.fromisoformat(str(c['start'])).timestamp(); en = dt.datetime.fromisoformat(str(c['end'])).timestamp()
            kwh = c.get('consumption_kwh', c.get('consumption'))
            if kwh is not None: HH[st0] = (en, float(kwh))
        except Exception: pass
if not HH: raise SystemExit('no half-hourly charges found in the stored attributes')
ks_ = sorted(HH); print('half-hourly gas readings: %d, %s to %s' % (len(ks_), dt.datetime.fromtimestamp(ks_[0]).strftime('%a %d %b %H:%M'), dt.datetime.fromtimestamp(ks_[-1]).strftime('%a %d %b %H:%M')))
BU0 = mk(C + 'boiler_burner_on')
def burnfrac(a, b): return sum(1 for t in range(int(a), int(b), 60) if at(BU0, t) == 'on') / max((b - a) / 60, 1)
best = None
for off in (-86400, 0, 86400):
    xs = [(burnfrac(t + off, HH[t][0] + off), HH[t][1]) for t in ks_]
    xs = [p for p in xs if p[0] is not None]
    if len(xs) > 10:
        mx, my = st.mean(p[0] for p in xs), st.mean(p[1] for p in xs)
        cov = sum((p[0] - mx) * (p[1] - my) for p in xs); vx = sum((p[0] - mx) ** 2 for p in xs); vy = sum((p[1] - my) ** 2 for p in xs)
        r = cov / (vx * vy) ** 0.5 if vx and vy else 0
        print('   timing check: offset %+3d h  correlation with burner time r = %.2f' % (off // 3600, r))
        if best is None or r > best[1]: best = (off, r)
OFF = best[0]; print('   using offset %+d h' % (OFF // 3600))
W = [(t + OFF, HH[t][0] + OFF, HH[t][1]) for t in ks_]
BU, I5, I6, I7, RB = BU0, mk(C+'opto_in5_cylinder_left_valve_drive'), mk(C+'opto_in6_cylinder_right_valve_drive'), mk(C+'opto_in7_ufh_relay'), mk('binary_sensor.bdr_13_258561_active')
MF, MR, PU = mk('sensor.understairs_ufh_manifold_flow_temperature'), mk('sensor.understairs_ufh_manifold_return_temperature'), mk('binary_sensor.understairs_ufh_pump_running')
Z = ['dining_room', 'kitchen', 'family_room', 'lounge', 'hall', 'utility_room']; D = {z: mk('sensor.ufh_zone_demand_' + z) for z in Z}
def minute(t):
    on = lambda S: at(S, t) == 'on'
    l = on(I5); c = {'ufh': on(I7), 'rads': on(RB) and not l, 'left': l, 'right': on(I6)}
    burn = on(BU); kmin = 0.0; nz = 0
    if on(PU):
        a, b = f(MF, t), f(MR, t)
        if a is not None and b is not None: kmin = max(a - b, 0.0)
        nz = sum(1 for z in Z if (f(D[z], t) or 0) > 0)
    return burn, c, kmin, nz
# v3: regression over every half-hour. Per window: gas = k1*K.min(1 zone open) + k2*K.min(2+ zones) + r*rad burner-min + h*HW burner-min
X, Y, WN = [], [], []
for a, b, g in W:
    m = [minute(t) for t in range(int(a), int(b), 60)]
    x = [0.0, 0.0, 0.0, 0.0]
    for burn, c, kmin, nz in m:
        x[0 if nz <= 1 else 1] += kmin
        if burn and c['rads']: x[2] += 1
        if burn and (c['left'] or c['right']): x[3] += 1
    if sum(1 for q in m if q[0]) == 0 and g < 0.3 and sum(x) == 0: continue
    X.append(x); Y.append(g); WN.append((a, m))
def solve(X, Y):
    n = len(X[0]); A = [[sum(r[i] * r[j] for r in X) for j in range(n)] + [sum(r[i] * y for r, y in zip(X, Y))] for i in range(n)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(A[r][i])); A[i], A[p] = A[p], A[i]
        if abs(A[i][i]) < 1e-12: return None
        for r in range(n):
            if r != i:
                fct = A[r][i] / A[i][i]; A[r] = [u - fct * v for u, v in zip(A[r], A[i])]
    return [A[i][n] / A[i][i] for i in range(n)]
use = [i for i in range(4) if sum(1 for x in X if x[i] > 0) >= 5]
cs = solve([[x[i] for i in use] for x in X], Y) if use else None
co = [0.0] * 4
if cs:
    for i, c in zip(use, cs): co[i] = c
else: co = None
if not co: raise SystemExit('regression could not solve (not enough variety yet)')
print('\n== 1. Fit over %d half-hours (%s to %s)' % (len(X), dt.datetime.fromtimestamp(WN[0][0]).strftime('%d %b'), dt.datetime.fromtimestamp(WN[-1][0]).strftime('%d %b')))
print('   UFH, 1 zone open : %.4f kWh per K.min' % co[0]); print('   UFH, 2+ zones    : %.4f kWh per K.min' % co[1])
print('   Radiators        : %.1f kW while calling with burner on' % (co[2] * 60)); print('   Hot water        : %.1f kW while calling with burner on' % (co[3] * 60))
P = [sum(c * v for c, v in zip(co, x)) for x in X]
res = [abs(p - y) for p, y in zip(P, Y) if y > 1]
my = st.mean(Y); r2 = 1 - sum((p - y) ** 2 for p, y in zip(P, Y)) / sum((y - my) ** 2 for y in Y)
print('   fit: R2 = %.2f, median error on half-hours over 1 kWh = %.2f kWh (%.0f%%)' % (r2, st.median(res), 100 * st.median([abs(p - y) / y for p, y in zip(P, Y) if y > 1])))
# day-level check: predicted vs metered per day (errors should largely cancel)
dd = {}
for (a, m), p, y in zip(WN, P, Y):
    d = dt.datetime.fromtimestamp(a).date(); q = dd.setdefault(d, [0, 0]); q[0] += p; q[1] += y
print('   per-day predicted vs metered: ' + '  '.join('%s %+.0f%%' % (d.strftime('%d'), 100 * (q[0] - q[1]) / q[1]) for d, q in sorted(dd.items()) if q[1] > 20))
print('\n== 2. Per day: each half-hour split by predicted take, scaled to the metered gas (kWh). Time-share method in brackets')
out = {}
for (a, m), x, y in zip(WN, X, Y):
    d = dt.datetime.fromtimestamp(a).date(); o = out.setdefault(d, dict(ufh=0, rads=0, hw=0, ufh_t=0, rads_t=0, hw_t=0, un=0, tot=0)); o['tot'] += y
    parts = [co[0] * x[0] + co[1] * x[1], co[2] * x[2], co[3] * x[3]]; parts = [max(p, 0) for p in parts]; sp = sum(parts)
    if sp > 0:
        for k_, p in zip(('ufh', 'rads', 'hw'), parts): o[k_] += y * p / sp
    else: o['un'] += y
    bm = [q for q in m if q[0]]
    for burn, c, kmin, nz in bm:
        on = [n for n, v in c.items() if v]
        for n in on: o[{'ufh': 'ufh', 'rads': 'rads'}.get(n, 'hw') + '_t'] += y / len(bm) / len(on)
for d, o in sorted(out.items()):
    if o['tot'] < 20: continue
    print('   %s  meter %6.1f | UFH %5.1f (%5.1f) | Rads %5.1f (%5.1f) | HW %5.1f (%5.1f)%s' % (d.strftime('%a %d %b'), o['tot'], o['ufh'], o['ufh_t'],
          o['rads'], o['rads_t'], o['hw'], o['hw_t'], '  | unassigned %.1f' % o['un'] if o['un'] > 0.5 else ''))
