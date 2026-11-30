# Rob Run POI Drop Database: Sources and Plan

Nov 27, 2026 · @Tim Courts

## Bottom line

No site publishes drop percentages. The best we can build is the game's loot structure: each building has container types (jewelry spots, market alcohol shelves, trash cans, cabinets), and each container type has a list of items it can roll. From that we can rank POI types by **what share of their loot list is collection-set items**, weighted by the counts one wiki exposes. Real percentages then come from Tim's own logged raids.

Recommended backbone: **robrunwiki.com** (built from the game client files, v0.7.0, item sources given as container types with counts). Join it to **robrun.info** for building names, and use **wikily.gg** location pages as a cross-check.

## Source comparison

| Source | Items | How it says where items drop | Drop rates | Freshness | Can we scrape it? |
| --- | --- | --- | --- | --- | --- |
| robrunwiki.com | 563 (23 categories), 199 valuables | Per item: container type with a count, e.g. Diamond Breeze Bottle = market alcohol x12, bar x10, alcohol crates x8, alcohol shelves x2, plus named places. Harley Wanger Card = trash cans x53 / x2. | None. The xN is undefined; likely loot-table entries or spot counts. | Game client data, v0.7.0, checked 13 Nov 2026 | Server-rendered tables. Offers open CSVs (items.csv 563 rows, map-points.csv 927 rows with building + loot-entry count) under an attribution licence. CSVs and pages are blocked from our cloud machine's direct download; readable page by page through the fetch tool, or in one go from Tim's laptop browser. |
| robrun.info | 546 | Per item: "How to get" with building, area and count per spot | None | Current (the other wikis copy it) | Blocked from the cloud; works in the Claude desktop browser on Tim's laptop. Scrape already planned there. |
| wikily.gg | 248 valuables, 38 tools, 37 locations | Reverse view: each location page lists containers (e.g. Jewelry Store East: 4 cabinets, 8 jewelry spots, 1 register) and "possible loot". Item pages have no sources. Loot map: 688 spots in 20 categories. | None | 17 Nov 2026 update | Server-rendered, readable from the cloud via the fetch tool. Map markers are JS-only. |
| robrun-wiki.com | \~515 across 11 categories, 233 valuables | Per item: named buildings (Diamond Breeze = 3 convenience stores + 2 cafés). Places index: 28 buildings with item counts. | None | 21 Nov 2026 | Static site, but its item data is copied from robrun.info, and 4 places (incl. both jewelry stores) have no item list. |

## What the sample showed

- **Container type is the right unit, not building.** robrunwiki lists Diamond in Case under "jewelry x18", yet wikily's Jewelry Store East page doesn't list it as possible loot. The store-level lists are incomplete; the container-level lists come straight from game files.
- **The sources disagree on some items.** wikily says Harley Wanger Card ($217k Exotic) has no seller, loot or reward in the game data. robrunwiki says trash cans. Flag these and check in game.
- **Category tables are lossy.** robrunwiki's category table shows Camping Stove as "Not specified", but its item page says Armor Dealer. Always read item pages, not just tables.
- **Many set items are random furniture/chest drops** (from earlier work). Those land in a catch-all "cabinets / cupboards and drawers" pool that every building has, so they dilute every POI equally.

## Recommended pipeline

1. **Laptop session (one sitting, fits the planned robrun.info scrape).** In the Claude desktop browser: download robrunwiki's items.csv and map-points.csv, scrape the 563 robrunwiki item pages for their "Where to find" lines with xN, and scrape robrun.info items (already planned). Save raw files to Documents/Rob Run Modeling/raw/.
2. **Cloud fallback if the laptop stays off.** Read robrunwiki item pages through the fetch tool. Slower (hundreds of fetches), so start with the \~120 collection-set items plus the container types they use.
3. **Cross-check.** Pull wikily's 37 location pages for container counts per building and possible loot. Flag every item where sources disagree.
4. **Normalize.** Map container names across sites to one list (jewelry, market alcohol, trash cans, cabinets, car parts crates, drug shelves, electronics, cash registers, etc.), and map buildings to POI types (convenience store, jewelry store, gun shop, pharmacy, café, gas station...). Match items across sites by English name with an alias table.
5. **Analyze.** For each POI type: items in its pool, how many are collection-set items, weighted share using xN, and collection-crate value reachable. Rank.
6. **Calibrate with real raids.** Use the Loot Lab field log (it already records POI, containers and items per visit) to turn shares into actual rates.

## Schema

| Table | Columns |
| --- | --- |
| items | item\_id, name, aliases, category, rarity, fence\_l1, fence\_l5, stack\_size, size, set\_ids, is\_set\_item |
| container\_types | container\_key (e.g. jewelry, trash\_cans), display\_name, is\_random\_pool |
| item\_drops | item\_id, container\_key, weight\_n (the xN), source\_site, game\_version, checked\_on, disputed |
| buildings | building\_id, name, district, poi\_type |
| building\_containers | building\_id, container\_key, count (from map-points / wikily / robrun.info) |
| sets | set\_id, list (basic/additional/special/unique), crate\_value, items with qty (already in collection-sets.md) |
| field\_visits | from the Loot Lab log: poi, containers opened, items found |

Key view: **poi\_type\_score** = per POI type, sum over its containers of (count x weight of set items) / (count x weight of all items), plus crate value per raid.

## Open questions for Tim

- Is the Harley Wanger Card actually findable in trash cans?
- Do cabinets/drawers in shops roll the same random pool as anywhere else, or a shop-specific one?

Sources: ROB RUN Wiki (robrunwiki.com, game v0.7.0), robrun.info, wikily.gg, robrun-wiki.com.
