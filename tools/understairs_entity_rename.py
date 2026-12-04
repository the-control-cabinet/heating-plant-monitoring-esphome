# Rename / delete the understairs board's entities through Home Assistant's own entity registry
# (websocket API via the Supervisor), so history and statistics move with each rename.
# Dry run by default; APPLY=1 to make the changes.
import os, socket, base64, json, struct, re, sys
APPLY = os.environ.get('APPLY') == '1'
TOKEN = os.environ.get('SUPERVISOR_TOKEN')
if not TOKEN: sys.exit('SUPERVISOR_TOKEN not set in this shell - nothing changed')

def recvn(s, n):
    b = b''
    while len(b) < n:
        c = s.recv(n - len(b))
        if not c: raise EOFError('connection closed')
        b += c
    return b
def send(s, obj):
    d = json.dumps(obj).encode(); h = bytearray([0x81]); n = len(d)
    if n < 126: h.append(0x80 | n)
    elif n < 65536: h.append(0x80 | 126); h += struct.pack('>H', n)
    else: h.append(0x80 | 127); h += struct.pack('>Q', n)
    m = os.urandom(4); h += m
    s.sendall(bytes(h) + bytes(b ^ m[i % 4] for i, b in enumerate(d)))
def recv(s):
    msg = b''
    while True:
        h = recvn(s, 2); op = h[0] & 0x0f; n = h[1] & 0x7f
        if n == 126: n = struct.unpack('>H', recvn(s, 2))[0]
        elif n == 127: n = struct.unpack('>Q', recvn(s, 8))[0]
        if h[1] & 0x80: recvn(s, 4)
        p = recvn(s, n)
        if op in (9, 10): continue
        msg += p
        if h[0] & 0x80: return json.loads(msg)
s = socket.create_connection(('supervisor', 80), timeout=30)
key = base64.b64encode(os.urandom(16)).decode()
s.sendall(('GET /core/websocket HTTP/1.1\r\nHost: supervisor\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
           'Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\nAuthorization: Bearer %s\r\n\r\n' % (key, TOKEN)).encode())
r = b''
while b'\r\n\r\n' not in r: r += recvn(s, 1)
if b' 101 ' not in r.split(b'\r\n')[0]: sys.exit('websocket refused: %s' % r.split(b'\r\n')[0])
recv(s); send(s, {'type': 'auth', 'access_token': TOKEN})
a = recv(s)
if a.get('type') != 'auth_ok': sys.exit('auth failed: %s' % a)
mid = [0]
def call(**kw):
    mid[0] += 1; kw['id'] = mid[0]; send(s, kw)
    while True:
        m = recv(s)
        if m.get('id') == mid[0]: return m

reg = call(type='config/entity_registry/list')['result']
st = {x['entity_id']: x for x in call(type='get_states')['result']}
ours = [e for e in reg if 'understairs' in e['entity_id'] and e.get('platform') == 'esphome']
def live(eid):
    x = st.get(eid)
    return x is not None and x['state'] not in ('unavailable', 'unknown') and not x['attributes'].get('restored')

TARGETS = [  # (new entity_id, regex the old one ends with)
  ('sensor.understairs_ufh_manifold_flow_temperature',      r'ufh_manifold_flow_temperature(_\d+)?$'),
  ('sensor.understairs_ufh_manifold_return_temperature',    r'ufh_manifold_return_temperature(_\d+)?$'),
  ('sensor.understairs_ufh_manifold_delta_t',               r'ufh_manifold_(dt|t)_flow_return(_\d+)?$'),
  ('sensor.understairs_ufh_controller_supply_current',      r'ufh_controller_supply_current(_\d+)?$'),
  ('sensor.understairs_ufh_controller_state',               r'ufh_controller_state(_\d+)?$'),
  ('sensor.understairs_ufh_primary_flow_in_temperature',    r'ufh_primary_flow_in_temperature(_\d+)?$'),
  ('binary_sensor.understairs_ufh_pump_running',            r'ufh_pump_running(_\d+)?$'),
  ('binary_sensor.understairs_ufh_manifold_flow_too_hot',   r'ufh_manifold_flow_too_hot(_\d+)?$'),
  ('binary_sensor.understairs_online',                      r'understairs_online(_\d+)?$'),
  ('sensor.understairs_uptime',                             r'understairs_uptime(_\d+)?$'),
  ('sensor.understairs_wifi_signal',                        r'wifi_signal(_\d+)?$'),
]
ALWAYS_DELETE = r'(ufh_pump_current|primary_return_out|heap_free|heap_max_block|loop_time|cooker_)'
renames, deletes, problems = [], [], []
used = set()
for new, pat in TARGETS:
    dom = new.split('.')[0]
    c = [e['entity_id'] for e in ours if e['entity_id'].startswith(dom + '.') and re.search(pat, e['entity_id'])]
    if not c: problems.append('no entity found for ' + new); continue
    lv = [x for x in c if live(x)]
    keep = lv[0] if len(lv) == 1 else (c[0] if len(c) == 1 else None)
    if keep is None: problems.append('%s: can\'t tell which to keep from %s' % (new, c)); used.update(c); continue
    used.update(c)
    if keep != new: renames.append((keep, new))
    deletes += [x for x in c if x != keep]
for e in ours:
    if e['entity_id'] not in used and re.search(ALWAYS_DELETE, e['entity_id']):
        if live(e['entity_id']): problems.append('%s is still live (flash the new YAML first) - not deleted' % e['entity_id'])
        else: deletes.append(e['entity_id'])
other = [e['entity_id'] for e in ours if e['entity_id'] not in used and e['entity_id'] not in deletes
         and not re.search(ALWAYS_DELETE, e['entity_id'])]

print('== %s' % ('APPLYING' if APPLY else 'DRY RUN - nothing changed. Run again with APPLY=1 to make these changes'))
print('-- delete (stale / duplicates):'); [print('   ', d, '(state: %s)' % st.get(d, {}).get('state', 'none')) for d in deletes]
print('-- rename:'); [print('    %s  ->  %s' % r) for r in renames]
if other: print('-- left alone (not in the plan):'); [print('   ', o) for o in other]
if problems: print('-- problems:'); [print('   ', p) for p in problems]
if APPLY:
    for d in deletes:
        m = call(type='config/entity_registry/remove', entity_id=d)
        print('deleted' if m.get('success') else 'FAILED delete', d, '' if m.get('success') else m.get('error'))
    for old, new in renames:
        m = call(type='config/entity_registry/update', entity_id=old, new_entity_id=new)
        print('renamed' if m.get('success') else 'FAILED rename', old, '->', new, '' if m.get('success') else m.get('error'))
try:
    s.sendall(bytes([0x88, 0x80]) + os.urandom(4)); s.close()
except OSError:
    pass
