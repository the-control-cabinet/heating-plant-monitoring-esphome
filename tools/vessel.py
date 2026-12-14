# vessel.py - read-only. Heating expansion vessel check done properly: in each MORNING warm-up from cold, take the pressure
# when the boiler return first passes 30 C and again when it first passes 50 C (~1 h apart, so the leak adds < 0.005 bar).
# Rise per K, normalised for system pressure (vessel stiffness grows with absolute pressure squared). A vessel losing its
# air charge shows as the normalised rise per K creeping UP over the days; a steady value = vessel OK.
import sqlite3, datetime as dt, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
CR = 'control_room_esp32_control_room_'
def mk(e):
    R = db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.state not in ('unknown','unavailable') order by 1", (e,)).fetchall()
    return ([t for t, _ in R], [v for _, v in R])
def f(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    try: return float(S[1][i]) if i >= 0 else None
    except: return None
P, RET = mk('sensor.' + CR + 'boiler_system_pressure'), mk('sensor.' + CR + 'boiler_return_temperature')
print('%-9s %-11s %6s %6s %7s %7s %9s %11s' % ('day', 'warm-up', 'p@30', 'p@50', 'dp', 'min', 'bar/K', 'norm bar/K'))
vals = []
for back in range(10, -1, -1):
    d0 = (dt.datetime.now() - dt.timedelta(days=back)).replace(hour=3, minute=0, second=0, microsecond=0)
    t, t1 = int(d0.timestamp()), int(d0.timestamp()) + 6 * 3600   # 03:00-09:00 window
    if (f(RET, t) or 99) > 30: continue                          # must start cold
    a = b = None
    for u in range(t, t1, 30):
        r = f(RET, u)
        if r is None: continue
        if a is None and r >= 30: a = u
        if a is not None and r >= 50: b = u; break
    if not a or not b: continue
    pa, pb = f(P, a), f(P, b)
    if pa is None or pb is None: continue
    k = ((2.213) / ((pa + pb) / 2 + 1.013)) ** 2
    rate = (pb - pa) / 20; nr = rate * k
    vals.append(nr)
    print('%-9s %s-%s %6.3f %6.3f %+7.3f %7.0f %9.4f %11.4f' % (d0.strftime('%a %d'), dt.datetime.fromtimestamp(a).strftime('%H:%M'), dt.datetime.fromtimestamp(b).strftime('%H:%M'),
          pa, pb, pb - pa, (b - a) / 60, rate, nr))
if len(vals) >= 3:
    n = len(vals); x = list(range(n)); mx = st.mean(x); my = st.mean(vals)
    slope = sum((i - mx) * (v - my) for i, v in zip(x, vals)) / sum((i - mx) ** 2 for i in x)
    print('\nnormalised bar/K: mean %.4f, spread %.4f, trend %+.5f per day (%+.0f %% of the mean over the period)' % (my, st.pstdev(vals), slope, 100 * slope * (n - 1) / my))
    print('Read: trend within the spread = vessel steady. A clear upward trend (> ~20 %) = charge falling -> plumber checks the pre-charge.')
