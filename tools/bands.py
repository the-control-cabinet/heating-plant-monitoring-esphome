# bands.py - HCC80R supply current bands vs relay / zones / actuators (read-only, last 48 h)
import sqlite3, time, bisect
from collections import Counter, defaultdict
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
t0 = time.time() - 2 * 86400
def ser(e):
    r = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, t0)) if s not in (None, 'unknown', 'unavailable')]
    return ([t for t, _ in r], [s for _, s in r])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
I = ser('sensor.understairs_ufh_controller_supply_current')
R = ser('binary_sensor.control_room_esp32_control_room_opto_in7_ufh_relay')
FL = ser('sensor.understairs_ufh_manifold_flow_temperature')
zn = ('kitchen', 'dining_room', 'family_room', 'lounge', 'hall', 'utility_room')
Z = {z: ser('sensor.ufh_zone_demand_' + z) for z in zn}
loops = {'kitchen': 2, 'dining_room': 1, 'family_room': 2, 'lounge': 2, 'hall': 1, 'utility_room': 1}
print('current readings:', len(I[0]))
# 1) histogram in 0.02 A bins
h = Counter(round(f(v) / 0.02) * 0.02 for v in I[1] if f(v) is not None)
print('\n1) histogram (A: count)')
for k in sorted(h): print('  %.2f  %5d  %s' % (k, h[k], '#' * min(60, h[k] // 5)))
# 2) bands by relay state and actuators demanded
g = defaultdict(list)
for t, v in zip(*I):
    a = f(v)
    if a is None: continue
    rel = at(R, t)
    act = sum(loops[z] for z in zn if (f(at(Z[z], t)) or 0) > 0)
    g[(rel, act)].append(a)
print('\n2) relay / actuators demanded -> n, min, median, max (A)')
for k in sorted(g, key=lambda k: (str(k[0]), k[1])):
    v = sorted(g[k]); print('  relay %-4s actuators %d -> %4d  %.3f  %.3f  %.3f' % (k[0], k[1], len(v), v[0], v[len(v) // 2], v[-1]))
# 3) readings >= 0.20 A with relay off: how long after a zone demand change, and does flow temp rise?
print('\n3) >= 0.20 A with UFH relay off (would show as "pump running")')
chg = sorted(t for z in zn for t, _ in zip(*Z[z]))
n = 0
for t, v in zip(*I):
    a = f(v)
    if a is None or a < 0.20 or at(R, t) != 'off': continue
    n += 1
    if n <= 40:
        j = bisect.bisect_right(chg, t) - 1
        since = (t - chg[j]) / 60 if j >= 0 else -1
        f0, f5 = f(at(FL, t)), f(at(FL, t + 300))
        print('  %s  %.3f A  zones %d  last demand change %.1f min before  flow %s -> %s (+5 min)' % (time.strftime('%a %H:%M:%S', time.localtime(t)), a,
              sum(1 for z in zn if (f(at(Z[z], t)) or 0) > 0), since, f0, f5))
print('  total', n)
# 4) the short dips inside relay-on periods: current during them
print('\n4) dips below 0.20 A while relay on (lengths and min current)')
dips = []; s = None; lo = 9
for t, v in zip(*I):
    a = f(v)
    if a is None: continue
    if at(R, t) == 'on' and a < 0.20:
        if s is None: s, lo = t, a
        lo = min(lo, a)
    elif s is not None:
        dips.append((s, t - s, lo)); s = None
for d in dips[:40]: print('  %s  %5.0f s  min %.3f A' % (time.strftime('%a %H:%M:%S', time.localtime(d[0])), d[1], d[2]))
print('  total', len(dips))
