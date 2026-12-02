#!/usr/bin/env python3
"""Build city-sellers.html: every city dealer's stock with item image and price.

Data: wikily_sellers_raw.json (scraped from https://wikily.gg/rob-run/sellers,
all 8 tabs, 2026-12-02; wiki numbers as of the 17 Nov 2026 game update).
Images and fence prices: ../item-catalog/catalog.json + images/.

Run from this folder:  python3 build.py
"""
import base64, html, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
CAT_DIR = os.path.join(HERE, "..", "item-catalog")

SELLERS = [  # (wikily tab key, display name, what they're about)
    ("weapon", "Weapon", "Guns, ammo, flashbangs and the weapons set pieces"),
    ("armor", "Armor", "Body armor, bags, pouches, plates and camping gear"),
    ("electronics", "Electronics", "Laptops, phones, consoles, raid tools and base security"),
    ("jewelry", "Jewelry", "Earrings, rings, watches and necklaces"),
    ("alcohol", "Alcohol", "Four bottles, all also stocked by Comics and alcohol"),
    ("comics-and-alcohol", "Comics and alcohol", "Bottles, comics, cards, magazines and odds and ends"),
    ("medicine", "Medicine", "Heals, injectors and the medical set pieces"),
    ("car-parts", "Car parts", "Car upgrades plus two set pieces"),
]
RARITY_ORDER = {"Common": 0, "Uncommon": 1, "Epic": 2, "Legendary": 3, "Exotic": 4}


def money(n):
    return "${:,}".format(n)


def main():
    raw = json.load(open(os.path.join(HERE, "wikily_sellers_raw.json")))
    items = json.load(open(os.path.join(CAT_DIR, "catalog.json")))["items"]
    by_name = {}
    for it in items:
        by_name.setdefault(it["name"].lower(), []).append(it)

    def match(name, rarity):
        cands = by_name.get(name.lower(), [])
        if len(cands) > 1:
            cands = [c for c in cands if c["rarity"] == rarity] or cands
        if len(cands) > 1:  # e.g. action_camera_1_cumulative vs _full: same image, prefer cumulative
            cands = sorted(cands, key=lambda c: c["id"].endswith("_full"))
        return cands[0] if cands else None

    img_cache, sellers_out, missing = {}, [], []
    for key, label, blurb in SELLERS:
        rows = []
        for name, url, rarity, price in raw[key]:
            it = match(name, rarity)
            img = ""
            if it and it.get("image_file"):
                path = os.path.join(CAT_DIR, it["image_file"])
                if os.path.exists(path):
                    if path not in img_cache:
                        img_cache[path] = "data:image/webp;base64," + base64.b64encode(open(path, "rb").read()).decode()
                    img = path
            if not img:
                missing.append(name)
            others = [l for k, l, _ in SELLERS if k != key and any(r[0] == name and r[2] == rarity for r in raw[k])]
            rows.append({
                "name": name, "rarity": rarity, "price": int(re.sub(r"[^\d]", "", price)),
                "fence": it["sell_price"] if it else None,
                "sets": it["collection_sets"] if it else [],
                "img": img, "also": others,
                "wiki": "https://wikily.gg" + url,
            })
        sellers_out.append((key, label, blurb, rows))

    # images go in a JS map once each, referenced by key (several items appear at two sellers)
    img_keys = {p: "i%d" % n for n, p in enumerate(img_cache)}
    data = []
    for key, label, blurb, rows in sellers_out:
        for r in rows:
            r["img"] = img_keys.get(r["img"], "")
        data.append({"key": key, "label": label, "blurb": blurb, "items": rows})

    tpl = open(os.path.join(HERE, "template.html")).read()
    out = (tpl.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
              .replace("/*IMGS*/null", json.dumps({img_keys[p]: u for p, u in img_cache.items()}, separators=(",", ":"))))
    open(os.path.join(HERE, "city-sellers.html"), "w").write(out)
    n = sum(len(d["items"]) for d in data)
    print("wrote city-sellers.html: %d listings, %d images, %.1f KB" % (n, len(img_cache), len(out) / 1024))
    if missing:
        print("no image:", missing)


if __name__ == "__main__":
    main()
