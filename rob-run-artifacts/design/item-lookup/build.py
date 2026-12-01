import json,re
s=open('/mnt/project-files/set-pins/v7/keep-or-drop.html').read()
i=s.index('const DATA=')+11
d,_=json.JSONDecoder().raw_decode(s[i:])
cat=json.load(open('/mnt/user-data/uploads/Rob Run/rob-run-artifacts/item-catalog/catalog.json'))['items']
lt=json.load(open('/mnt/user-data/uploads/Rob Run/rob-run-artifacts/item-catalog/loot_tables.json'))['tables']
buy={x['id']:x for x in d['buy']}
cut=lambda u:re.split(r'Where it|May appear',u or '')[0].strip()
out={}
for c in cat:
  h=re.sub(r'Trade Laptop(tier [IV]+)?','|',(c['how_to_get'] or '').replace('Citizens only','|').replace('Purchase','|'))
  dl=list(dict.fromkeys(x.strip() for x in re.findall(r'([A-Z][A-Za-z’\' ]*?Dealer)price',h)))
  tree=re.search(r'([A-Z][a-z]+’s Tree)',h)
  b=buy.get(c['id'],{})
  out[c['name'].lower()]=dict(ty=c['type'],cat=c['category'],src=c['source_kind'],dl=' / '.join(dl),dp=round(c['sell_price']*7.5) if dl and c['sell_price'] else None,
    bp=b.get('bp'),res=b.get('res'),tier=b.get('tier'),tree=tree.group(1) if tree else '',unl=cut(b.get('unl')),tabs=[[t,len(lt[t]['items']) if t in lt else None] for t in c['loot_tables']],bld=[x for x in c['buildings'] if 'loot table' not in x],url=c['page_url'],
    next=[x['n'] for x in d['buy'] if cut(x.get('unl')).lower()==c['name'].lower()])
cj='<script>const CAT='+json.dumps(out,separators=(',',':'))+';</script>'
inj=open('inject.html').read()
k=s.rindex('</body>')
open('mock.html','w').write(s[:k]+cj+inj+s[k:])
