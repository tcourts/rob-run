// Copies only the pages the app ships (no design drafts, backups or scrape data) from
// ../rob-run-artifacts into ./web, keeping the same folder layout so relative links
// between pages (e.g. Keep or Drop's Tools tab -> ../route/rob-run-route.html) keep working.
const fs = require('fs');
const path = require('path');

const SRC = path.join(__dirname, '..', 'rob-run-artifacts');
const OUT = path.join(__dirname, 'web');

// [source relative to rob-run-artifacts, required?]
const FILES = [
  'item-catalog/keep-or-drop.html', // home page
  'item-catalog/gallery.html',
  'item-catalog/images',            // item pictures used by Keep or Drop and the catalog
  'route/rob-run-route.html',
  'collections/loot-order-warehouse.html',
  'looty-bay/loot-lab.html',
  'looty-bay/loot-curve.html',
  'maps/looty-bay-poi-map.png',
];

fs.rmSync(OUT, { recursive: true, force: true });
let count = 0;
for (const rel of FILES) {
  const from = path.join(SRC, rel);
  if (!fs.existsSync(from)) throw new Error('Missing ' + rel + ' (build it first)');
  const to = path.join(OUT, rel);
  fs.mkdirSync(path.dirname(to), { recursive: true });
  fs.cpSync(from, to, { recursive: true });
  count += fs.statSync(from).isDirectory() ? fs.readdirSync(from).length : 1;
}
console.log(`Staged ${count} files into ${path.relative(process.cwd(), OUT) || OUT}`);
