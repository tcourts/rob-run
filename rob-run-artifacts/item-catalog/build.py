import json, re, csv, sys, os, html
RAW, WIKI, SETS, OUT, TABLES = sys.argv[1:6]
os.makedirs(OUT, exist_ok=True)
items = json.load(open(RAW))['items']
wiki = json.load(open(WIKI))
TB = json.load(open(TABLES))['tables']
tables_by_item = {}
for tname, t in TB.items():
    for iid in t['items']: tables_by_item.setdefault(iid, []).append(tname)


def poi_type(b):
    rules = [(r'Convenience|mini_market', 'Convenience Store'), (r'Electronics', 'Electronics Store'),
             (r'Equipment', 'Equipment Store'), (r'Gun Shop|weapon_shop', 'Gun Shop'), (r'Jewel', 'Jewelry Store'),
             (r'Pharmacy', 'Pharmacy'), (r'Hotel', 'Hotel'), (r'Cottage|Mansion|house|drug_house', 'Cottage / Mansion'),
             (r'Caf|Burgers', 'Café'), (r'Bank', 'Bank'), (r'Gas', 'Gas Station'), (r'Police', 'Police Station'),
             (r'Gallery', 'Art Gallery'), (r'Strip', 'Strip Club')]
    for r, n in rules:
        if re.search(r, b, re.I): return n
    return b

PROPER = {}
def nice(n):
    if n.lower() in PROPER: return PROPER[n.lower()]
    out = []
    for w in n.split():
        if re.search(r'\d', w) and not w.startswith('MK'): out.append(w)
        else: out.append('-'.join(x[:1].upper() + x[1:].lower() for x in w.split('-')))
    s = ' '.join(out)
    s = re.sub(r'\bMk(\d)', r'Mk\1', s); s = re.sub(r"'S\b", "'s", s)
    return s

# wiki building -> items
wiki_by_item = {}
for key, (title, dist, lst) in wiki.items():
    for iid, nm, price in lst:
        wiki_by_item.setdefault(iid, []).append({'building': title + (f' ({dist})' if dist else ''), 'key': key, 'wiki_price': price})

for key, (title, dist, lst) in wiki.items():
    for iid, nm, price in lst:
        nm = re.sub(r'(Valuables \(stolen\)|Medicine|Armor)$', '', nm).strip()
        PROPER[nm.lower()] = nm
# collection sets
sets_by_name = {}
section = None
for line in open(SETS):
    if line.startswith('## '):
        h = line[3:].strip()
        section = 'Basic' if h.startswith('Basic sets') else 'Additional' if h.startswith('Additional sets') else \
                  'Special' if h.startswith('Special') else 'Unique' if h.startswith('Unique') else None
        continue
    if not section or not line.startswith('|') or '---' in line: continue
    cells = [c.strip() for c in line.strip().strip('|').split('|')]
    if cells[0] in ('Set', '#'): continue
    if section in ('Basic', 'Additional'):
        label = f'{section}: {cells[0]}'; names = cells[1:4] + [cells[4] + ' (x10 filler)']
    else:
        label = f'{section} #{cells[0]}'; names = [x.strip() for x in cells[1].split(',')]
    for n in names:
        base = re.sub(r'\s*\(x10 filler\)|\s*x\d+$', '', n).strip()
        PROPER.setdefault(base.lower(), base)
        sets_by_name.setdefault(base.lower(), []).append(label)

