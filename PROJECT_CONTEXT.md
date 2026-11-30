# Rob Run project: context for a new Claude instance

## Who and why
Tim plays Rob Run, a looting/raid game. The goal is to **maximize dollars earned over time**: progress through a wipe efficiently, choose the best places to raid, and complete Collection Table sets.

## Current focus
- Build an item → POI (point of interest / store type) drop database. Use it to find which POI type gives the best odds of collection-set items, then focus raids there.
- Wipe roadmap and kit planning, in keep-or-drop.html.

## Modeling rules (from Tim)
- Ignore "anywhere" loot (random drops from safes, cabinets and furniture, cash, mini drill) when comparing POI pools. Compare only POI-specific loot.
- The smallest loot *table* sets the odds, because one drop rolls one table.

## Files (project folder; also in exports/rob-run-artifacts.zip)
Local working folder is migrating to **C:\Claude\Rob Run** on Windows "HomePC". The old one was ~/Documents/Rob Run Modeling on the Mac laptop.
- `item-catalog/keep-or-drop.html`: main tool, built by `keep.py` + `keep_template.html`. Tabs:
  - **Checklist** (wipe roadmap): sections of Trade Laptop purchases (DATA.buy: price, research cost, tier, unlock). Click = bought; Ctrl/Cmd/right-click = select for a subset sum; cash on hand; edit mode. Saved in localStorage `rr_cl`, with a Backup text box.
  - **Current kit**: click inventory slots (primary, secondary, armor, bag, belt, ammo/plates/meds/grenades with qty) to equip from DATA.kit. The right panel shows rebuy cost at laptop prices; loot-only items are flagged. Saved in `rr_kit`. Ammo has no catalog price.
  - **Sets**: pin up to 6 collection sets (`rr_pins`). Pinned sets show a combined Focus list (quantities summed across sets) and a "where to find them" POI filter.
  - Wall and keep/drop tabs.
- `item-catalog/gallery.html` + `images/`: catalog of 546 items. `catalog.csv/json`, `poi_summary.csv`, `loot_tables.json`, `loot_table_summary.csv`, `build.py`, `gallery.py`.
- `collections/`: collection-sets.md (all 34 Collection Table recipes), clerk-vs-collections.md, items-not-in-sets.md.
- `looty-bay/loot-lab.html` (POI drop-type grouping, stacking, PEV route model) and `loot-curve.html` (Monte Carlo raid loot + death hazard, best stopping point).
- Published artifacts: "Rob Run Route" (objective route planner), "Looty Bay Loot Lab", "Rob Run Loot Curve". Doc: "Rob Run Collection Sets: Where to Get Every Item".

## Constraints
- robrun.info (the data source) blocks cloud access. It can only be reached through the browser on Tim's own computer.
- Page progress lives in browser localStorage. Use each page's Backup box when switching machines.

## Open in-game questions for Tim
Do duplicate purples stack? How many bag slots before the Sports Bag? Do Epic crates go in the bag or in your hands? Can trash cans be searched unmasked? Can clerks be reached mid-raid? Do gun shops or police roll the Equipment table?

## Ideas backlog
- Risk modeling: death probability per strategy, survival/hazard curves over raid time, strategies graphed against each other, risk-adjusted EV per hour (Tim will supply real values).
- Unfinished thought from Tim: "Is the best strategy to bring in two..." (ask him to finish it).
