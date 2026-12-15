# relayrf2.py - read-only re-analysis of the packet logs already on disk (the log is OFF; nothing is switched).
# relayrf's parser assumed one line layout and matched nothing; this one finds the RAMSES frame anywhere in the line.
import glob, os, re, statistics as st, datetime as dt
D = '/config/ramses_rf_logs/'
REL = {'13:036609': 'right HW (remounted)', '13:073145': 'left HW (remounted)', '13:039497': 'UFH (not moved)', '13:258561': 'radiator (not moved)'}
TS = re.compile(r'(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}:\d{2})')
FR = re.compile(r'(?:^|\s)(-?\d{2,3}|\.\.\.)\s+(I|RQ|RP|W)\s+(---|\d{3})\s+(\S{9})\s+(\S{9})\s+(\S{9})\s+([0-9A-F]{4})\s')
files = sorted(f for f in glob.glob(D + '*') if os.path.isfile(f))
print('relayrf2 v2 (RSSI like -55 now parsed; "..." = frames the gateway sent itself)')
print('files:', [(os.path.basename(f), os.path.getsize(f)) for f in files])
with open(D + 'packet_log.log', errors='ignore') as fh: L = fh.readlines()
print('packet_log.log: %d lines; first 2 / last 2:' % len(L)); [print('   ' + x.rstrip()[:160]) for x in L[:2] + L[-2:]]
def scan(fs, lo, hi):
    c = {k: [] for k in REL}; to = {k: 0 for k in REL}; codes = {k: {} for k in REL}; n = 0; t0 = t1 = None
    for fn in fs:
        for ln in open(fn, errors='ignore'):
            m, r = TS.search(ln), FR.search(ln)
            if not m or not r: continue
            t = m.group(1) + 'T' + m.group(2)
            if not (lo <= t < hi): continue
            n += 1; t0 = t0 or t; t1 = t
            rssi, verb, seq, a0, a1, a2, code = r.groups()
            if a0 in c:
                c[a0].append(int(rssi) if rssi.lstrip('-').isdigit() else None); codes[a0][code] = codes[a0].get(code, 0) + 1
            if a1 in to and a1 != a0: to[a1] += 1
    return c, to, codes, n, t0, t1
def show(title, fs, lo, hi):
    c, to, codes, n, a, b = scan(fs, lo, hi)
    if not n: print('\n%s: no frames matched' % title); return
    h = max((dt.datetime.fromisoformat(b) - dt.datetime.fromisoformat(a)).total_seconds() / 3600, 0.01)
    print('\n%s  %s -> %s (%.1f h, %d frames)' % (title, a, b, h, n))
    print('   %-10s %-21s %8s %8s %8s %8s  %s' % ('relay', '', 'sent/h', 'to it/h', 'sig med', 'weakest', 'codes sent'))
    for k, v in c.items():
        s = sorted(x for x in v if x is not None)
        print('   %-10s %-21s %8.1f %8.1f %8s %8s  %s' % (k, REL[k], len(v) / h, to[k] / h, st.median(s) if s else '-', s[0] if s else '-', codes[k]))
today = dt.date.today().isoformat()
show('BEFORE remount (2-9 Dec)', files, '2026-12-01', '2026-12-10')
show('AFTER remount (today 09:15-10:01)', [D + 'packet_log.log'], today + 'T09:14', today + 'T10:02')
print('\nsig = the RSSI figure in each frame - read it relative to the same relay before and to the two relays that were not moved. A remounted relay sending far fewer frames/h than before, or reading much weaker, is the RF problem.')
