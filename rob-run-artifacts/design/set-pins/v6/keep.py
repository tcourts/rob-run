import json, sys, re, os
CAT, SETS, OUT = sys.argv[1:4]
items = json.load(open(CAT))['items']
# parse sets with ordered items
sets = []; section = None
for line in open(SETS):
    if line.startswith('## '):
        h = line[3:].strip()
        section = 'Basic' if h.startswith('Basic sets') else 'Additional' if h.startswith('Additional sets') else \
                  'Special' if h.startswith('Special') else 'Unique' if h.startswith('Unique') else None
        continue
    if not section or not line.startswith('|') or '---' in line: continue
    c = [x.strip() for x in line.strip().strip('|').split('|')]
    if c[0] in ('Set', '#'): continue
    if section in ('Basic', 'Additional'):
        label = f'{section}: {c[0]}'; parts = [(n, 1) for n in c[1:4]] + [(c[4], 10)]
    else:
        label = f'{section} #{c[0]}'; parts = []
        for x in c[1].split(','):
            m = re.match(r'(.+?)\s*x(\d+)$', x.strip()); parts.append((m.group(1), int(m.group(2))) if m else (x.strip(), 1))
    reward = {'Basic': '$50k crate', 'Additional': '$50k crate', 'Special': '$150k crate', 'Unique': '$500k crate'}[section]
    sets.append({'label': label, 'tier': section, 'reward': reward, 'parts': [{'name': n, 'qty': q} for n, q in parts]})
# city dealer (clerk) prices, from collections/clerk-vs-collections.md (Wikily sellers page)
CLERK = {}
_cvc = os.path.join(os.path.dirname(os.path.abspath(SETS)), 'clerk-vs-collections.md')
if os.path.exists(_cvc):
    for line in open(_cvc, encoding='utf-8'):
        c = [x.strip() for x in line.strip().strip('|').split('|')]
        if len(c) >= 6 and c[0] in ('Basic', 'Additional', 'Special', 'Unique'):
            m = re.match(r'(.+?)\s*\(\$([\d,]+)\)$', c[4])
            if m: CLERK[c[2].lower()] = {'dealer': m.group(1), 'price': int(m.group(2).replace(',', ''))}
SKIP = {'Bought / researched', 'Cumulative item'}
byname = {}
for r in items:
    byname.setdefault(r['name'].lower(), []).append(r)
for s in sets:
    for p in s['parts']:
        m = byname.get(p['name'].lower(), [])
        p['img'] = m[0]['image_file'] if m else ''
        p['found'] = bool(m)
        p['r'] = m[0]['rarity'] if m else ''
        ck = CLERK.get(p['name'].lower()); p['buy'] = ck['price'] if ck else None; p['dealer'] = ck['dealer'] if ck else ''
        pois = sorted({x for r in m for x in r['poi_types']})
        if not pois and m and m[0]['source_kind'].startswith('Random'): pois = ['Anywhere (safes, cabinets)']
        if not pois and m and m[0]['source_kind'] == 'City dealer (buy)': pois = ['City dealer']
        p['poi'] = pois
    from collections import Counter
    c = Counter(x for p in s['parts'] for x in p['poi'])
    s['primary'] = sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[0][0] if c else 'Unknown source'
ANYW = 'Anywhere (safes, cabinets)'
def _poi(r):
    # robrun.info: "by chance when searching ... safes, cabinets and others" = also drops from drawers anywhere
    p = list(r['poi_types'])
    if r['source_kind'].startswith('Random') or 'safes, cabinets' in (r['how_to_get'] or ''):
        if ANYW not in p: p.append(ANYW)
    return p
rows = [{'n': r['name'], 'img': r['image_file'], 'p': r['sell_price'], 'r': r['rarity'], 'sz': r['size'], 'st': r['stack'],
         't': r['loot_tables'], 'poi': _poi(r), 'k': r['source_kind'], 'sets': r['collection_sets'],
         'b': (CLERK.get(r['name'].lower()) or {}).get('price'), 'bd': (CLERK.get(r['name'].lower()) or {}).get('dealer', '')}
        for r in items if r['source_kind'] not in SKIP or r['collection_sets']]
def _buy(r):
    h = r['how_to_get'] or ''
    m = re.search(r'Research price\$([\d,]+)', h); res = int(m.group(1).replace(',', '')) if m else None
    m = re.search(r'Vendor tier(I+)', h); tier = m.group(1) if m else ''
    m = re.search(r'Unlock first:(.+)$', h); unl = m.group(1).strip() if m else ''
    return {'id': r['id'], 'n': r['name'], 'img': r['image_file'], 'p': r['sell_price'], 'r': r['rarity'], 'c': r['category'], 'ty': r['type'], 'res': res, 'tier': tier, 'unl': unl}
buy = [_buy(r) for r in items if 'Trade Laptop' in (r['how_to_get'] or '')]
import os
tables = {k: v['poi'] for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(CAT)), 'loot_tables.json')))['tables'].items()}
data = json.dumps({'items': rows, 'sets': sets, 'buy': buy, 'tables': tables}, ensure_ascii=False).replace('</', '<\\/')
page = open(sys.argv[4]).read().replace('__DATA__', data)
open(OUT, 'w').write(page)
print(len(rows), len(sets), [p['name'] for s in sets for p in s['parts'] if not p['found']])
