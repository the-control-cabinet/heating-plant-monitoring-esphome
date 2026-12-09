# tue8.py - block 2 day 1 (8 Dec): who calls when the manifold overshoots without the Hall,
# the Hall's stale demand this morning, and the transducer's drift with the handle shut (read-only)
import sqlite3, datetime as dt, bisect
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
D = dt.datetime(2026, 12, 8); A = D.timestamp(); NOW = dt.datetime.now().timestamp()
def ser(e, t0=A - 6 * 3600):
    r = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, t0)) if s not in (None, 'unknown', 'unavailable')]
    return ([t for t, _ in r], [s for _, s in r])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
hm = lambda t: dt.datetime.fromtimestamp(t).strftime('%H:%M')
ZN = ['hall', 'kitchen', 'dining_room', 'family_room', 'lounge', 'utility_room']
Z = {z: ser('sensor.ufh_zone_demand_' + z) for z in ZN}
PU = ser('binary_sensor.understairs_ufh_pump_running'); REL = ser('binary_sensor.control_room_esp32_control_room_opto_in7_ufh_relay')
MF = ser('sensor.understairs_ufh_manifold_flow_temperature'); MR = ser('sensor.understairs_ufh_manifold_return_temperature')
BF = ser('sensor.control_room_esp32_control_room_boiler_flow_temperature')
TP = ser('sensor.understairs_ufh_manifold_pressure')
print('rows: ' + ', '.join('%s %d' % (z, len(Z[z][0])) for z in ZN) + ', pump %d, flow %d, transducer %d' % (len(PU[0]), len(MF[0]), len(TP[0])))

print('\n=== 1) Overshoot without the Hall: each episode above 60 °C while pumping, and which zones were asking ===')
ep = []; cur = None; t = A
while t < NOW:
    v = f(at(MF, t))
    if at(PU, t) == 'on' and v is not None and v > 60:
        if cur is None: cur = [t, t, v]
        cur[1] = t; cur[2] = max(cur[2], v)
    elif cur and t - cur[1] > 180: ep.append(cur); cur = None
    t += 30
if cur: ep.append(cur)
for s, e, pk in ep:
    calling = [z for z in ZN if (f(at(Z[z], s + 30)) or 0) > 0]
    print('  %s-%s %3.0f min  peak %.1f °C  boiler flow %s  zones asking: %s' % (hm(s), hm(e), (e - s) / 60 + 0.5, pk,
          '%.0f' % f(at(BF, s + 30)) if f(at(BF, s + 30)) else '-', ', '.join(calling) if calling else 'none reported (stale demand?)'))
n1 = sum(1 for s, e, pk in ep if len([z for z in ZN if (f(at(Z[z], s + 30)) or 0) > 0]) <= 1)
print('  %d episodes, %d with one zone (or none) asking' % (len(ep), n1))

print('\n=== 2) Pumping time by number of zones asking (how flow through the mixer relates to overshoot) ===')
b = {}; t = A
while t < NOW:
    if at(PU, t) == 'on':
        k = min(sum(1 for z in ZN if (f(at(Z[z], t)) or 0) > 0), 3); v = f(at(MF, t))
        d = b.setdefault(k, [0, 0])
        d[0] += 1
        if v is not None and v > 60: d[1] += 1
    t += 60
for k in sorted(b):
    print('  %s zone%s asking: pumping %.1f h, above 60 °C %.0f %% of it' % ('3+' if k == 3 else k, '' if k == 1 else 's', b[k][0] / 60, 100 * b[k][1] / b[k][0] if b[k][0] else 0))

print('\n=== 3) Hall demand this morning (stale until 10:16?) ===')
for t, s in zip(*Z['hall']):
    if D.replace(hour=5).timestamp() <= t <= D.replace(hour=11).timestamp(): print('  %s  Hall demand %s %%' % (dt.datetime.fromtimestamp(t).strftime('%H:%M:%S'), s))

print('\n=== 4) Transducer with the drain cock handle shut: hourly, against the manifold return temperature ===')
for h in range(0, 24):
    t = D.replace(hour=h).timestamp()
    if t > NOW: break
    v = f(at(TP, t)); r = f(at(MR, t))
    if v is not None: print('  %02d:00  %.3f bar   manifold return %s °C' % (h, v, '%.1f' % r if r is not None else '-'))
ch = [(t, f(s)) for t, s in zip(*TP) if t >= A and f(s) is not None]
steps = [(t, b_ - a_) for (t0, a_), (t, b_) in zip(ch, ch[1:]) if abs(b_ - a_) >= 0.008]
print('  changes of 0.008 bar or more in one update: %d %s' % (len(steps), ', '.join('%s %+.3f' % (hm(t), d) for t, d in steps[:12])))
print('  (smooth drift with temperature = zero drift; sudden steps = water getting past the handle)')
