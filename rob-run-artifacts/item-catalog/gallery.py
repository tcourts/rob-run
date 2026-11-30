import json, sys
OUT = sys.argv[1]
d = json.load(open(f'{OUT}/items.json'))
TB = json.load(open(sys.argv[2]))['tables']
data = json.dumps(d['items'], ensure_ascii=False).replace('</', '<\\/')
tb = json.dumps(TB, ensure_ascii=False)
page = r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rob Run Item Catalog</title>
<style>
:root{--bg:#f6f5f2;--card:#fff;--ink:#1d1d1b;--mute:#6b6a66;--line:#e2e0da;--acc:#2a6df4;
--r1:#9a9894;--r2:#3aa11b;--r4:#b04fd0;--r5:#c79a00;--r6:#d93f3f}
@media (prefers-color-scheme:dark){:root{--bg:#141413;--card:#1f1f1d;--ink:#eceae4;--mute:#a09e98;--line:#33322f;--acc:#7aa5ff}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
header{padding:20px 16px 8px;max-width:1300px;margin:auto}h1{margin:0 0 4px;font-size:22px}h2{font-size:16px;margin:18px 0 8px}
.mute{color:var(--mute)}main{max-width:1300px;margin:auto;padding:0 16px 40px}
table{border-collapse:collapse;width:100%;background:var(--card);border:1px solid var(--line);border-radius:8px;overflow:hidden}
th,td{text-align:left;padding:6px 10px;border-bottom:1px solid var(--line);vertical-align:top}th{font-size:12px;color:var(--mute);font-weight:600}
td.n{font-variant-numeric:tabular-nums;text-align:right;width:70px}tr.sel{outline:2px solid var(--acc)}tbody tr{cursor:pointer}
.wrap{overflow-x:auto}
.controls{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0;position:sticky;top:0;background:var(--bg);padding:8px 0;z-index:2}
input,select{font:inherit;padding:6px 8px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--ink)}
input[type=search]{flex:1;min-width:180px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:10px}
.card{background:var(--card);border:1px solid var(--line);border-top:4px solid var(--rc,var(--line));border-radius:8px;padding:10px;display:flex;flex-direction:column;gap:4px}
.card img{width:100%;height:120px;object-fit:contain;border-radius:6px;background:radial-gradient(circle at 50% 45%,color-mix(in srgb,var(--rc) 50%,transparent),color-mix(in srgb,var(--rc) 18%,transparent))}
.card b{color:var(--rc)}.card b{font-size:13px}.price{font-weight:600}
.tag{display:inline-block;font-size:11px;padding:1px 6px;border-radius:10px;background:var(--bg);border:1px solid var(--line);margin:1px 2px 1px 0}
.tag.set{border-color:var(--acc);color:var(--acc)}.small{font-size:12px}a{color:var(--acc)}
footer{max-width:1300px;margin:auto;padding:0 16px 30px;font-size:12px}
</style></head><body>
<header><h1>Rob Run Item Catalog</h1><div class="mute" id="sub"></div></header>
<main>
<h2>Loot tables by size (smallest first)</h2>
<p class="mute small">Each container type rolls from one loot table. The fewer items in a table, the better your odds that a roll is the specific item you need. Click a row to filter the gallery.</p>
<div class="wrap"><table id="lt"><thead><tr><th>Loot table</th><th class="n">Items</th><th class="n">In a set</th><th>Found in</th><th>Collection-set items</th></tr></thead><tbody></tbody></table></div>
<h2>All loot by POI type (smallest first)</h2>
<p class="mute small">Every distinct item a store type can give, across all its loot tables and fixed spots, not counting Cash and Mini Drill. Click a row to filter the gallery.</p>
<div class="wrap"><table id="poi"><thead><tr><th>POI type</th><th class="n">Items</th><th class="n">For sale</th><th class="n">In a set</th><th>Collection-set items here</th></tr></thead><tbody></tbody></table></div>
<p class="mute small" id="rand"></p>
<div class="controls">
<input type="search" id="q" placeholder="Search items">
<select id="poiSel"><option value="">All POI types</option></select>
<select id="tblSel"><option value="">All loot tables</option></select>
<select id="src"><option value="">Any source</option></select>
<select id="cat"><option value="">All categories</option></select>
<select id="rar"><option value="">All rarities</option></select>
<select id="sale"><option value="">For sale or not</option><option value="1">For sale only</option></select>
<select id="setf"><option value="">Any set</option><option value="1">In a collection set</option></select>
<select id="sort"><option value="name">Sort: name</option><option value="price">Sort: sell price</option></select>
</div>
<div class="mute small" id="count"></div>
<div class="grid" id="grid"></div>
</main>
<footer class="mute">Item data and images: robrun.info item pages (scraped 27 Nov 2026). Loot tables and building loot lists: <a href="https://robrunwiki.com/en/items/">ROB RUN Wiki</a> item, building and map-point data, game version 0.7.0. Equipment table in gun shops and the police station is inferred from weapon-parts spots. Collection sets: robrun-wiki.com and wikily.gg. For personal use only; not for republishing.</footer>
<script>
const D=__DATA__;const TB=__TB__;
const RC={Common:'var(--r1)',Uncommon:'var(--r2)',Epic:'var(--r4)',Legendary:'var(--r5)',Exotic:'var(--r6)'};
const $=s=>document.querySelector(s), fmt=n=>n==null?'':'$'+n.toLocaleString();
document.getElementById('sub').textContent=`${D.length} items · ${D.filter(i=>i.for_sale).length} for sale · ${D.filter(i=>i.poi_types.length).length} tied to a POI`;
const P={};D.forEach(i=>i.poi_types.forEach(p=>{(P[p]=P[p]||[]).push(i)}));
const rows=Object.entries(P).map(([p,l])=>{const d=l.filter(i=>!i.universal);return{p,n:d.length,s:d.filter(i=>i.for_sale).length,set:l.filter(i=>i.collection_sets.length)}}).sort((a,b)=>a.n-b.n||a.p.localeCompare(b.p));
const tb=$('#poi tbody');rows.forEach(r=>{const tr=document.createElement('tr');tr.innerHTML=`<td>${r.p}</td><td class="n">${r.n}</td><td class="n">${r.s}</td><td class="n">${r.set.length}</td><td class="small">${r.set.map(i=>i.name+' <span class="mute">('+i.collection_sets.join(', ')+')</span>').join('<br>')}</td>`;tr.onclick=()=>{$('#poiSel').value=$('#poiSel').value===r.p?'':r.p;render()};tr.dataset.p=r.p;tb.appendChild(tr)});
const BY=Object.fromEntries(D.map(i=>[i.id,i]));const lt=Object.entries(TB).map(([k,t])=>{const its=t.items.map(i=>BY[i]).filter(Boolean);return{k,its,poi:t.poi,set:its.filter(i=>i.collection_sets.length)}}).sort((a,b)=>a.its.length-b.its.length);
lt.forEach(r=>{const tr=document.createElement('tr');tr.innerHTML=`<td>${r.k}</td><td class="n">${r.its.length}</td><td class="n">${r.set.length}</td><td class="small">${r.poi.join(', ')}</td><td class="small">${r.set.map(i=>i.name+' <span class="mute">('+i.collection_sets.join(', ')+')</span>').join('<br>')}</td>`;tr.dataset.t=r.k;tr.onclick=()=>{$('#tblSel').value=$('#tblSel').value===r.k?'':r.k;render()};$('#lt tbody').appendChild(tr)});
const rnd=D.filter(i=>i.source_kind.startsWith('Random'));
$('#rand').textContent=`Not in the table: ${rnd.length} items (${rnd.filter(i=>i.for_sale).length} for sale) drop at random from safes, cabinets and furniture anywhere on the map, so no store type is better for them. Trash-can loot (cards, comics, magazines, decks, toys) comes from street trash cans, not buildings.`;
const fill=(sel,vals)=>vals.forEach(v=>{const o=document.createElement('option');o.value=o.textContent=v;$(sel).appendChild(o)});
fill('#poiSel',rows.map(r=>r.p));fill('#tblSel',lt.map(r=>r.k));fill('#src',[...new Set(D.map(i=>i.source_kind))].sort());fill('#cat',[...new Set(D.map(i=>i.category))].sort());fill('#rar',['Common','Uncommon','Epic','Legendary','Exotic']);
function render(){const q=$('#q').value.toLowerCase(),tb=$('#tblSel').value,p=$('#poiSel').value,s=$('#src').value,c=$('#cat').value,r=$('#rar').value,sa=$('#sale').value,st=$('#setf').value;
let L=D.filter(i=>(!q||(i.name+' '+i.type+' '+i.buildings.join(' ')).toLowerCase().includes(q))&&(!p||i.poi_types.includes(p))&&(!tb||i.loot_tables.includes(tb))&&(!s||i.source_kind===s)&&(!c||i.category===c)&&(!r||i.rarity===r)&&(!sa||i.for_sale)&&(!st||i.collection_sets.length));
L.sort($('#sort').value==='price'?(a,b)=>(b.sell_price||0)-(a.sell_price||0):(a,b)=>a.name.localeCompare(b.name));
document.querySelectorAll('#lt tbody tr').forEach(tr=>tr.classList.toggle('sel',tr.dataset.t===tb));document.querySelectorAll('#poi tbody tr').forEach(tr=>tr.classList.toggle('sel',tr.dataset.p===p));
$('#count').textContent=L.length+' shown';
$('#grid').innerHTML=L.map(i=>`<div class="card" style="--rc:${RC[i.rarity]||'var(--line)'}"><img loading="lazy" src="${i.image_file}" alt=""><b>${i.name}</b><span class="small mute">${i.rarity} · ${i.type}${i.size?' · '+i.size:''}${i.stack?' · stack '+i.stack:''}</span><span class="price">${fmt(i.sell_price)}</span><span class="small">${i.poi_types.length?i.poi_types.map(t=>'<span class="tag">'+t+'</span>').join(''):'<span class="mute">'+i.source_kind+'</span>'}</span>${i.collection_sets.length?'<span>'+i.collection_sets.map(t=>'<span class="tag set">'+t+'</span>').join('')+'</span>':''}<a class="small" href="${i.page_url}">robrun.info page</a></div>`).join('')}
['#q','#tblSel','#poiSel','#src','#cat','#rar','#sale','#setf','#sort'].forEach(s=>$(s).addEventListener('input',render));render();
</script></body></html>'''
open(f'{OUT}/gallery.html', 'w').write(page.replace('__DATA__', data).replace('__TB__', tb))
