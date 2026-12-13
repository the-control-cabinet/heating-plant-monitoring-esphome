# primary.py [HH:MM] (v2: carries each entity's last state into the window) - first look at the new UFH primary flow probe against the rest of the plant.
import sqlite3, sys, datetime as dt, bisect
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
now = dt.datetime.now()
h, m = (sys.argv[1] if len(sys.argv) > 1 else '19:00').split(':')
A = now.replace(hour=int(h), minute=int(m), second=0, microsecond=0).timestamp(); B = now.timestamp()
CR = 'control_room_esp32_control_room_'
E = {'prim': 'sensor.understairs_ufh_primary_flow_temperature', 'mflow': 'sensor.understairs_ufh_manifold_flow_temperature',
     'mret': 'sensor.understairs_ufh_manifold_return_temperature', 'bflow': 'sensor.' + CR + 'boiler_flow_temperature',
     'bret': 'sensor.' + CR + 'boiler_return_temperature', 'pump': 'binary_sensor.understairs_ufh_pump_running',
     'in7': 'binary_sensor.' + CR + 'opto_in7_ufh_relay', 'burn': 'binary_sensor.' + CR + 'boiler_burner_on',
     'in8': 'binary_sensor.' + CR + 'opto_in8_radiator_relay', 'in5': 'binary_sensor.' + CR + 'opto_in5_cylinder_left_valve_drive',
     'in6': 'binary_sensor.' + CR + 'opto_in6_cylinder_right_valve_drive', 'zmax': 'sensor.ufh_zone_demand_max'}
def rows(e):
    q = "select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.state not in ('unknown','unavailable') "
    before = db.execute(q + "and s.last_updated_ts < ? order by 1 desc limit 1", (e, A)).fetchall()   # state carried into the window
    return before + db.execute(q + "and s.last_updated_ts between ? and ? order by 1", (e, A, B)).fetchall()
R = {k: rows(v) for k, v in E.items()}
for k in E:
    if not R[k]: print('NO DATA:', E[k])
first = db.execute("select min(s.last_updated_ts), count(*) from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=?", (E['prim'],)).fetchone()
if first[0]: print('primary entity: first row ever', dt.datetime.fromtimestamp(first[0]).strftime('%d %b %H:%M'), '| rows', first[1])
def at(k, t):
    ts = [x for x, _ in R[k]]; i = bisect.bisect_right(ts, t) - 1
    return R[k][i][1] if i >= 0 else None
def f(k, t):
    v = at(k, t)
    try: return float(v)
    except: return None
def b(k, t): return 1 if at(k, t) == 'on' else 0
print('\ntime   prim  mflow  mret  bflow  bret  pump in7 burn in8 in5 in6 zmax  mixfrac')
t = A; mix = []; vlb = []; loss = []
while t <= B:
    p, mf, mr, bf = f('prim', t), f('mflow', t), f('mret', t), f('bflow', t)
    fr = None
    if None not in (p, mf, mr) and b('pump', t) and p - mr >= 5: fr = (mf - mr) / (p - mr); mix.append(fr)
    if None not in (p, mr) and not b('in7', t) and b('burn', t) and (b('in8', t) or b('in5', t) or b('in6', t)): vlb.append(p - mr)
    if None not in (p, bf) and b('in7', t) and b('burn', t): loss.append(bf - p)
    if int((t - A) / 60) % 2 == 0:
        print(dt.datetime.fromtimestamp(t).strftime('%H:%M'), ' '.join('%5s' % ('-' if f(k, t) is None else '%.1f' % f(k, t)) for k in ('prim', 'mflow', 'mret', 'bflow', 'bret')),
              '  ', '   '.join(str(b(k, t)) for k in ('pump', 'in7', 'burn', 'in8', 'in5', 'in6')), '%5s' % (at('zmax', t) or '-'), '' if fr is None else '%.2f' % fr)
    t += 60
def st(x): return 'n=%d min %.2f median %.2f max %.2f' % (len(x), min(x), sorted(x)[len(x)//2], max(x)) if x else 'n=0'
print('\nmixing fraction (pump on, primary >= 5 K above return): ', st(mix))
print('boiler flow - primary (UFH relay + burner on), K:       ', st(loss))
print('primary - manifold return while OTHER circuits fire, K: ', st(vlb), ' (rising = UFH zone valve passing)')
