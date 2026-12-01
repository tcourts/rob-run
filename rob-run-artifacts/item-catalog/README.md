# Rob Run item catalog

**In raid:** open `keep-or-drop.html`. Type an item name (press / to jump to the search box) and it shows KEEP (needed for a set you haven't finished), HAVE, SELL (worth at least your threshold) or DROP. Use the Set tracker tab to tick off set items you already own; ticks are saved in that browser.

**Wall tab:** set items you can only get in a raid show a yellow LOOT ONLY badge; items a city clerk sells show 🛒 and the clerk price. "Hide clerk-buyable items" leaves only the loot-only ones (remembered in that browser).

**Loot order and Warehouse storage plan:** `../collections/loot-order-warehouse.html`.

Open `gallery.html` in a browser. It must sit next to the `images/` folder.

- `gallery.html`: every item with its image, price, size, stack, POI types and collection sets, plus a table of loot pool size per POI type (smallest first). Filters for POI, source, category, rarity, for sale, and collection sets.
- `catalog.csv` / `catalog.json`: the same data as a spreadsheet and as JSON.
- `loot_table_summary.csv`: each container loot table (rings, watches, electronics, etc.) with its item count, where it's found and its collection-set items, smallest first.
- `poi_summary.csv`: item count per POI type, with the item list and the collection-set items found there.
- `items.json` + `images/`: the raw scrape from robrun.info (27 Nov 2026).

How sources were classified: "POI loot" = the item is in a container loot table found in that store type (ROB RUN Wiki item pages + map points), or robrun.info / ROB RUN Wiki list it at a fixed spot there. Equipment in gun shops and the police station is inferred from their weapon-parts spots. "Random container drop" = robrun.info says it drops by chance from safes, cabinets, etc. anywhere. Cash and Mini Drill are left out of pool sizes because they drop almost everywhere. Cumulative refill items (Action Camera, Code Tablet, USB Hacking Tool) are not counted as loot.

Sources: robrun.info item pages; building loot lists from ROB RUN Wiki (https://robrunwiki.com/en/buildings/), game v0.7.0; collection sets from robrun-wiki.com and wikily.gg. For personal use: robrun.info does not allow republishing its data.
