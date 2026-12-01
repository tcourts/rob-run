# Rob Run drop logger

Press a hotkey while looting, and a screenshot is saved with a timestamp plus POI and container tags. After the session, the screenshots are turned into real drop rates for each container.

## Is it safe with Easy Anti-Cheat?

It is built to be. It is a separate, ordinary Windows program, and it never opens, reads, hooks or injects into the game, and never sends keys or clicks to it. Hotkeys use the standard Windows `RegisterHotKey` call (the same one Discord and OBS use), with no keyboard hook. Screenshots copy the desktop the same way Snipping Tool and Win+PrtScn do. No tool can promise what an anti-cheat will decide, but this does nothing Kefir's rules ban (no memory reading, no traffic tampering, no automation).

## Install (once, on HomePC)

1. Install Python 3.11 or newer from https://www.python.org/downloads/ and tick **Add python.exe to PATH**.
2. Get the latest repo files: in `C:\Claude\Rob Run`, run `git pull`.
3. Open a terminal in `C:\Claude\Rob Run\tools\drop-logger` and run:
   ```
   pip install -r requirements.txt
   python logger.py --selftest
   ```
   It should end with `selftest OK`.
4. In Rob Run's settings, set the display mode to **Borderless / Windowed fullscreen**. In exclusive fullscreen, screenshots can come out black.

## During play

Double-click `start-logger.bat` before launching the game, and leave the window open.

| Key | What it does |
|---|---|
| **F8** | Screenshot a new container you just opened |
| **Shift+F8** | Another screenshot of the same container, if the loot needs a second screen |
| **F6** / Shift+F6 | Next / previous POI tag (spoken aloud) |
| **F7** / Shift+F7 | Next / previous container tag (spoken aloud) |
| **F9** | New raid (tags reset to Unknown) |
| **Shift+F9** | Void the last screenshot (a mistake or a blurry shot) |
| **Ctrl+F8** | Say the current raid, POI, container and open count |

A high beep means saved, a low beep means voided, and a long low buzz means the capture failed.

Tips for clean data:
- Take one F8 per container, with the loot window fully visible, **before** you take anything out.
- Screenshot empty containers too. Empties are part of the drop rate.
- Tags are optional. If you forget, leave them on Unknown and Claude will work out the container from the screenshot where it can.

Files go to `C:\Claude\Rob Run\drop-logs\<date>\`, with names like `083015_r02_o014_bank_safe.png`, plus a `log.csv`. To change the keys, the POI and container lists, or the folder, edit `config.json`. A hotkey is taken away from the game while the logger runs, so pick keys the game doesn't use.

## After the session

1. Run `python analyze.py prepare "C:\Claude\Rob Run\drop-logs\2026-12-02"`. This makes `opens.csv`, a blank `observations.csv`, and `review.zip` (small copies of the screenshots).
2. Ask Claude in the Rob Run project to read the session. If the PC is on, Claude reads the folder directly. If it's off, drop `review.zip` into the chat. Claude fills `observations.csv` with one row per item seen (or `(empty)`), using catalog names.
3. Run `python analyze.py check` to flag item names that don't match the catalog.
4. Run `python analyze.py rates`, which rebuilds `drop-logs/results/` from every session:
   - `drop_rates.csv`: for each container (and each POI + container), every item's **rate** (the share of opens that had it), a 95% **low/high** range, average quantity and **$ per open**.
   - `containers.csv`: opens, empty share, items per open and $ per open for each container.
   - `drop_rates.json`: the same data, ready to feed the item catalog and the Keep or Drop Raid tab.

The low/high range tells you when to trust a number. After 10 opens a 30% item could really be anywhere from 11% to 60%. After 50 opens that narrows to about 19% to 44%.

The screenshots stay on the PC because git ignores them, so `log.csv`, `observations.csv` and `results/` get backed up by the hourly auto-backup.
