# mon7.py - Hall boost day (7 Dec 09:24-17:30): did the Hall heat, how hot did the manifold run, what did the boiler do (read-only)
import sqlite3, datetime as dt, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
D = dt.datetime(2026, 12, 7)
A = D.replace(hour=9, minute=24).timestamp(); B = min(D.replace(hour=17, minute=30).timestamp(), dt.datetime.now().timestamp())
T0 = A - 6 * 3600
def ser(e, t0=T0):
    r = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, t0)) if s not in (None, 'unknown', 'unavailable')]
    pre = db.execute("select s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts<? and s.state not in ('unknown','unavailable') order by s.last_updated_ts desc limit 1", (e, t0)).fetchone()
    if pre: r.insert(0, (t0, pre[0]))
    return ([t for t, _ in r], [s for _, s in r])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
hm = lambda t: dt.datetime.fromtimestamp(t).strftime('%H:%M')
HD = ser('sensor.ufh_zone_demand_hall')
OTH = {z: ser('sensor.ufh_zone_demand_' + z) for z in ('kitchen', 'dining_room', 'family_room', 'lounge', 'utility_room')}
REL = ser('binary_sensor.control_room_esp32_control_room_opto_in7_ufh_relay')
PU = ser('binary_sensor.understairs_ufh_pump_running')
MF = ser('sensor.understairs_ufh_manifold_flow_temperature')
MR = ser('sensor.understairs_ufh_manifold_return_temperature')
BF = ser('sensor.control_room_esp32_control_room_boiler_flow_temperature')
BU = ser('binary_sensor.control_room_esp32_control_room_boiler_burner_on')
P = ser('sensor.control_room_esp32_control_room_boiler_system_pressure')
R = ser('sensor.control_room_esp32_control_room_boiler_return_temperature')
HT = None
for (eid,) in db.execute("select entity_id from states_meta where entity_id like 'climate.%hall%' order by 1"):
    HT = (eid, db.execute("select s.last_updated_ts, a.shared_attrs from states s join states_meta m on s.metadata_id=m.metadata_id left join state_attributes a on s.attributes_id=a.attributes_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (eid, A)).fetchall()); break
print('boost window %s-%s  rows: hall %d, relay %d, pump %d, manifold flow %d, burner %d' % (hm(A), hm(B), len(HD[0]), len(REL[0]), len(PU[0]), len(MF[0]), len(BU[0])))

print('\n=== 1) Hall call vs UFH relay vs pump (minute grid) ===')
c = {}; oth_min = 0; t = A
while t < B:
    h = (f(at(HD, t)) or 0) > 0; r = at(REL, t) == 'on'; p = at(PU, t) == 'on'
    c[(h, r, p)] = c.get((h, r, p), 0) + 1
    if any((f(at(S, t)) or 0) > 0 for S in OTH.values()): oth_min += 1
    t += 60
tot = sum(c.values()) or 1
for (h, r, p), n in sorted(c.items(), key=lambda x: -x[1]):
    print('   Hall %-7s relay %-3s pump %-3s %5.1f h  %3.0f %%' % ('calling' if h else 'idle', 'on' if r else 'off', 'on' if p else 'off', n / 60, 100 * n / tot))
hall = sum(n for k, n in c.items() if k[0]); hr = sum(n for k, n in c.items() if k[0] and k[1]); hrp = sum(n for k, n in c.items() if k[0] and k[1] and k[2])
print('   Hall calling %.1f h; with the relay on %.1f h (%.0f %%); relay + pump %.1f h' % (hall / 60, hr / 60, 100 * hr / hall if hall else 0, hrp / 60))
print('   any other UFH zone calling: %.1f h' % (oth_min / 60))
hd = [f(s) for t, s in zip(*HD) if A <= t <= B and f(s) is not None]
if hd: print('   Hall demand: min %.0f %%, median %.0f %%, max %.0f %%' % (min(hd), st.median(hd), max(hd)))
if HT:
    import json
    temps = []
    for t, a in HT[1]:
        try: temps.append((t, json.loads(a).get('current_temperature')))
        except Exception: pass
    temps = [(t, v) for t, v in temps if v is not None]
    if temps: print('   %s: %.1f °C at %s -> %.1f °C at %s (max %.1f)' % (HT[0], temps[0][1], hm(temps[0][0]), temps[-1][1], hm(temps[-1][0]), max(v for _, v in temps)))

print('\n=== 2) Manifold flow while pumping ===')
bands = {55: 0, 60: 0, 65: 0}; pm = 0; ep = []; cur = None; t = A
while t < B:
    if at(PU, t) == 'on':
        v = f(at(MF, t)); pm += 1
        if v is not None:
            for k in bands:
                if v > k: bands[k] += 1
            if v > 60:
                if cur is None: cur = [t, t, v, f(at(BF, t))]
                cur[1] = t
                if v > cur[2]: cur[2] = v; cur[3] = f(at(BF, t))
            elif cur: ep.append(cur); cur = None
    elif cur: ep.append(cur); cur = None
    t += 30
if cur: ep.append(cur)
merged = []
for e in ep:
    if merged and e[0] - merged[-1][1] <= 180:
        m = merged[-1]; m[1] = e[1]
        if e[2] > m[2]: m[2], m[3] = e[2], e[3]
    else: merged.append(list(e))
ep = merged
print('   pumping %.1f h; above 55 °C %.0f %%, above 60 °C %.0f %%, above 65 °C %.0f %% of it' % (pm / 120, *(100 * bands[k] / pm if pm else 0 for k in (55, 60, 65))))
print('   episodes above 60 °C (gaps under 3 min merged): %d, total %.0f min' % (len(ep), sum((e - s) / 60 + 0.5 for s, e, _, _ in ep)))
for s, e, pk, bf in ep[:25]:
    print('     %s-%s  %3.0f min  peak %.1f °C  (boiler flow %s)' % (hm(s), hm(e), (e - s) / 60 + 0.5, pk, '%.0f' % bf if bf else '-'))
mx = max(((f(s), t) for t, s in zip(*MF) if A <= t <= B and f(s) is not None and f(s) <= 90), default=None)
if mx: print('   max manifold flow %.1f °C at %s' % (mx[0], hm(mx[1])))
dts = [f(at(MF, t)) - f(at(MR, t)) for t in range(int(A), int(B), 60) if at(PU, t) == 'on' and f(at(MF, t)) is not None and f(at(MR, t)) is not None]
if dts: print('   flow-return ΔT while pumping: median %.1f K, 90th pct %.1f K' % (st.median(dts), sorted(dts)[int(len(dts) * 0.9)]))

print('\n=== 3) Boiler ===')
burns = []; on = None
for t, s in zip(*BU):
    if t < A or t > B: continue
    if s == 'on' and on is None: on = t
    elif s == 'off' and on is not None: burns.append((on, t)); on = None
dur = [(b - a) / 60 for a, b in burns]
if dur: print('   burns %d, median %.1f min, under 3 min %d, total %.1f h' % (len(dur), st.median(dur), sum(d < 3 for d in dur), sum(dur) / 60))
bfl = [f(s) for t, s in zip(*BF) if A <= t <= B and f(s) is not None]
if bfl: print('   boiler flow max %.1f °C, median %.1f °C' % (max(bfl), st.median(bfl)))

print('\n=== 4) Pressure through the day (hot, so only a rough guide) ===')
for h in range(6, 19):
    t = D.replace(hour=h).timestamp()
    if t > dt.datetime.now().timestamp(): break
    p, r = f(at(P, t)), f(at(R, t))
    if p is not None and r is not None: print('   %02d:00  %.3f bar at return %.1f °C  (corrected %.3f)' % (h, p, r, p + 0.0027 * (26 - r)))

print('\n=== 5) Christmas plugs: HA state changes around each switch time (Sun 22:30, Mon 07:00, sunrise, sunset) ===')
wins = [('Sun 22:30 off', dt.datetime(2026, 12, 6, 22, 25)), ('Mon 07:00 on', dt.datetime(2026, 12, 7, 6, 55)), ('Mon sunrise off', dt.datetime(2026, 12, 7, 8, 3)), ('Mon sunset on', dt.datetime(2026, 12, 7, 15, 40))]
plugs = [e for (e,) in db.execute("select entity_id from states_meta where entity_id like 'switch.sonoff_iplug_%' order by 1")]
for name, w in wins:
    a = w.timestamp(); b = a + 15 * 60
    if a > dt.datetime.now().timestamp(): continue
    print('   %s:' % name)
    for e in plugs:
        ch = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts between ? and ? order by 1", (e, a, b))]
        if ch: print('     %-40s %s' % (e.split('.')[1], ', '.join('%s %s' % (dt.datetime.fromtimestamp(t).strftime('%H:%M:%S'), s) for t, s in ch)))
    quiet = [e.split('sonoff_iplug_')[1] for e in plugs if not db.execute("select 1 from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts between ? and ? limit 1", (e, a, b)).fetchone()]
    if quiet: print('     no change logged: ' + ', '.join(quiet))