UNIVERSAL = {'cash_1', 'mini_drill_1'}
rows = []
for it in items:
    iid = it['id']
    srcs = {}
    for f in it['found_at']:
        srcs.setdefault(poi_type(f['building']), set()).add(f['building'] + (f" · {f['area']}" if f['area'] else ''))
    if not iid.endswith('_cumulative'):
        for w in wiki_by_item.get(iid, []):
            srcs.setdefault(poi_type(w['key'] + ' ' + w['building']), set()).add(w['building'])
    for tname in tables_by_item.get(iid, []):
        for p in TB[tname]['poi']:
            srcs.setdefault(p, set()).add(f'{tname} loot table')
    h = it['how_to_get']
    if tables_by_item.get(iid) == ['Trash cans']: how = 'Street trash cans'
    elif srcs: how = 'POI loot'
    elif 'by chance' in h or 'very rare chance' in h: how = 'Random container drop (anywhere)'
    elif 'Trade Laptop' in h or "Lenny" in h: how = 'Bought / researched'
    elif 'Barter' in h: how = 'Barter'
    elif 'Dealer' in h: how = 'City dealer (buy)'
    elif 'Accumulation' in h or 'cumulative' in h: how = 'Cumulative item'
    elif not h: how = 'No source listed'
    else: how = 'Other'
    name = nice(it['name'])
    sets = sorted(set(sets_by_name.get(name.lower(), []) + sets_by_name.get(it['name'].lower(), [])))
    rows.append({
        'id': iid, 'name': name, 'category': it['group'], 'type': it['type'], 'rarity': it['rarity'],
        'for_sale': it['for_sale'], 'sell_price': it['sell_price'], 'size': it['size'], 'stack': it['stack'],
        'source_kind': how, 'poi_types': sorted(srcs), 'buildings': sorted({b for v in srcs.values() for b in v}),
        'collection_sets': sets, 'loot_tables': tables_by_item.get(iid, []), 'universal': iid in UNIVERSAL,
        'how_to_get': h[:300], 'image_file': it['image_file'], 'page_url': it['page_url']})

json.dump({'sources': ['robrun.info item pages (scraped 2026-11-27)', 'ROB RUN Wiki building loot lists, game v0.7.0 (https://robrunwiki.com/en/buildings/)', 'Collection sets: robrun-wiki.com + wikily.gg (project notes)'],
           'count': len(rows), 'items': rows}, open(f'{OUT}/items.json', 'w'), indent=1, ensure_ascii=False)
with open(f'{OUT}/items.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    cols = ['id','name','category','type','rarity','for_sale','sell_price','size','stack','source_kind','loot_tables','poi_types','buildings','collection_sets','image_file','page_url']
    w.writerow(cols)
    for r in rows: w.writerow([('; '.join(r[c]) if isinstance(r[c], list) else r[c]) for c in cols])

# POI summary
poi = {}
for r in rows:
    for p in r['poi_types']:
        d = poi.setdefault(p, {'all': [], 'distinct': [], 'sale': [], 'set': []})
        d['all'].append(r)
        if not r['universal']: d['distinct'].append(r)
        if r['for_sale'] and not r['universal']: d['sale'].append(r)
        if r['collection_sets']: d['set'].append(r)
summary = sorted(poi.items(), key=lambda kv: (len(kv[1]['distinct']), kv[0]))
with open(f'{OUT}/poi_summary.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['poi_type','distinct_items_excl_cash_drill','for_sale_items','collection_set_items','buildings','items','collection_set_items_list'])
    for p, d in summary:
        w.writerow([p, len(d['distinct']), len(d['sale']), len(d['set']),
                    '; '.join(sorted({b for r in d['all'] for b in r['buildings'] if poi_type(b) == p or True})) if False else '',
                    '; '.join(r['name'] for r in sorted(d['distinct'], key=lambda r: r['name'])),
                    '; '.join(f"{r['name']} [{', '.join(r['collection_sets'])}]" for r in d['set'])])
with open(f'{OUT}/loot_table_summary.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['loot_table','items','collection_set_items','found_in_poi_types','items_list','collection_set_items_list'])
    byid = {r['id']: r for r in rows}
    for tname, t in sorted(TB.items(), key=lambda kv: len([i for i in kv[1]['items'] if i in byid])):
        its = [byid[i] for i in t['items'] if i in byid]
        st = [r for r in its if r['collection_sets']]
        w.writerow([tname, len(its), len(st), '; '.join(t['poi']), '; '.join(r['name'] for r in its), '; '.join(f"{r['name']} [{', '.join(r['collection_sets'])}]" for r in st)])
kinds = {}
for r in rows: kinds[r['source_kind']] = kinds.get(r['source_kind'], 0) + 1
rand_sale = [r for r in rows if r['source_kind'].startswith('Random') and r['for_sale']]
print(json.dumps({'kinds': kinds, 'random_for_sale': len(rand_sale), 'summary': [(p, len(d['distinct']), len(d['sale']), len(d['set'])) for p, d in summary],
                  'set_items_matched': sum(1 for r in rows if r['collection_sets']), 'set_names': len(sets_by_name)}, indent=0))
