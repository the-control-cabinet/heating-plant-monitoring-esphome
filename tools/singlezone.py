# singlezone.py - read-only. What single-zone underfloor firing costs (F22): per day, underfloor burner minutes by number of
# zones open, gas (supplier half-hourly gas spread over that half-hour's burner minutes), £, burner starts, mean burn, manifold gap.
import sqlite3, datetime as dt, bisect, json, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
C = 'binary_sensor.control_room_esp32_control_room_'; RATE = 0.08526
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
pid = [r[0] for r in db.execute("select entity_id from states_meta where entity_id like 'sensor.octopus_energy_gas_%previous_accumulative_consumption_kwh'")]
HH = {}
for (js,) in db.execute("select a.shared_attrs from states s join states_meta m on s.metadata_id=m.metadata_id join state_attributes a on s.attributes_id=a.attributes_id where m.entity_id=?", (pid[0],)):
    try:
        for c in json.loads(js).get('charges') or []:
            HH[dt.datetime.fromisoformat(str(c['start'])).timestamp()] = float(c.get('consumption_kwh', c.get('consumption')))
    except Exception: pass
BU, I5, I6, I7, RB = mk(C+'boiler_burner_on'), mk(C+'opto_in5_cylinder_left_valve_drive'), mk(C+'opto_in6_cylinder_right_valve_drive'), mk(C+'opto_in7_ufh_relay'), mk('binary_sensor.bdr_13_258561_active')
MF, MR = mk('sensor.understairs_ufh_manifold_flow_temperature'), mk('sensor.understairs_ufh_manifold_return_temperature')
Z = ['dining_room', 'kitchen', 'family_room', 'lounge', 'hall', 'utility_room']; D = {z: mk('sensor.ufh_zone_demand_' + z) for z in Z}
band = lambda n: '1 zone' if n == 1 else ('2-3 zones' if n <= 3 else '4+ zones')
out = {}
for t0 in sorted(HH):
    mins = range(int(t0), int(t0) + 1800, 60)
    bm = [t for t in mins if at(BU, t) == 'on']
    if not bm: continue
    per = HH[t0] / len(bm)
    d = dt.datetime.fromtimestamp(t0).date()
    for t in bm:
        if at(I7, t) != 'on': continue
        l = at(I5, t) == 'on'; others = (at(RB, t) == 'on' and not l) or l or at(I6, t) == 'on'
        nz = sum(1 for z in Z if (f(D[z], t) or 0) > 0)
        if nz == 0: continue
        key = band(nz) + (' +other' if others else '')
        o = out.setdefault(d, {}).setdefault(key, dict(m=0, g=0.0, starts=0, gap=[]))
        o['m'] += 1; o['g'] += per if not others else per / 2
        if at(BU, t - 60) != 'on': o['starts'] += 1
        a, b = f(MF, t), f(MR, t)
        if a is not None and b is not None: o['gap'].append(a - b)
print('Underfloor burner time by zones open (UFH alone; "+other" = radiators/hot water calling too, half the gas counted)')
print('%-10s %-18s %6s %7s %6s %7s %9s %7s' % ('day', 'band', 'min', 'kWh', '£', 'starts', 'avg burn', 'gap K'))
tot = {}
for d in sorted(out):
    for k in sorted(out[d]):
        o = out[d][k]
        if o['m'] < 5: continue
        print('%-10s %-18s %6d %7.1f %6.2f %7d %8.1fm %7s' % (d.strftime('%a %d'), k, o['m'], o['g'], o['g'] * RATE, o['starts'],
              o['m'] / max(o['starts'], 1), '%.1f' % st.mean(o['gap']) if o['gap'] else '-'))
        q = tot.setdefault(k, [0, 0.0, 0]); q[0] += o['m']; q[1] += o['g']; q[2] += o['starts']
    print()
days = len([d for d in out if out[d]])
print('== Totals over %d days with underfloor running' % days)
for k, (m, g, s) in sorted(tot.items()):
    print('   %-18s %5.1f h  %6.1f kWh  £%6.2f  (£%.2f/day)  starts %d, avg burn %.1f min' % (k, m / 60, g, g * RATE, g * RATE / max(days, 1), s, m / max(s, 1)))
