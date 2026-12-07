# reheatp.py - inlet pressure rise during each cylinder reheat, left vs right (read-only, ~10 days)
import sqlite3, time, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
now = time.time(); t0 = now - 11 * 86400
def ser(e):
    r = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, t0)) if s not in (None, 'unknown', 'unavailable')]
    return ([t for t, _ in r], [s for _, s in r])
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
def win(S, a, b): return [f(s) for t, s in zip(*S) if a <= t <= b and f(s) is not None]
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
CR = 'control_room_esp32_control_room_'
W = ser('binary_sensor.utility_room_esp32_utility_room_water_draw_active')
res = {}
for lbl, valve, pr, pk, tun, probe in (
        ('LEFT', 'in5_cylinder_left_valve_drive', 'cylinder_left_inlet_pressure', 'cylinder_left_inlet_pressure_peak_diag', 'tundish_left_running', 'sensor.dhw_07_045307_temperature'),
        ('RIGHT', 'in6_cylinder_right_valve_drive', 'cylinder_right_inlet_pressure', 'cylinder_right_inlet_pressure_peak_diag', 'tundish_right_running', 'sensor.dhw_07_040975_temperature')):
    V = ser('binary_sensor.' + CR + 'opto_' + valve); P = ser('sensor.' + CR + pr); PK = ser('sensor.' + CR + pk)
    T = ser('binary_sensor.' + CR + tun); BT = ser(probe)
    spans = []; on = None
    for t, s in zip(*V):
        if s == 'on' and on is None: on = t
        elif s == 'off' and on is not None: spans.append((on, t)); on = None
    print('\n=== %s cylinder reheats ===' % lbl)
    print('   start            min  before  peak(during+30min)  rise  peak_diag  after+30  bottom C  draws  tundish')
    rises = []
    for a, b in spans:
        if b - a < 300: continue
        before = win(P, a - 600, a); dur = win(P, a, b + 1800); pkd = win(PK, a, b + 1800); after = win(P, b + 1500, b + 1800)
        if not before or not dur: continue
        draws = sum(1 for t, s in zip(*W) if a <= t <= b and s == 'on')
        tev = [time.strftime('%H:%M', time.localtime(t)) for t, s in zip(*T) if a <= t <= b + 1800 and s == 'on']
        b0, b1 = f(at(BT, a)), f(at(BT, b + 60))
        rise = max(dur) - before[-1]
        if draws == 0: rises.append(rise)
        print('   %s %4.0f  %5.2f   %5.2f              %+5.2f  %8s  %7s  %s->%s  %4d  %s' % (time.strftime('%a %d %H:%M', time.localtime(a)), (b - a) / 60, before[-1], max(dur), rise,
              '%.2f' % max(pkd) if pkd else '-', '%.2f' % after[-1] if after else '-', b0, b1, draws, ', '.join(tev) or '-'))
    res[lbl] = rises
print('\n=== SUMMARY (reheats with no draws) ===')
for k, v in res.items():
    if v: print('   %-5s n=%d  median rise %+.2f bar  max %+.2f' % (k, len(v), st.median(v), max(v)))
