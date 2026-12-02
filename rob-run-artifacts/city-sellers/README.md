# City Sellers

`city-sellers.html` lists everything the 8 Looty Bay city dealers sell, grouped by seller, with each item's image, dealer price, Fence price and Collection Table set tags. Published as the "City Sellers" artifact: https://claude.ai/artifact/Wq2Nd5qtGqcdN2iVV7QoQa

- `wikily_sellers_raw.json`: stock and prices from all 8 tabs of https://wikily.gg/rob-run/sellers (read 2026-12-02; wiki numbers as of the 17 Nov 2026 game update). wikily.gg blocks the cloud container, so it was read through the desktop app's browser.
- `template.html` + `build.py`: run `python3 build.py` here to rebuild. Images and Fence prices come from `../item-catalog/catalog.json` (matched by name, then rarity for tiered items).
