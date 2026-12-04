# Correct the long-term statistics of the four DERIVED sensors that used the faulty 24 h outdoor mean
# (change-weighted 'mean' until 3 Dec 21:57). Recomputes each hourly / 5-minute row from the raw data:
#   Netatmo outdoor temperature (long-term hourly means, stored in °F -> converted) and the Octopus
#   gas kWh each sensor actually displayed (from its own recorded states and attributes).
# DRY=1 (default) only prints what would change. APPLY=1 writes, after saving every original row to
# /config/stats_fix_backup_3dec.json (undo file). Stop HA core before APPLY.
import sqlite3, json, os, datetime as dt, bisect
DB = '/config/home-assistant_v2.db'
APPLY = os.environ.get('APPLY') == '1'
CUT = dt.datetime.now().timestamp()   # every finished row up to now (run after the 3 Dec gas day has arrived)
db = sqlite3.connect(DB, timeout=30)
c = db.cursor()

def sid_of(stid):
    r = c.execute("select id, unit_of_measurement from statistics_meta where statistic_id=?", (stid,)).fetchone()
    return r if r else (None, None)

# --- correct outdoor temperature from Netatmo hourly long-term means (°C) ---
nid, nunit = sid_of('sensor.back_garden_outdoor_temp_sensor_temperature')
toC = (lambda v: (v - 32) * 5 / 9) if nunit and nunit.endswith('F') else (lambda v: v)
hourly = {int(ts // 3600): toC(m) for ts, m in c.execute("select start_ts, mean from statistics where metadata_id=? and mean is not null", (nid,))}
def day_mean(datestr):
    d0 = dt.datetime.strptime(datestr, '%Y-%m-%d').timestamp()
    v = [hourly[h] for h in range(int(d0 // 3600), int(d0 // 3600) + 24) if h in hourly]
    return sum(v) / len(v) if len(v) >= 20 else None
def mean24_at(t):
    h1 = int(t // 3600); v = [hourly[h] for h in range(h1 - 24, h1) if h in hourly]
    return sum(v) / len(v) if len(v) >= 20 else None

# --- displayed states of a sensor, with attributes ---
def states(eid):
    q = """select s.last_updated_ts, s.state, a.shared_attrs from states s join states_meta m on s.metadata_id=m.metadata_id
           left join state_attributes a on s.attributes_id=a.attributes_id where m.entity_id=? order by s.last_updated_ts"""
    out = []
    for ts, st, at in c.execute(q, (eid,)).fetchall():
        try: a = json.loads(at) if at else {}
        except Exception: a = {}
        out.append((ts, st, a))
    return out

def gas_value(kind):
    def f(st, a):
        gd = a.get('gas_day'); kwh = a.get('gas_kwh') if kind == 'gpdd' else a.get('actual_kwh')
        try: kwh = float(kwh)
        except Exception: return None
        m = day_mean(str(gd)) if gd else None
        if m is None: return None
        dd = 15.5 - m
        if kind == 'gpdd': return kwh / dd if dd >= 1 else None
        return kwh - (11.9 * max(dd, 0) + 20)
    return f
def daily_value(st, a):
    d = a.get('date'); return day_mean(str(d)) if d else None

plans = [('sensor.gas_vs_expected', gas_value('gve')),
         ('sensor.gas_per_degree_day', gas_value('gpdd')),
         ('sensor.outside_temperature_daily_mean', daily_value)]
backup, changes = {}, 0
def piece_stats(ser, fn, a, b):
    """time-weighted mean/min/max of the corrected value over [a, b)"""
    ts = [x[0] for x in ser]; k = max(bisect.bisect_right(ts, a) - 1, 0); acc = []; 
    while k < len(ser) and ser[k][0] < b:
        s0 = max(ser[k][0], a); s1 = min(ser[k + 1][0] if k + 1 < len(ser) else b, b)
        if s1 > s0 and ser[k][0] <= s1:
            v = fn(ser[k][1], ser[k][2])
            if v is not None: acc.append((s1 - s0, v))
        k += 1
    if not acc: return None
    tot = sum(d for d, _ in acc)
    return (sum(d * v for d, v in acc) / tot, min(v for _, v in acc), max(v for _, v in acc))

for eid, fn in plans:
    sid, unit = sid_of(eid)
    if not sid: print('%-40s no long-term statistics' % eid); continue
    ser = states(eid)
    if not ser: print('%-40s no states' % eid); continue
    for tbl, span in (('statistics', 3600), ('statistics_short_term', 300)):
        rows = c.execute("select id, start_ts, mean, min, max from %s where metadata_id=? and start_ts<? and start_ts>=?" % tbl, (sid, CUT, ser[0][0] - span)).fetchall()
        n = 0
        for rid, st0, mn, mi, ma in rows:
            r = piece_stats(ser, fn, st0, st0 + span)
            if r is None: continue
            nm, nmi, nma = (round(x, 3) for x in r)
            if mn is not None and abs(nm - mn) < 0.05: continue
            backup.setdefault(tbl, []).append([rid, mn, mi, ma]); n += 1
            if tbl == 'statistics' and (n <= 3 or n % 12 == 0):
                print('  %-40s %s  %s -> %.1f' % (eid, dt.datetime.fromtimestamp(st0).strftime('%d %b %H:%M'), 'none' if mn is None else '%.1f' % mn, nm))
            if APPLY: c.execute("update %s set mean=?, min=?, max=? where id=?" % tbl, (nm, nmi, nma, rid))
        print('%-40s %-22s %d rows %s' % (eid, tbl, n, 'UPDATED' if APPLY else 'would change'))
        changes += n

# the 24 h rolling mean: recompute each row from the Netatmo hourly means
sid, unit = sid_of('sensor.outside_temperature_mean_24h')
if sid:
    for tbl, span in (('statistics', 3600), ('statistics_short_term', 300)):
        rows = c.execute("select id, start_ts, mean, min, max from %s where metadata_id=? and start_ts<?" % tbl, (sid, CUT)).fetchall()
        n = 0
        for rid, st0, mn, mi, ma in rows:
            v0, v1 = mean24_at(st0), mean24_at(st0 + span)
            if v0 is None or v1 is None: continue
            nm = round((v0 + v1) / 2, 3)
            if mn is not None and abs(nm - mn) < 0.05: continue
            backup.setdefault(tbl, []).append([rid, mn, mi, ma]); n += 1
            if tbl == 'statistics' and (n <= 3 or n % 48 == 0):
                print('  %-40s %s  %s -> %.1f' % ('sensor.outside_temperature_mean_24h', dt.datetime.fromtimestamp(st0).strftime('%d %b %H:%M'), 'none' if mn is None else '%.1f' % mn, nm))
            if APPLY: c.execute("update %s set mean=?, min=?, max=? where id=?" % tbl, (nm, round(min(v0, v1), 3), round(max(v0, v1), 3), rid))
        print('%-40s %-22s %d rows %s' % ('sensor.outside_temperature_mean_24h', tbl, n, 'UPDATED' if APPLY else 'would change'))
        changes += n
else:
    print('sensor.outside_temperature_mean_24h: no long-term statistics')

if APPLY:
    json.dump(backup, open('/config/stats_fix_backup_3dec.json', 'w'))
    db.commit(); print('APPLIED: %d rows; originals saved to /config/stats_fix_backup_3dec.json' % changes)
else:
    print('DRY RUN: %d rows would change; nothing written' % changes)
db.close()
