# burnend.py - read-only. Why do burns end? For every burn (burner on -> off) since 3 Dec: what was calling, how long it lasted,
# boiler flow / return pipe temperature at switch-off. Burns ending near the flow setpoint (65) = boiler hit its target (load too
# small or too little flow through the boiler); burns ending well below = the call ended (thermostat/relay switched off).
import sqlite3, datetime as dt, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
C = 'control_room_esp32_control_room_'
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
BU = mk('binary_sensor.' + C + 'boiler_burner_on'); FL, RT = mk('sensor.' + C + 'boiler_flow_temperature'), mk('sensor.' + C + 'boiler_return_temperature')
I5, I6, I7, RB = mk('binary_sensor.' + C + 'opto_in5_cylinder_left_valve_drive'), mk('binary_sensor.' + C + 'opto_in6_cylinder_right_valve_drive'), mk('binary_sensor.' + C + 'opto_in7_ufh_relay'), mk('binary_sensor.bdr_13_258561_active')
Z = ['dining_room', 'kitchen', 'family_room', 'lounge', 'hall', 'utility_room']; D = {z: mk('sensor.ufh_zone_demand_' + z) for z in Z}
t_start = dt.datetime(2026, 12, 3).timestamp()
burns = []; on = None
for t, v in zip(*BU):
    if t < t_start: continue
    if v == 'on' and on is None: on = t
    elif v != 'on' and on is not None: burns.append((on, t)); on = None
def cls(t):
    l = at(I5, t) == 'on'; u = at(I7, t) == 'on'; r = at(RB, t) == 'on' and not l; h = l or at(I6, t) == 'on'
    if u and not (r or h):
        n = sum(1 for z in Z if (f(D[z], t) or 0) > 0)
        return 'UFH alone, ' + ('1 zone' if n <= 1 else ('2-3 zones' if n <= 3 else '4+ zones'))
    if u: return 'UFH + other'
    if r and not h: return 'radiators alone'
    if h and not r: return 'hot water alone'
    if r and h: return 'radiators + hot water'
    return 'no call seen'
G = {}
for a, b in burns:
    t = b - 5; k = cls(t)
    still = (at(I7, b + 30) == 'on') if k.startswith('UFH') else None   # call still on 30 s after the burner stopped?
    G.setdefault(k, []).append(((b - a) / 60, f(FL, b), f(RT, b), at(I7, b + 30) == 'on' or at(RB, b + 30) == 'on' or at(I5, b + 30) == 'on' or at(I6, b + 30) == 'on'))
print('Burns since 3 Dec: %d' % len(burns))
print('%-24s %5s %8s %9s %9s %9s %13s' % ('calling at switch-off', 'burns', 'med min', 'flow off', 'ret off', 'flow-ret', 'call still on'))
for k in sorted(G, key=lambda k: -len(G[k])):
    v = G[k]; fl = [x[1] for x in v if x[1] is not None]; rt = [x[2] for x in v if x[2] is not None]; dl = [x[1] - x[2] for x in v if x[1] is not None and x[2] is not None]
    print('%-24s %5d %8.1f %9.1f %9.1f %9.1f %12.0f%%' % (k, len(v), st.median([x[0] for x in v]), st.median(fl) if fl else 0, st.median(rt) if rt else 0,
          st.median(dl) if dl else 0, 100 * sum(1 for x in v if x[3]) / len(v)))
print('\n"call still on" = a circuit was still calling 30 s after the burner stopped, i.e. the BOILER ended the burn (reached its flow target),')
print('not the thermostat. High % with short burns = the boiler cannot turn down far enough for that load (min output 6.1 kW) or sees too little flow.')
