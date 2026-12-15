# relaylag.py - read-only. How late HA sees each BDR91 switch, measured against the hard-wired opto inputs (the real valve/boiler drive),
# before vs after the 14 Dec 15:40 hot water relay remount. Uses HA history only (no packet log).
import sqlite3, datetime as dt, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
CR = 'binary_sensor.control_room_esp32_control_room_'
def mk(e):
    R = db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.state in ('on','off') order by 1", (e,)).fetchall()
    out = []; last = None
    for t, v in R:
        if v != last: out.append((t, v)); last = v
    return out
PAIRS = [('right HW 13:036609 (moved)', 'binary_sensor.bdr_13_036609_active', CR + 'opto_in6_cylinder_right_valve_drive'),
         ('left HW 13:073145 (moved)', 'binary_sensor.bdr_13_073145_active', CR + 'opto_in5_cylinder_left_valve_drive'),
         ('UFH 13:039497', 'binary_sensor.bdr_13_039497_active', CR + 'opto_in7_ufh_relay')]
CUT = dt.datetime(2026, 12, 14, 15, 40).timestamp()
for name, rel, opto in PAIRS:
    R, O = mk(rel), mk(opto)
    rt = [t for t, _ in R]
    res = {'before': [], 'after': []}
    for t, v in O:
        i = bisect.bisect_left(rt, t - 120)
        lag = None
        for j in range(i, len(R)):
            if R[j][0] > t + 3 * 3600: break
            if R[j][1] == v: lag = (R[j][0] - t) / 60; break
        res['before' if t < CUT else 'after'].append((v, lag))
    print('\n%s   (opto edges: %d)' % (name, len(O)))
    for k, L in res.items():
        for edge in ('on', 'off'):
            l = [x for v, x in L if v == edge]; got = [x for x in l if x is not None]
            if not l: continue
            print('   %-6s %-3s n=%3d  median lag %5s min  >5 min: %3d  >30 min: %3d  not seen within 3 h: %3d' % (k, edge, len(l),
                  '%.1f' % st.median(got) if got else '-', sum(1 for x in got if x > 5), sum(1 for x in got if x > 30), len(l) - len(got)))
    for t, v in O:
        if t >= CUT: 
            i = bisect.bisect_left(rt, t - 120); lag = next(((R[j][0] - t) / 60 for j in range(i, len(R)) if R[j][1] == v and R[j][0] <= t + 3 * 3600), None)
            print('     after: %s %-3s -> HA %s' % (dt.datetime.fromtimestamp(t).strftime('%a %H:%M'), v, ('%+.1f min' % lag) if lag is not None else 'NOT SEEN'))
