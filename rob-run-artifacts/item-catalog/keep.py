import json, sys, re, os
CAT, SETS, OUT = sys.argv[1:4]
items = json.load(open(CAT))['items']
# Source audit 2026-11-30: wikis miss some store loot (e.g. Snap-Snap Lighter at the Equipment Store).
# sightings.json = Tim's confirmed in-raid finds (merged into poi); likely_sources.json = unconfirmed guesses (shown dashed/faded).
_here = os.path.dirname(os.path.abspath(CAT))
def _j(n):
    f = os.path.join(_here, n)
    return json.load(open(f, encoding='utf-8')).get('items', {}) if os.path.exists(f) else {}
SEEN = _j('sightings.json'); LIKELY = _j('likely_sources.json')
def _seen(r): return (SEEN.get(r['id']) or {}).get('poi', [])
def _lk(r):
    x = LIKELY.get(r['id']) or {}
    p = [q for q in x.get('poi', []) if q not in r['poi_types'] and q not in _seen(r)]
    return {'poi': p, 'why': x.get('why', ''), 'conf': x.get('conf', '')} if p else None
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
# City Sellers tab (2026-12-02): full stock of all 8 city dealers, from ../city-sellers/wikily_sellers_raw.json
# (wikily.gg/rob-run/sellers, read 2026-12-02). Also fills CLERK for dealer items that aren't set pieces.
SELLER_TABS = [("weapon", "Weapon", "Guns, ammo, flashbangs and the weapons set pieces"),
    ("armor", "Armor", "Body armor, bags, pouches, plates and camping gear"),
    ("electronics", "Electronics", "Laptops, phones, consoles, raid tools and base security"),
    ("jewelry", "Jewelry", "Earrings, rings, watches and necklaces"),
    ("alcohol", "Alcohol", "Four bottles, all also stocked by Comics and alcohol"),
    ("comics-and-alcohol", "Comics & alcohol", "Bottles, comics, cards, magazines and odds and ends"),
    ("medicine", "Medicine", "Heals, injectors and the medical set pieces"),
    ("car-parts", "Car parts", "Car upgrades plus two set pieces")]
_sraw_f = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(SETS))), 'city-sellers', 'wikily_sellers_raw.json')
_sraw = json.load(open(_sraw_f)) if os.path.exists(_sraw_f) else {}
_byn = {}
for r in items: _byn.setdefault(r['name'].lower(), []).append(r)
def _smatch(n, rar):
    c = _byn.get(n.lower(), [])
    if len(c) > 1: c = [x for x in c if x['rarity'] == rar] or c
    if len(c) > 1: c = sorted(c, key=lambda x: x['id'].endswith('_full'))
    return c[0] if c else None
sellers = []
for key, label, blurb in SELLER_TABS:
    rows_s = []
    for n, url, rar, pr in _sraw.get(key, []):
        it = _smatch(n, rar); price = int(re.sub(r'[^\d]', '', pr))
        also = [l for k, l, _ in SELLER_TABS if k != key and any(x[0] == n and x[2] == rar for x in _sraw.get(k, []))]
        rows_s.append({'id': it['id'] if it else '', 'n': n, 'r': rar, 'price': price, 'fence': it['sell_price'] if it else None,
                       'img': it['image_file'] if it else '', 'sets': it['collection_sets'] if it else [], 'also': also, 'wiki': 'https://wikily.gg' + url})
        if it and it['name'].lower() not in CLERK:
            CLERK[it['name'].lower()] = {'dealer': ' / '.join([label] + also), 'price': price}
    if rows_s: sellers.append({'key': key, 'label': label, 'blurb': blurb, 'items': rows_s})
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
        pois = sorted({x for r in m for x in r['poi_types']} | {x for r in m for x in (SEEN.get(r['id']) or {}).get('poi', [])})
        if m and m[0]['source_kind'].startswith('Random'): pois = pois + ['Anywhere (safes, cabinets)']  # a sighting adds a store; safes still drop it
        p['lk'] = [q for q in ((LIKELY.get(m[0]['id']) or {}).get('poi', []) if m else []) if q not in pois]
        if not pois and m and m[0]['source_kind'] == 'City dealer (buy)': pois = ['City dealer']
        p['poi'] = pois
    from collections import Counter
    c = Counter(x for p in s['parts'] for x in p['poi'])
    s['primary'] = sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[0][0] if c else 'Unknown source'
ANYW = 'Anywhere (safes, cabinets)'
def _poi(r):
    # robrun.info: "by chance when searching ... safes, cabinets and others" = also drops from drawers anywhere
    p = list(r['poi_types']) + [q for q in _seen(r) if q not in r['poi_types']]
    if r['source_kind'].startswith('Random') or 'safes, cabinets' in (r['how_to_get'] or ''):
        if ANYW not in p: p.append(ANYW)
    return p
rows = [{'id': r['id'], 'lk': _lk(r), 'seen': _seen(r), 'n': r['name'], 'img': r['image_file'], 'p': r['sell_price'], 'r': r['rarity'], 'sz': r['size'], 'st': r['stack'],
         't': r['loot_tables'], 'poi': _poi(r), 'k': r['source_kind'], 'sets': r['collection_sets'],
         'b': (CLERK.get(r['name'].lower()) or {}).get('price'), 'bd': (CLERK.get(r['name'].lower()) or {}).get('dealer', '')}
        for r in items if r['source_kind'] not in SKIP or r['collection_sets']]
