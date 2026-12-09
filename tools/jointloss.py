# jointloss.py - did the drain-cock joint test (22:29-22:39, 7 Dec) drop the system pressure? (read-only)
import sqlite3, datetime as dt, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
D = dt.datetime(2026, 12, 7)
def ser(e, a, b):
    r = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts between ? and ? order by 1", (e, a, b))]
    out = []
    for t, s in r:
        try: out.append((t, float(s)))
        except (TypeError, ValueError): pass
    return out
a, b = D.replace(hour=22, minute=0).timestamp(), D.replace(hour=23, minute=10).timestamp()
P = ser('sensor.control_room_esp32_control_room_boiler_system_pressure', a, b)
R = ser('sensor.control_room_esp32_control_room_boiler_return_temperature', a - 3600, b)
B = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id='binary_sensor.control_room_esp32_control_room_boiler_burner_on' and s.last_updated_ts between ? and ? order by 1", (a - 3600, b))]
Rt = [t for t, _ in R]
def ret(t):
    i = bisect.bisect_right(Rt, t) - 1
    return R[i][1] if i >= 0 else None
def burner(t):
    st_ = None
    for tt, s in B:
        if tt > t: break
        st_ = s
    return st_
print('pressure rows %d, return rows %d' % (len(P), len(R)))
print('\n5-min blocks: median pressure, median return, corrected to 26 C (0.0027 bar/K), burner')
t = a
while t < b:
    v = [p for tt, p in P if t <= tt < t + 300]; r = [ret(tt) for tt, _ in P if t <= tt < t + 300 and ret(tt) is not None]
    if v and r:
        mp, mr = st.median(v), st.median(r)
        print('  %s  %.3f bar  return %.1f C  corrected %.3f  burner %s%s' % (dt.datetime.fromtimestamp(t).strftime('%H:%M'), mp, mr, mp + 0.0027 * (26 - mr), burner(t + 150),
              '   <- joint test 22:29-22:39' if D.replace(hour=22, minute=25).timestamp() <= t < D.replace(hour=22, minute=40).timestamp() else ''))
    t += 300
def corr(t0, t1):
    v = [p + 0.0027 * (26 - ret(tt)) for tt, p in P if t0 <= tt < t1 and ret(tt) is not None]
    return (st.median(v), len(v)) if v else (None, 0)
pre, npre = corr(D.replace(hour=22, minute=10).timestamp(), D.replace(hour=22, minute=28).timestamp())
post, npost = corr(D.replace(hour=22, minute=41).timestamp(), D.replace(hour=23, minute=0).timestamp())
if pre is not None and post is not None:
    print('\ncorrected median before (22:10-22:28, n=%d) %.3f  after (22:41-23:00, n=%d) %.3f  change %+.3f bar' % (npre, pre, npost, post, post - pre))
    print('(normal background loss over ~30 min is ~0.001 bar; sensor noise ~0.006 bar; ~10 ml lost would be ~0.002-0.003 bar)')
