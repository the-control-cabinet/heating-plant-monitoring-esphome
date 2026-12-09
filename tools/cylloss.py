# cylloss.py - overnight standing loss per cylinder, 23:00-05:00, before vs after the inlet lagging (8 Dec ~10:00)
# Uses the Evohome cylinder probes. A night is marked if the probe ROSE (reheat) or fell faster than 1.5 K/h in any hour (draw).
import sqlite3, datetime as dt, bisect
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
NOW = dt.datetime.now()
CYL = [('left ', 'sensor.dhw_07_045307_temperature'), ('right', 'sensor.dhw_07_040975_temperature')]
def ser(e):
    r = []
    for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, (NOW - dt.timedelta(days=13)).timestamp())):
        try: r.append((t, float(s)))
        except (TypeError, ValueError): pass
    return ([t for t, _ in r], [v for _, v in r])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
data = {n: ser(e) for n, e in CYL}
print('rows: ' + ', '.join('%s %d' % (n.strip(), len(data[n][0])) for n, _ in CYL))
print('\nnight (23:00->05:00)    left K/h   right K/h   note')
for d in range(12, 0, -1):
    a = (NOW - dt.timedelta(days=d)).replace(hour=23, minute=0, second=0, microsecond=0); b = a + dt.timedelta(hours=6)
    if b > NOW: continue
    row = []; notes = []
    for n, _ in CYL:
        S = data[n]; va, vb = at(S, a.timestamp()), at(S, b.timestamp())
        if va is None or vb is None: row.append('   -   '); continue
        hourly = [at(S, (a + dt.timedelta(hours=h)).timestamp()) for h in range(7)]
        rose = any(y is not None and x is not None and y > x + 0.3 for x, y in zip(hourly, hourly[1:]))
        draw = any(y is not None and x is not None and x - y > 1.5 for x, y in zip(hourly, hourly[1:]))
        if rose: notes.append(n.strip() + ' reheat')
        if draw: notes.append(n.strip() + ' draw')
        row.append(' %6.2f%s' % ((va - vb) / 6, '*' if rose or draw else ' '))
    tag = '  <- after lagging' if a >= dt.datetime(2026, 12, 8, 10) else ''
    print('  %s       %s     %s    %s%s' % (a.strftime('%a %d %b'), row[0], row[1], ', '.join(notes), tag))
print('\n(* = night spoilt by a reheat or a draw; before lagging: left 0.15-0.17, right 0.43-0.51 K/h)')
