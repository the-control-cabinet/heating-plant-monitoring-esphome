# tundish2.py - read-only. Fine detail of each right-tundish event in HA history: every wet/running edge, pressure each minute, what else was happening.
import sqlite3, datetime as dt, bisect
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
CR = 'control_room_esp32_control_room_'
def hms(t): return dt.datetime.fromtimestamp(t).strftime('%H:%M:%S')
def mk(e):
    R = db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id "
                   "where m.entity_id=? order by 1", (e,)).fetchall()
    return ([t for t, _ in R], [v for _, v in R])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(x):
    try: return '%.2f' % float(x)
    except: return '-'
W, RU = mk('binary_sensor.' + CR + 'tundish_right_wet'), mk('binary_sensor.' + CR + 'tundish_right_running')
P, PL = mk('sensor.' + CR + 'cylinder_right_inlet_pressure'), mk('sensor.' + CR + 'cylinder_left_inlet_pressure')
IN6 = mk('binary_sensor.' + CR + 'opto_in6_cylinder_right_valve_drive')
OUT = mk('sensor.' + CR + 'hot_water_cylinder_right_outlet_temperature')
starts = [t for t, v, p in zip(W[0], W[1], [None] + W[1][:-1]) if v == 'on' and p != 'on']
for s in starts:
    a, b = s - 15 * 60, s + 45 * 60
    print('\n==== event starting %s' % dt.datetime.fromtimestamp(s).strftime('%a %d %b %H:%M:%S'))
    print('   wet edges    :', ' '.join('%s=%s' % (hms(t), v) for t, v in zip(*W) if a <= t <= b))
    print('   running edges:', ' '.join('%s=%s' % (hms(t), v) for t, v in zip(*RU) if a <= t <= b))
    print('   right reheat (IN6) edges in window:', ' '.join('%s=%s' % (hms(t), v) for t, v in zip(*IN6) if a - 3600 <= t <= b) or 'none (last %s)' % at(IN6, a))
    print('   minute  rightP  leftP  outletC  wet run')
    for t in range(int(a), int(b), 120):
        print('   %s  %s   %s   %s   %s %s' % (hms(t)[:5], f(at(P, t)), f(at(PL, t)), f(at(OUT, t)), at(W, t), at(RU, t)))
