# ufhan.py - UFH manifold analysis (understairs board), read-only against the Home Assistant recorder.
# Run in the SSH add-on: python3 ufhan.py  -> writes /config/www/ufhan.txt
# 5-minute timeline (manifold flow/return/dT, HCC80R supply current, UFH relay IN7 and the RAMSES relay, burner,
# boiler flow/return, six UFH zone demands) and a table per UFH call (flow rise and peak, mean dT and current,
# burner minutes, boiler flow, minutes to a +2 K rise at the manifold). Entity IDs are this house's.
import sqlite3, datetime as dt, bisect, statistics as st, os
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
out = []
def P(*a): out.append(' '.join(str(x) for x in a))
F = lambda t: dt.datetime.fromtimestamp(t).strftime('%d %b %H:%M')
def find(pat):
    r = db.execute("select entity_id from states_meta where entity_id like ? order by length(entity_id)", (pat,)).fetchall()
    return [x[0] for x in r]
def ser(eid, num=True):
    r = []
    for ts, s in db.execute("""select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id
                               where m.entity_id=? order by s.last_updated_ts""", (eid,)):
        if not num: r.append((ts, s)); continue
        try: r.append((ts, float(s)))
        except ValueError: pass
    return r
def at(S, t):
    ts = [x[0] for x in S]; k = bisect.bisect_right(ts, t) - 1
    return S[k][1] if k >= 0 else None
E = 'sensor.control_room_esp32_control_room_'
picks = {
  'mflow': ([e for e in find('sensor.%understairs%manifold%flow%') if 'hot' not in e and 'return' not in e] or [None])[0],
  'mret': ([e for e in find('sensor.%understairs%manifold%return%') if 'flow' not in e] or [None])[0],
  'hcc_a': (find('sensor.%ufh_controller_supply_current') or find('sensor.%ufh_pump_current') or [None])[0],
  'state': (find('sensor.%ufh_controller_state') or [None])[0],
}
P('== understairs entities in the recorder'); [P('  ' + e) for e in find('%understairs%')]
P('== entities used'); [P('  %-6s %s' % (k, v)) for k, v in picks.items()]
MF, MR, HA = ser(picks['mflow']) if picks['mflow'] else [], ser(picks['mret']) if picks['mret'] else [], ser(picks['hcc_a']) if picks['hcc_a'] else []
# probe readings before 18:05 on 4 Dec were taken while the board was still being wired (flow up to 119 C): ignore them
CUT = dt.datetime(2026, 12, 4, 18, 5).timestamp()
MF = [x for x in MF if x[0] >= CUT]; MR = [x for x in MR if x[0] >= CUT]
IN7 = ser('binary_sensor.control_room_esp32_control_room_opto_in7_ufh_relay', False)
BDR = ser('binary_sensor.bdr_13_039497_active', False)
BURN = ser('binary_sensor.control_room_esp32_control_room_boiler_burner_on', False)
BF, BR = ser(E + 'boiler_flow_temperature'), ser(E + 'boiler_return_temperature')
zones = {z: ser('sensor.ufh_zone_demand_' + z) for z in ('kitchen', 'dining_room', 'family_room', 'lounge', 'hall', 'utility_room')}
if not MF:
    P('no manifold flow data'); open('/config/www/ufhan.txt', 'w').write('\n'.join(out) + '\n'); raise SystemExit
t0 = max(MF[0][0], dt.datetime.now().timestamp() - 36 * 3600); now = dt.datetime.now().timestamp()
P('  probe data from %s (%d flow readings)' % (F(MF[0][0]), len(MF)))
on = lambda S, t: at(S, t) == 'on'
P('')
P('== timeline every 5 min: manifold flow / return / dT | HCC80R A | UFH relay: opto IN7, RAMSES BDR | burner | boiler flow/return | zone demand %% (kit din fam lou hal utl)')
t = t0 - t0 % 300
while t <= now:
    mf, mr = at(MF, t), at(MR, t)
    z = ' '.join('%3s' % ('-' if at(s, t) is None else '%.0f' % at(s, t)) for s in zones.values())
    P('  %s  %5s %5s %5s | %5s | %3s %3s | %3s | %5s %5s | %s' % (dt.datetime.fromtimestamp(t).strftime('%d %H:%M'),
      '-' if mf is None else '%.1f' % mf, '-' if mr is None else '%.1f' % mr, '-' if mf is None or mr is None else '%.1f' % (mf - mr),
      '-' if at(HA, t) is None else '%.2f' % at(HA, t), 'ON' if on(IN7, t) else 'off', 'ON' if on(BDR, t) else 'off',
      'ON' if on(BURN, t) else 'off', '-' if at(BF, t) is None else '%.0f' % at(BF, t), '-' if at(BR, t) is None else '%.0f' % at(BR, t), z))
    t += 300
P('')
P('== UFH calls (opto IN7 on), since the probes went live')
calls = []
for i, (ts, s) in enumerate(IN7):
    if s != 'on' or ts < MF[0][0] - 600: continue
    end = IN7[i + 1][0] if i + 1 < len(IN7) else now
    calls.append((ts, end))
P('  start        dur   flow at start -> max (min to max) | mean dT | mean A | burner min | boiler flow mean | primary lag*')
for a, b in calls:
    win = [(t, v) for t, v in MF if a <= t <= b + 600]
    f0 = at(MF, a); fmax = max((v for _, v in win), default=None)
    tmax = next((t for t, v in win if v == fmax), None)
    dts = [at(MF, x) - at(MR, x) for x in range(int(a), int(b), 60) if at(MF, x) is not None and at(MR, x) is not None]
    amps = [at(HA, x) for x in range(int(a), int(b), 60) if at(HA, x) is not None]
    burn = sum(60 for x in range(int(a), int(b), 60) if on(BURN, x)) / 60
    bfl = [at(BF, x) for x in range(int(a), int(b), 60) if at(BF, x) is not None]
    rise = next((t for t, v in win if f0 is not None and v >= f0 + 2), None)
    P('  %s  %4.0f   %5s -> %5s (%4s)        | %5s   | %5s  | %4.0f       | %5s            | %s' % (F(a), (b - a) / 60,
      '-' if f0 is None else '%.1f' % f0, '-' if fmax is None else '%.1f' % fmax, '-' if tmax is None else '%.0f' % ((tmax - a) / 60),
      '%.1f' % st.mean(dts) if dts else '-', '%.2f' % st.mean(amps) if amps else '-', burn, '%.0f' % st.mean(bfl) if bfl else '-',
      '-' if rise is None else '%.0f min to +2 K' % ((rise - a) / 60)))
P('  * time from the UFH call until the manifold flow had risen 2 K (hot water arriving through the mixing valve)')
open('/config/www/ufhan.txt', 'w').write('\n'.join(out) + '\n')
print(len(out), 'lines written')
