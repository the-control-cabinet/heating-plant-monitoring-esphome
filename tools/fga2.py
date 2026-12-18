# fga2.py - read-only. Service afternoon 13:30-17:30: radiator call, every burn, clamp current, flow temp - to place the flue-gas reading.
import sqlite3, datetime as dt, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
CR = 'control_room_esp32_control_room_'
mid = dt.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
a, b = mid + 13.5 * 3600, mid + 17.5 * 3600
def hm(t): return dt.datetime.fromtimestamp(t).strftime('%H:%M:%S')
def mk(e):
    R = db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id "
                   "where m.entity_id=? and s.state not in ('unknown','unavailable') order by 1", (e,)).fetchall()
    return ([t for t, _ in R], [v for _, v in R])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
RAD, IN1, IN5, IN6, IN7 = (mk('binary_sensor.bdr_13_258561_active'),) + tuple(mk('binary_sensor.' + CR + 'opto_' + x) for x in
    ('in1_boiler_call', 'in5_cylinder_left_valve_drive', 'in6_cylinder_right_valve_drive', 'in7_ufh_relay'))
BU, FL, C, P = mk('binary_sensor.' + CR + 'boiler_burner_on'), mk('sensor.' + CR + 'boiler_flow_temperature'), mk('sensor.' + CR + 'boiler_current'), mk('sensor.' + CR + 'boiler_system_pressure')
for n, S in (('radiator relay', RAD), ('boiler call IN1', IN1), ('UFH IN7', IN7), ('left HW IN5', IN5), ('right HW IN6', IN6)):
    print('%-16s' % n, ' '.join('%s=%s' % (hm(t)[:5], v) for t, v in zip(*S) if a <= t <= b) or 'no change (%s)' % at(S, a))
print('\nburns:')
on = None
for t, v in zip(*BU):
    if not a <= t <= b: continue
    if v == 'on': on = t
    elif v == 'off' and on:
        cs = [float(x) for tt, x in zip(*C) if on + 30 <= tt <= t]
        print('   %s -> %s %5.1f min | clamp median %s max %s | flow %s -> %s | pressure %s' % (hm(on), hm(t)[:5], (t - on) / 60,
              '%.3f' % st.median(cs) if cs else '-', '%.3f' % max(cs) if cs else '-', at(FL, on), at(FL, t), at(P, on)))
        on = None
if on: print('   %s -> still on' % hm(on))
