# coolpts.py - leak attribution from every "cool, quiet" spell, not just 03:45 (read-only)
# Finds every spell where the system is cool and idle (burner off + UFH relay off >= 45 min, return 18-34 C),
# takes a 26 C-corrected pressure there, then regresses the drop between consecutive spells on:
#   elapsed hours | UFH relay hours WITH Hall calling | UFH relay hours WITHOUT Hall | burner hours with UFH relay off
import sqlite3, datetime as dt, bisect, statistics as st
db = sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro', uri=True)
T0 = (dt.datetime.now() - dt.timedelta(days=14)).timestamp()
def ser(e):
    r = [(t, s) for t, s in db.execute("select s.last_updated_ts, s.state from states s join states_meta m on s.metadata_id=m.metadata_id where m.entity_id=? and s.last_updated_ts>=? order by 1", (e, T0)) if s not in (None, 'unknown', 'unavailable')]
    return ([t for t, _ in r], [s for _, s in r])
def at(S, t):
    i = bisect.bisect_right(S[0], t) - 1
    return S[1][i] if i >= 0 else None
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
P = ser('sensor.control_room_esp32_control_room_boiler_system_pressure')
R = ser('sensor.control_room_esp32_control_room_boiler_return_temperature')
IN7 = ser('binary_sensor.control_room_esp32_control_room_opto_in7_ufh_relay')
BU = ser('binary_sensor.control_room_esp32_control_room_boiler_burner_on')
HD = ser('sensor.ufh_zone_demand_hall')
print('rows: pressure %d, return %d, ufh relay %d, burner %d, hall demand %d' % tuple(len(x[0]) for x in (P, R, IN7, BU, HD)))
if not P[0]: raise SystemExit('no pressure data')
start = max(T0, P[0][0]); end = dt.datetime.now().timestamp()
STEP = 60
# minute grid
grid = []
t = start - start % STEP + STEP
while t < end:
    grid.append((t, at(IN7, t) == 'on', at(BU, t) == 'on', (f(at(HD, t)) or 0) > 0, f(at(R, t))))
    t += STEP
# quiet = burner off and relay off for >= 45 min, return 18-34 C
quiet = []; run = 0
for t, rel, bur, hall, ret in grid:
    run = run + 1 if (not rel and not bur) else 0
    quiet.append(run >= 45 and ret is not None and 18 <= ret <= 34)
# group into spells; pressure = median corrected over the spell's last 30 min
spells = []; i = 0
while i < len(grid):
    if quiet[i]:
        j = i
        while j + 1 < len(grid) and quiet[j + 1]: j += 1
        a, b = grid[max(i, j - 29)][0], grid[j][0]
        v = [f(s) + 0.0027 * (26 - f(at(R, tt))) for tt, s in zip(*P) if a <= tt <= b and f(s) is not None and f(at(R, tt)) is not None]
        if len(v) >= 5 and (j - i) >= 20:
            spells.append((b, st.median(v), len(v), at(R, b)))
        i = j + 1
    else:
        i += 1
print('quiet spells found: %d' % len(spells))
# intervals between consecutive spells
rows = []
k = 0
for (ta, pa, _, _), (tb, pb, _, _) in zip(spells, spells[1:]):
    x_h = x_o = x_b = 0.0
    while k < len(grid) and grid[k][0] < ta: k += 1
    kk = k
    while kk < len(grid) and grid[kk][0] < tb:
        _, rel, bur, hall, _ = grid[kk]
        if rel and hall: x_h += 1 / 60
        elif rel: x_o += 1 / 60
        elif bur: x_b += 1 / 60
        kk += 1
    el = (tb - ta) / 3600
    drop = pa - pb
    rows.append((ta, tb, el, x_h, x_o, x_b, drop))
