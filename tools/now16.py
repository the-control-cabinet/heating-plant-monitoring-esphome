# now16.py - read-only. (1) pressure settling since the 16:10 refill, (2) evening burns after the service vs the last 3 evenings, (3) zone 05 bedroom: does it warm when the radiators run at a 12 C setpoint?
import sqlite3, datetime as dt, bisect, json, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
CR = 'control_room_esp32_control_room_'
now = dt.datetime.now(); T = now.timestamp(); mid = now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
def hm(t): return dt.datetime.fromtimestamp(t).strftime('%H:%M')
def mk(e):
    R = db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id "
                   "where m.entity_id=? and s.state not in ('unknown','unavailable') order by 1", (e,)).fetchall()
    return ([t for t, _ in R], [v for _, v in R])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(S, t):
    try: return float(at(S, t))
    except: return None
P, RET, PUMP = mk('sensor.' + CR + 'boiler_system_pressure'), mk('sensor.' + CR + 'boiler_return_temperature'), mk('binary_sensor.understairs_ufh_pump_running')
BU, FL = mk('binary_sensor.' + CR + 'boiler_burner_on'), mk('sensor.' + CR + 'boiler_flow_temperature')
RAD = mk('binary_sensor.bdr_13_258561_active')
print('== 1. PRESSURE SETTLING since the 16:10 refill (corrected to 26 C return; UFH pump minutes in each 30 min)')
prev = None
for t in range(int(mid + 16.5 * 3600), int(T), 1800):
    p, r = f(P, t), f(RET, t)
    if p is None or r is None: continue
    c = p + 0.0027 * (26 - r); pm = sum(1 for x in range(t, t + 1800, 60) if at(PUMP, x) == 'on')
    print('   %s  raw %.3f ret %4.1f  corr %.3f  %s  pump %2d min' % (hm(t), p, r, c, '(%+.3f)' % (c - prev) if prev else '        ', pm)); prev = c
print('   note: hot-system corrections are rough; the 03:45 reading is the one that counts')
print('\n== 2. EVENING BURNS 16:30-20:30, today (post-service) vs the 3 previous evenings')
for d in range(3, -1, -1):
    a, b = mid - d * 86400 + 16.5 * 3600, min(mid - d * 86400 + 20.5 * 3600, T)
    burns = []; on = None
    for t, v in zip(*BU):
        if not a <= t <= b: continue
        if v == 'on': on = t
        elif v == 'off' and on: burns.append((on, t)); on = None
    L = [(y - x) / 60 for x, y in burns]
    dts = [f(FL, x + (y - x) / 2) - f(RET, x + (y - x) / 2) for x, y in burns if (y - x) > 300 and f(FL, x) is not None and f(RET, x) is not None]
    cond = sum(1 for t in range(int(a), int(b), 60) if at(BU, t) == 'on' and (f(RET, t) or 99) < 55)
    burnm = sum(1 for t in range(int(a), int(b), 60) if at(BU, t) == 'on')
    print('   %s: %2d burns, median %4.1f min, under 3 min %2d, burner %3d min, return < 55 C for %3.0f %% of it, mid-burn flow-return %s K' % (
        dt.datetime.fromtimestamp(a).strftime('%a %d'), len(L), st.median(L) if L else 0, sum(1 for x in L if x < 3), burnm,
        100 * cond / burnm if burnm else 0, '%.1f' % st.median(dts) if dts else '-'))
print('   (today includes the service catch-up and a forced radiator call: compare, do not conclude)')
print('\n== 3. ZONE 05 BEDROOM, last 7 days: temperature change in each radiator-relay run while its setpoint <= 15 C (valve should stay shut)')
R = db.execute("select s.last_updated_ts, a.shared_attrs from states s join states_meta m on s.metadata_id=m.metadata_id join state_attributes a "
               "on s.attributes_id=a.attributes_id where m.entity_id='climate.01_064696_05' and s.last_updated_ts>? order by 1", (T - 7 * 86400,)).fetchall()
TS = [t for t, _ in R]; A = [json.loads(j) for _, j in R]
def z(t, k):
    i = bisect.bisect_right(TS, t) - 1
    return A[i].get(k) if i >= 0 else None
on = None; rows = []
for t, v in zip(*RAD):
    if t < T - 7 * 86400: continue
    if v == 'on': on = t
    elif v == 'off' and on:
        if (t - on) > 900 and (z(on, 'temperature') or 99) <= 15:
            t0, t1, t2 = z(on, 'current_temperature'), z(t, 'current_temperature'), z(t + 3600, 'current_temperature')
            rows.append((on, t, t0, t1, t2))
        on = None
for on, t, t0, t1, t2 in rows[-15:]:
    print('   %s %s-%s (%3.0f min) room %s -> %s at end -> %s +1 h' % (dt.datetime.fromtimestamp(on).strftime('%a %d'), hm(on), hm(t), (t - on) / 60, t0, t1, t2))
d = [r[3] - r[2] for r in rows if r[2] is not None and r[3] is not None]
print('   runs: %d, median change during run %s K' % (len(d), '%+.2f' % st.median(d) if d else '-'))
print('   and with NO radiator run: median change per hour over setpoint-12 periods:', end=' ')
q = []
for i in range(len(TS) - 1):
    a_, b_ = TS[i], TS[i + 1]
    if (A[i].get('temperature') or 99) <= 15 and all(at(RAD, x) != 'on' for x in range(int(a_), int(b_), 300)) and b_ - a_ > 600:
        if A[i].get('current_temperature') is not None and A[i + 1].get('current_temperature') is not None:
            q.append((A[i + 1]['current_temperature'] - A[i]['current_temperature']) / ((b_ - a_) / 3600))
print('%+.2f K/h (n=%d)' % (st.median(q), len(q)) if q else '-')
