# Rob Run Toolkit

Fan-made planning tools for the game **Rob Run**, built to answer one question: what's the fastest way to earn money over a wipe? It tells you what loot to keep or drop, which collection sets to chase, where to raid, and what to buy next.

## Download

Get the latest installer from **[Releases](https://github.com/tcourts/rob-run/releases/latest)**:

| System | File | First launch |
|---|---|---|
| Windows 10/11 | `Rob-Run-Toolkit-<version>-win-x64.exe` | Windows may show "Windows protected your PC" because the app isn't code-signed. Click **More info → Run anyway**. It installs in a few seconds and adds a desktop shortcut. |
| macOS | `Rob-Run-Toolkit-<version>-mac-universal.dmg` | Drag the app to Applications. The first time, **right-click the app → Open → Open**, because it isn't signed with an Apple developer ID. |

The Windows app updates itself: when a new version is out it downloads in the background and asks you to restart. On Mac, it tells you a new version is out and links to the download.

## What's inside

The app opens on **Keep or Drop**. Its tabs:

- **✅ Checklist**: wipe roadmap of Trade Laptop purchases, your current kit, and cash on hand.
- **🧱 Wall**: every collection-set item by rarity, with LOOT ONLY and clerk-buyable tags.
- **📚 Sets**: pin collection sets and get one combined shopping/loot list with where to find each item.
- **🎯 Raid**: which POIs to hit for the sets on your table.
- **🧺 Basic ×5**: POI priority for stockpiling five crates of each Basic set.
- **🏪 City Sellers**: what each city dealer sells and for how much.
- **📝 Notes**: your own notes pages.
- **🧰 Tools**: the other pages, opened inside the app: Route planner, Loot order & Warehouse plan, Loot Lab, Loot Curve, Item catalog, and the POI map.

Search any item from the top bar (press `/`).

## Your data

Everything you enter stays on your computer. Nothing is uploaded. The app keeps its own save, separate from any browser.

To move progress between the app, a browser, or another computer, open **Checklist → Backup**, copy the text, and paste it into **Load backup** on the other side. The backup holds your checklist, kit, notes, sightings and raid stock. Pinned sets and display settings are not included, so set those again.

## Fair play

The toolkit is manual entry only. It never reads the game's files or memory, never talks to the game or its servers, and doesn't automate anything. Rob Run uses Easy Anti-Cheat, and the toolkit stays well clear of it: it's no different from a spreadsheet or a wiki open on a second screen.

## Credits and sources

Not affiliated with or endorsed by the developers of Rob Run. Game names, item names and item pictures belong to their owners.

Item data, prices and pictures were collected from community sources: [robrun.info](https://robrun.info), [robrunwiki.com](https://robrunwiki.com), [robrun-wiki.com](https://robrun-wiki.com) and [wikily.gg](https://wikily.gg/rob-run). Drop sightings and strategy numbers are from our own play. Thanks to the people who maintain those sites.

---

## For developers

### Layout

- `rob-run-artifacts/item-catalog/` – Keep or Drop (`keep_template.html` + `keep.py` → `keep-or-drop.html`), item catalog, item images and data.
- `rob-run-artifacts/route/`, `looty-bay/`, `collections/`, `maps/` – the pages shown in the Tools tab.
- `rob-run-artifacts/city-sellers/`, `docs/` – City Sellers source and research notes.
- `rob-run-artifacts/design/` – mockups and old builds. Not shipped in the app.
- `desktop/` – the Electron app. `stage.js` copies only the shipped pages into `desktop/web/`.
- `tools/drop-logger/` – optional screenshot drop logger (runs only when you trigger it).

### Rebuild Keep or Drop after editing the template

```
cd rob-run-artifacts/item-catalog
python3 keep.py catalog.json ../collections/collection-sets.md keep-or-drop.html keep_template.html
```

### Run the app locally

```
cd desktop
npm install
npm start          # stages the pages and opens the app
npm run dist:win   # Windows installer in desktop/dist (run on Windows)
npm run dist:mac   # Mac .dmg (run on a Mac)
```

### Publish a new version

GitHub Actions builds the Windows and Mac installers on every pull request that touches the app or its pages (download them from the run's Artifacts). To publish a release that users see and the Windows app updates to, push a version tag:

```
git tag v1.0.1
git push origin v1.0.1
```

The workflow sets the app version from the tag and uploads the installers to a GitHub Release.
