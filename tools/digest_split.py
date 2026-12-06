import shutil, sys
P = '/config/packages/heating_plant_alerts.yaml'
L = open(P, encoding='utf-8').read().rstrip('\n').split('\n')
if any('title: "Water and UFH today"' in l for l in L): sys.exit('already split - nothing changed')
hw = [i for i, l in enumerate(L) if "Hot water: mains" in l]
uf = [i for i, l in enumerate(L) if "UFH: pump {{" in l]
if len(hw) != 1 or len(uf) != 1 or uf[0] != hw[0] + 1 or uf[0] != len(L) - 1:
    sys.exit('the two digest lines are not where expected (last two lines) - nothing changed')
ind = L[hw[0]][:len(L[hw[0]]) - len(L[hw[0]].lstrip())]
lines = [L[hw[0]].strip(), L[uf[0]].strip()]
del L[hw[0]:uf[0] + 1]
L += ['      - service: notify.mobile_app_jamess_iphone',
      '        data:',
      '          title: "Water and UFH today"',
      '          message: >',
      ind + "{% set na = 'n/a' %}",
      ind + lines[0],
      ind + lines[1]]
shutil.copy(P, P + '.bak-4dec-split')
open(P, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print('digest split: hot water + UFH lines now a second notification "Water and UFH today"; backup', P + '.bak-4dec-split')