def _buy(r):
    h = r['how_to_get'] or ''
    m = re.search(r'Research price\$([\d,]+)', h); res = int(m.group(1).replace(',', '')) if m else None
    m = re.search(r'Vendor tier(I+)', h); tier = m.group(1) if m else ''
    m = re.search(r'Unlock first:(.+)$', h); unl = m.group(1).strip() if m else ''
    return {'id': r['id'], 'n': r['name'], 'img': r['image_file'], 'p': r['sell_price'], 'bp': _bp(r), 'r': r['rarity'], 'c': r['category'], 'ty': r['type'], 'res': res, 'tier': tier, 'unl': unl, 'sz': r['size'], 'st': r['stack']}
# Purchase price on the Trade Laptop = base price = 2.5x the catalog sell (Fence) price.
# Checked on wikily.gg 2026-11-29: KL-545 Mk1 sell 2,400 -> base 6,000 (dealer 18,000 = x3);
# Light Body Armor 1,600 -> 4,000; Versatile Pouch 100/480/1,080/4,800 -> 250/1,200/2,700/12,000.
# Ammo has no sell price; base per round = city Weapon seller price / 3.
AMMO_BASE = {'rifle_ammo_1': 6, 'mp_ammo_1': 5, 'shotgun_ammo_1': 5, 'pistol_ammo_1': 2}
def _bp(r):
    if r['id'] in AMMO_BASE: return AMMO_BASE[r['id']]
    return round(r['sell_price'] * 2.5) if r['sell_price'] else None
buy = [_buy(r) for r in items if 'Trade Laptop' in (r['how_to_get'] or '')]
# Gear you can carry in a kit but can't buy on the laptop (loot only)
KIT_TYPES = {'Assault Rifle', 'Submachine Gun', 'Shotgun', 'Pistol', 'Armor', 'Belt', 'Medicine', 'Grenade', 'Armor Recovery', 'Ammo',
             'Bolt cutter', 'Tool', 'Key', 'Cumulative'}  # last row: bag tools (lockpicks, badges, action cameras, keys)
_bids = {b['id'] for b in buy}
for r in items:
    if r['type'] in KIT_TYPES and r['id'] not in _bids:
        b = _buy(r); b['loot'] = True; buy.append(b)
import os
tables = {k: v['poi'] for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(CAT)), 'loot_tables.json')))['tables'].items()}
# Item lookup (search dropdown, click card, item page): one compact record for every catalog item
_lt = json.load(open(os.path.join(os.path.dirname(os.path.abspath(CAT)), 'loot_tables.json')))['tables']
tsize = {k: len(v['items']) for k, v in _lt.items()}
def _cut(u): return re.split(r'Where it|May appear', u or '')[0].strip()
def _rec(r):
    h = r['how_to_get'] or ''
    hh = re.sub(r'Trade Laptop(tier [IV]+)?', '|', h.replace('Citizens only', '|').replace('Purchase', '|'))
    dl = list(dict.fromkeys(x.strip() for x in re.findall(r"([A-Z][A-Za-z’' ]*?Dealer)price", hh)))
    ck = CLERK.get(r['name'].lower())
    tree = re.search(r'([A-Z][a-z]+’s Tree)', h)
    b = _buy(r) if 'Trade Laptop' in h else {}
    dp = ck['price'] if ck else (round(r['sell_price'] * 7.5) if dl and r['sell_price'] else None)
    return {'id': r['id'], 'lk': _lk(r), 'seen': _seen(r), 'n': r['name'], 'img': r['image_file'], 'p': r['sell_price'], 'r': r['rarity'], 'ty': r['type'], 'c': r['category'],
            'sz': r['size'], 'st': r['stack'], 'k': r['source_kind'], 'poi': _poi(r), 't': r['loot_tables'],
            'bld': [x for x in r['buildings'] if 'loot table' not in x], 'sets': r['collection_sets'],
            'dl': ck['dealer'] if ck else ' / '.join(dl), 'dp': dp, 'bp': b.get('bp'), 'res': b.get('res'), 'tier': b.get('tier') or '',
            'tree': tree.group(1) if tree else '', 'unl': _cut(b.get('unl')), 'url': r['page_url']}
allrows = [_rec(r) for r in items]
def _hue(f):  # color sort key for the Wall: rainbow order by main hue, greys/blacks last (light to dark)
    try:
        from PIL import Image; import colorsys, math
        im = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f)).convert('RGBA').resize((40, 40))
    except Exception:
        return 999
    px = [colorsys.rgb_to_hsv(r/255, g/255, b/255) for r, g, b, a in (im.get_flattened_data() if hasattr(im, 'get_flattened_data') else im.getdata()) if a > 128]
    if not px: return 999
    col = [(h, s*v) for h, s, v in px if s > .3 and v > .25]
    if len(col) < .2*len(px):
        return 500 + round((1 - sum(v for _, _, v in px)/len(px))*100)
    x = sum(w*math.cos(2*math.pi*h) for h, w in col); y = sum(w*math.sin(2*math.pi*h) for h, w in col)
    return round((math.atan2(y, x)/(2*math.pi) % 1)*360)
for r in rows:
    r['hu'] = _hue(r['img']) if r['img'] else 999
data = json.dumps({'items': rows, 'sets': sets, 'buy': buy, 'tables': tables, 'all': allrows, 'tsize': tsize, 'sellers': sellers}, ensure_ascii=False).replace('</', '<\\/')
page = open(sys.argv[4]).read().replace('__DATA__', data)
open(OUT, 'w').write(page)
print(len(rows), len(sets), [p['name'] for s in sets for p in s['parts'] if not p['found']])