# drop top-ups / obvious jumps (pressure rising > 0.03)
bad = [r for r in rows if r[6] < -0.03]
rows = [r for r in rows if r[6] >= -0.03 and r[2] <= 30]
print('intervals used: %d (excluded %d rises > 0.03 bar = top-ups, and gaps > 30 h)' % (len(rows), len(bad)))
for r in bad: print('  excluded rise %s -> %s  %+.3f' % (dt.datetime.fromtimestamp(r[0]).strftime('%d %b %H:%M'), dt.datetime.fromtimestamp(r[1]).strftime('%d %b %H:%M'), -r[6]))
# OLS: drop = a*elapsed + b*hall_relay_h + c*other_relay_h + d*burner_only_h (no intercept)
X = [[r[2], r[3], r[4], r[5]] for r in rows]; Y = [r[6] for r in rows]
n = len(X)
def solve(A, B):
    M = [A[i][:] + [B[i]] for i in range(len(A))]
    for c in range(len(M)):
        p = max(range(c, len(M)), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        if abs(M[c][c]) < 1e-12: return None
        for r in range(len(M)):
            if r != c:
                fct = M[r][c] / M[c][c]
                M[r] = [x - fct * y for x, y in zip(M[r], M[c])]
    return [M[i][-1] / M[i][i] for i in range(len(M))]
def inv(A):
    cols = []
    for c in range(len(A)):
        e = [1.0 if i == c else 0.0 for i in range(len(A))]
        cols.append(solve(A, e))
    return None if any(c is None for c in cols) else [[cols[j][i] for j in range(len(A))] for i in range(len(A))]
names_all = ['background (per elapsed hour)', 'UFH relay hour WITH Hall calling', 'UFH relay hour, Hall NOT calling', 'burner hour, UFH relay off']
def fit(cols):
    Xs = [[x[c] for c in cols] for x in X]; mm = len(cols)
    if n <= mm + 2: return None
    XtX = [[sum(Xs[k][i] * Xs[k][j] for k in range(n)) for j in range(mm)] for i in range(mm)]
    XtY = [sum(Xs[k][i] * Y[k] for k in range(n)) for i in range(mm)]
    beta = solve(XtX, XtY); Xi = inv(XtX)
    if not beta or not Xi: return None
    res = [Y[k] - sum(beta[i] * Xs[k][i] for i in range(mm)) for k in range(n)]
    s2 = sum(e * e for e in res) / (n - mm)
    return cols, beta, [(s2 * Xi[i][i]) ** 0.5 for i in range(mm)], s2
out = fit([0, 1, 2, 3]) or fit([0, 1, 2]) or fit([1, 2, 3]) or fit([1, 2])
if not out:
    print('\nnot enough independent variation to separate the effects yet')
else:
    cols, beta, se, s2 = out
    if len(cols) < 4: print('\n(note: some terms dropped - not enough independent variation; their effect is folded into the others)')
    print('\nleak attribution (bar lost, 26 C-corrected)   estimate      +/- 1 s.e.     t')
    for c, b, s in zip(cols, beta, se):
        print('  %-34s %+.5f     %.5f     %+.1f' % (names_all[c], b, s, b / s if s else 0))
    if cols[0] == 0: print('  background x24 = %.3f bar/day at rest' % (beta[0] * 24))
    if 1 in cols and 2 in cols:
        bh, bo = beta[cols.index(1)], beta[cols.index(2)]
        print('  per relay hour: with Hall %.4f vs without %.4f bar  (ratio %s)' % (bh, bo, '%.1fx' % (bh / bo) if bo > 0 else 'n/a'))
    print('  residual s.d. %.4f bar, n=%d' % (s2 ** 0.5, n))
    print('  relay hours in sample: with Hall %.1f, without Hall %.1f' % (sum(r[3] for r in rows), sum(r[4] for r in rows)))
# daily summary for eyeballing
print('\nday (03:45->03:45)  elapsed-h  relay+Hall h  relay-only h  burner-only h  drop sum')
days = {}
for r in rows:
    d = (dt.datetime.fromtimestamp(r[0]) - dt.timedelta(hours=3, minutes=45)).date()
    a = days.setdefault(d, [0, 0, 0, 0, 0])
    for i, v in enumerate((r[2], r[3], r[4], r[5], r[6])): a[i] += v
for d in sorted(days):
    a = days[d]
    print('  %s          %5.1f      %5.1f        %5.1f         %5.1f       %+.3f' % (d.strftime('%a %d %b'), *a))
