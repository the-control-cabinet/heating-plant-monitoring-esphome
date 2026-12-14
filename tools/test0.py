# test0.py - cold-day verdict: Sat 03:45 vs Sun 03:45 (downstairs Heating Off Fri 22:41 -> Sun 03:50).
import sqlite3, datetime as dt, bisect, json
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
CR = 'control_room_esp32_control_room_'
def mk(e):
    R = db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id "
                   "where m.entity_id=? and s.state not in ('unknown','unavailable') order by 1", (e,)).fetchall()
    return ([t for t, _ in R], [v for _, v in R])
def f(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    try: return float(S[1][i]) if i >= 0 else None
    except: return None
def avg(S, t, w=900):
    v = [f(S, x) for x in range(int(t - w), int(t + w) + 1, 60)]; v = [x for x in v if x is not None]
    return sum(v) / len(v) if v else None
today = dt.datetime.now().replace(hour=3, minute=45, second=0, microsecond=0)
T = {'sat': (today - dt.timedelta(days=1)).timestamp(), 'sun': today.timestamp()}
P, RET = mk('sensor.' + CR + 'boiler_system_pressure'), mk('sensor.' + CR + 'boiler_return_temperature')
MR, MF = mk('sensor.understairs_ufh_manifold_return_temperature'), mk('sensor.understairs_ufh_manifold_flow_temperature')
OUT = mk('sensor.back_garden_outdoor_temp_sensor_temperature'); BU = mk('binary_sensor.' + CR + 'boiler_burner_on')
v = {}
for k, t in T.items():
    v[k] = dict(p=avg(P, t), ret=avg(RET, t), loop=(avg(MR, t) + avg(MF, t)) / 2)
    print('%s 03:45  boiler %.3f bar  boiler return %.1f C  loops %.1f C' % (k, v[k]['p'], v[k]['ret'], v[k]['loop']))
def corr(p, ret):   # temperature-correct to 26 C (0.0027 bar/K)
    return p + 0.0027 * (26 - ret)
# v2 (14 Dec): the 1.2 bar basis scales the DIFFERENCE, not each pressure (v1 scaled absolute pressures, which flattens every
# change to ~0; the cold-day result happened to be ~0 anyway, so its verdict stands: raw 0.001, loop-corrected 0.010).
a, b = corr(v['sat']['p'], v['sat']['ret']), corr(v['sun']['p'], v['sun']['ret'])
k = ((2.213) / ((a + b) / 2 + 1.013)) ** 2
raw = (a - b) * k
extra = (v['sun']['loop'] - v['sun']['ret']) - (v['sat']['loop'] - v['sat']['ret'])
loopc = raw - 0.0027 * 0.4 * extra * k
print('\nloss Sat->Sun on the 1.2 bar basis: RAW %.3f' % raw)
print('loops vs boiler return changed by %+.1f K -> loop-corrected (40 %% of the water, 0.0027 bar/K) %.3f' % (extra, loopc))
bh = sum(1 for t in range(int(T['sat']), int(T['sun']), 60) if (lambda i: i >= 0 and BU[1][i] == 'on')(bisect.bisect_right(BU[0], t) - 1)) / 60
om = [f(OUT, t) for t in range(int(T['sat']), int(T['sun']), 1800)]; om = [x for x in om if x is not None]
print('context: burner %.1f h in the 24 h, outside mean %.1f C (min %.1f)' % (bh, sum(om) / len(om), min(om)))
last = db.execute("select s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id='sensor.heating_leak_rate_norm' order by s.last_updated_ts desc limit 1").fetchone()
print('nightly sensor (heating_leak_rate_norm) =', last[0] if last else '-')
a2 = db.execute("select sa.shared_attrs from states s join states_meta m on s.metadata_id=m.metadata_id left join state_attributes sa on s.attributes_id=sa.attributes_id "
                "where m.entity_id='climate.ctl_01_169754' order by s.last_updated_ts desc limit 1").fetchone()
try: print('downstairs controller now:', json.loads(a2[0]).get('system_mode'))
except: print('downstairs controller: -')
