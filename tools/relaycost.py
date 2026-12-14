# relaycost.py - read-only. What would making the downstairs UFH BDR91 a boiler relay cost? It would then also switch on during every
# right-cylinder reheat (as the upstairs radiator relay does on left reheats). Checks: how often/long right reheats run, and whether the
# manifold pump runs without any underfloor zone asking for heat (i.e. is the pump driven by the HCC80R zones or by the relay/valve).
import sqlite3, datetime as dt, bisect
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
    except: return 0.0
I6, I7, PU = mk(C + 'opto_in6_cylinder_right_valve_drive'), mk(C + 'opto_in7_ufh_relay'), mk('binary_sensor.understairs_ufh_pump_running')
Z = ['dining_room', 'kitchen', 'family_room', 'lounge', 'hall', 'utility_room']; D = {z: mk('sensor.ufh_zone_demand_' + z) for z in Z}
t0 = dt.datetime(2026, 12, 3).timestamp(); t1 = dt.datetime.now().timestamp()
spells = []; on = None
for t, v in zip(*I6):
    if t < t0: continue
    if v == 'on' and on is None: on = t
    elif v != 'on' and on is not None: spells.append((on, t)); on = None
days = (t1 - t0) / 86400
print('== 1. Right cylinder reheats since 3 Dec: %d (%.1f/day), median %.0f min, total %.1f h' % (len(spells), len(spells) / days,
      sorted((b - a) / 60 for a, b in spells)[len(spells) // 2] if spells else 0, sum(b - a for a, b in spells) / 3600))
ufh_on = pump_on = pump_nozone = 0; tot = 0
for a, b in spells:
    for t in range(int(a), int(b), 60):
        tot += 1
        if at(I7, t) == 'on': ufh_on += 1
        if at(PU, t) == 'on':
            pump_on += 1
            if not any(f(D[z], t) > 0 for z in Z): pump_nozone += 1
print('   during reheats today as-is: UFH relay on %.0f%% of minutes, manifold pump on %.0f%%, pump on with NO zone asking %d min' % (
      100 * ufh_on / max(tot, 1), 100 * pump_on / max(tot, 1), pump_nozone))
print('   -> as a boiler relay the UFH relay would be on ~100%% of reheat minutes: an extra %.1f h/day of UFH valve open' % ((tot - ufh_on) / 60 / days))
pm = pn = rn = rz = 0
for t in range(int(t0), int(t1), 60):
    z = any(f(D[x], t) > 0 for x in Z); p = at(PU, t) == 'on'; r = at(I7, t) == 'on'
    if p: pm += 1; pn += (not z)
    if r and not z: rn += 1
    if z and not p: rz += 1
print('\n== 2. Is the manifold pump driven by the zones (HCC80R) or by the UFH relay/valve? (all minutes since 3 Dec)')
print('   pump on: %.1f h, of which with NO zone asking: %.1f h (%.0f%%)' % (pm / 60, pn / 60, 100 * pn / max(pm, 1)))
print('   UFH relay on with NO zone asking: %.1f h (phantom calls)   zone asking but pump off: %.1f h' % (rn / 60, rz / 60))
print('   -> pump-with-no-zone near 0 = pump follows the zones, so a relay change would NOT run the pump on right reheats.')
