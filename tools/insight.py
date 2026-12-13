# insight.py v2 (13 Dec: °F long-term stats converted) - extra extraction (12 Dec): leak vs heating hours + outside temp, left valve let-by history,
# phantom-call pattern, short burns trend, tundish/leak-type events. Read-only.
import sqlite3, datetime as dt, bisect
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
CR = 'control_room_esp32_control_room_'
def rows(e):
    return db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id "
                      "where m.entity_id=? and s.state not in ('unknown','unavailable') order by 1", (e,)).fetchall()
def spells(S):
    out = []; st = None
    for t, s in S:
        if s == 'on' and st is None: st = t
        elif s != 'on' and st is not None: out.append((st, t)); st = None
    return out
def lts(e):   # long-term hourly statistics: (start_ts, mean), converted to °C when the statistics are stored in °F
    u = (db.execute("select unit_of_measurement from statistics_meta where statistic_id=?", (e,)).fetchone() or [''])[0] or ''
    r = db.execute("select st.start_ts, st.mean from statistics st join statistics_meta sm on st.metadata_id=sm.id where sm.statistic_id=? order by 1", (e,)).fetchall()
    return [(t, (m - 32) * 5 / 9 if (m is not None and 'F' in u) else m) for t, m in r]
def day(t): return dt.datetime.fromtimestamp(t).date()

# ---------- 1. Leak per night vs that day's heating hours and outside temperature ----------
leak = {}
for t, s in rows('sensor.heating_leak_rate_norm'):
    try: leak[day(t)] = float(s)
    except: pass
burn = {}
for a, b in spells(rows('binary_sensor.' + CR + 'boiler_burner_on')):
    burn[day(a)] = burn.get(day(a), 0) + (b - a) / 3600
out = {}
for t, m in lts('sensor.back_garden_outdoor_temp_sensor_temperature'):
    if m is not None: out.setdefault(day(t), []).append(m)
print('== 1. Leak (bar/night, normalised) vs PREVIOUS day burner hours and outside mean')
print('night of   leak    burner_h  outside_C')
pts = []
for d in sorted(leak):
    pd = d - dt.timedelta(days=1)
    bh = burn.get(pd); om = sum(out[pd]) / len(out[pd]) if pd in out else None
    print('%s  %6.3f   %s   %s' % (d, leak[d], '%5.1f' % bh if bh is not None else '    -', '%5.1f' % om if om is not None else '    -'))
    if bh is not None: pts.append((bh, leak[d]))
if len(pts) >= 4:
    mx = sum(x for x, _ in pts) / len(pts); my = sum(y for _, y in pts) / len(pts)
    sxx = sum((x - mx) ** 2 for x, _ in pts); sl = sum((x - mx) * (y - my) for x, y in pts) / sxx if sxx else 0
    print('fit: leak = %.3f + %.4f x burner_h  (n=%d); residuals:' % (my - sl * mx, sl, len(pts)))
    print('  ' + '  '.join('%+.3f' % (y - (my - sl * mx) - sl * x) for x, y in pts))
else: print('(not enough nights with burner history for a fit)')

# ---------- 2. Left cylinder let-by: rise during radiator calls with no left call ----------
print('\n== 2. Left cylinder during radiator calls >= 45 min with no left HW call (let-by = rise)')
L = rows('sensor.dhw_07_045307_temperature'); LT = [t for t, _ in L]
def lat(t):
    i = bisect.bisect_right(LT, t) - 1
    try: return float(L[i][1]) if i >= 0 else None
    except: return None
in5 = spells(rows('binary_sensor.' + CR + 'opto_in5_cylinder_left_valve_drive'))
for a, b in spells(rows('binary_sensor.' + CR + 'opto_in8_radiator_relay')):
    if b - a < 2700 or any(x < b and y > a for x, y in in5): continue
    l0, l1 = lat(a), lat(b)
    if l0 is not None and l1 is not None:
        print('  %s  %4.0f min  left %.2f -> %.2f  (%+.2f K/h)' % (dt.datetime.fromtimestamp(a).strftime('%a %d %H:%M'), (b - a) / 60, l0, l1, (l1 - l0) / ((b - a) / 3600)))

# ---------- 3. Phantom UFH calls: when, and how they line up with the radiator relay ----------
print('\n== 3. Phantom underfloor calls (UFH relay on, no zone demand)')
r8 = spells(rows('binary_sensor.' + CR + 'opto_in8_radiator_relay'))
ph = spells(rows('binary_sensor.ufh_phantom_call'))
for a, b in ph:
    near = min([abs(a - x) for x, _ in r8] or [99999])
    print('  %s  %4.1f min  | nearest radiator relay start %.0f s away' % (dt.datetime.fromtimestamp(a).strftime('%a %d %H:%M'), (b - a) / 60, near))
if not ph: print('  none recorded')

# ---------- 4. Burns per day: count, under 3 min, median length ----------
print('\n== 4. Burns per day (short cycling trend)')
bd = {}
for a, b in spells(rows('binary_sensor.' + CR + 'boiler_burner_on')): bd.setdefault(day(a), []).append((b - a) / 60)
for d in sorted(bd):
    v = sorted(bd[d]); print('  %s  starts %3d  under 3 min %3d  median %5.1f min  firing %4.1f h' % (d, len(v), sum(1 for x in v if x < 3), v[len(v)//2], sum(v) / 60))

# ---------- 5. Tundish / leak / pressure-relief style events in the last 10 days ----------
print('\n== 5. Tundish and leak binary sensors: times they went on')
for (e,) in db.execute("select entity_id from states_meta where entity_id like 'binary_sensor.%' and (entity_id like '%tundish%' or entity_id like '%water_leak%' or entity_id like '%discharge%')"):
    on = [dt.datetime.fromtimestamp(a).strftime('%d %b %H:%M') for a, _ in spells(rows(e))]
    print('  %-60s %s' % (e, ', '.join(on[-8:]) or 'none'))
