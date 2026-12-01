"""Turn drop-logger sessions into per-container drop rates.

Steps after a play session:
  1. python analyze.py prepare <day folder>
       Drops voided shots, writes opens.csv (one row per container you opened)
       and an observations.csv to fill in, and packs review.zip (small JPEGs +
       the CSVs) to hand to Claude if the PC is offline.
  2. Claude (or you) fills observations.csv: one row per item seen in an open,
     or one row with item "(empty)" for an empty container.
  3. python analyze.py check <day folder>   flags item names not in the catalog.
  4. python analyze.py rates                 rebuilds drop-logs/results/ from
       every day's observations.csv.

Read the rates like this: "rate" is the share of opens of that container that
had the item at least once. low/high is a 95% range (Wilson). With few opens
the range is wide; it narrows as you log more.
"""

from __future__ import annotations

import argparse
import csv
import difflib
import json
import math
import zipfile
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
CATALOG = REPO / "rob-run-artifacts" / "item-catalog" / "catalog.json"
OBS_FIELDS = ["open_id", "raid", "poi", "container", "item", "qty", "note"]
EMPTY = "(empty)"


def default_logs_dir() -> Path:
    try:
        cfg = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
        p = Path(cfg["output_dir"])
        if p.exists():
            return p
    except Exception:
        pass
    return REPO / "drop-logs"


def read_csv(path: Path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def load_catalog():
    if not CATALOG.exists():
        return {}
    items = json.loads(CATALOG.read_text(encoding="utf-8"))["items"]
    return {i["name"].lower(): i for i in items}


# ---- prepare ---------------------------------------------------------------
def opens_from_log(day: Path):
    rows = read_csv(day / "log.csv")
    void = {r["file"] for r in rows if r["event"] == "void"}
    opens = {}
    for r in rows:
        if r["event"] not in ("capture", "capture_more") or r["file"] in void:
            continue
        o = opens.setdefault(int(r["open_id"]), {
            "open_id": int(r["open_id"]), "raid": r["raid"], "time": r["time"],
            "poi": r["poi"], "container": r["container"], "files": []})
        o["files"].append(r["file"])
    return [opens[k] for k in sorted(opens)]


def cmd_prepare(day: Path, max_width: int):
    opens = opens_from_log(day)
    rows = [{**o, "files": " ".join(o["files"])} for o in opens]
    write_csv(day / "opens.csv", ["open_id", "raid", "time", "poi", "container", "files"], rows)

    obs = day / "observations.csv"
    if not obs.exists():
        write_csv(obs, OBS_FIELDS, [{"open_id": o["open_id"], "raid": o["raid"], "poi": o["poi"],
                                     "container": o["container"], "item": "", "qty": ""} for o in opens])

    try:
        from PIL import Image
    except ImportError:
        Image = None
    zpath = day / "review.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for name in ("log.csv", "opens.csv", "observations.csv"):
            z.write(day / name, name)
        for o in opens:
            for fname in o["files"]:
                src = day / fname
                if not src.exists():
                    continue
                if Image is None:
                    z.write(src, fname)
                    continue
                im = Image.open(src).convert("RGB")
                if im.width > max_width:
                    im = im.resize((max_width, round(im.height * max_width / im.width)))
                tmp = day / ".review.jpg"
                im.save(tmp, quality=82)
                z.write(tmp, Path(fname).with_suffix(".jpg").name)
                tmp.unlink()
    shots = sum(len(o["files"]) for o in opens)
    print(f"{len(opens)} opens, {shots} screenshots.\n  {day/'opens.csv'}\n  {obs}\n  {zpath} "
          f"({zpath.stat().st_size/1e6:.1f} MB)")


# ---- check -----------------------------------------------------------------
def cmd_check(paths):
    cat = load_catalog()
    names = list(cat)
    bad = 0
    for p in paths:
        for i, r in enumerate(read_csv(p), start=2):
            item = (r.get("item") or "").strip()
            if not item or item == EMPTY or item.lower() in cat:
                continue
            bad += 1
            guess = difflib.get_close_matches(item.lower(), names, n=3, cutoff=0.6)
            hint = ", ".join(cat[g]["name"] for g in guess) or "no close match"
            print(f"{p.name}:{i}  '{item}'  -> {hint}")
    print("All item names match the catalog." if not bad else f"{bad} unknown names.")


# ---- rates -----------------------------------------------------------------
def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def collect(paths, cat=None):
    """-> {open_key: {"poi","container","items":{name:qty}}}; only opens that were read."""
    cat = cat or {}
    opens = {}
    for p in paths:
        day = p.parent.name
        for r in read_csv(p):
            item = (r.get("item") or "").strip()
            if not item:
                continue  # not read yet
            key = (day, r["open_id"])
            o = opens.setdefault(key, {"poi": r["poi"] or "Unknown",
                                       "container": r["container"] or "Unknown", "items": {}})
            if item != EMPTY:
                item = cat.get(item.lower(), {}).get("name", item)  # catalog spelling
                qty = int(float(r.get("qty") or 1))
                o["items"][item] = o["items"].get(item, 0) + qty
    return opens


def cmd_rates(paths, out: Path):
    cat = load_catalog()
    opens = collect(paths, cat)
    if not opens:
        print("No filled-in observations yet.")
        return
    out.mkdir(parents=True, exist_ok=True)

    def price(name):
        it = cat.get(name.lower())
        return (it or {}).get("sell_price") or 0

    groupings = {
        "container": lambda o: ("All", o["container"]),
        "poi_container": lambda o: (o["poi"], o["container"]),
        "poi": lambda o: (o["poi"], "All"),
    }
    rate_rows, group_rows = [], []
    for level, keyf in groupings.items():
        groups = defaultdict(list)
        for o in opens.values():
            groups[keyf(o)].append(o)
        for (poi, cont), os_ in sorted(groups.items()):
            n = len(os_)
            hits, qty = defaultdict(int), defaultdict(int)
            for o in os_:
                for name, q in o["items"].items():
                    hits[name] += 1
                    qty[name] += q
            value = sum(qty[nm] * price(nm) for nm in qty)
            group_rows.append({
                "level": level, "poi": poi, "container": cont, "opens": n,
                "empty_share": round(sum(1 for o in os_ if not o["items"]) / n, 3),
                "items_per_open": round(sum(qty.values()) / n, 2),
                "value_per_open": round(value / n),
            })
            for name in sorted(hits, key=lambda x: -hits[x]):
                lo, hi = wilson(hits[name], n)
                it = cat.get(name.lower(), {})
                rate_rows.append({
                    "level": level, "poi": poi, "container": cont, "item": name,
                    "item_id": it.get("id", ""), "rarity": it.get("rarity", ""),
                    "opens": n, "seen_in": hits[name],
                    "rate": round(hits[name] / n, 3), "low": round(lo, 3), "high": round(hi, 3),
                    "avg_qty_when_seen": round(qty[name] / hits[name], 2),
                    "sell_price": price(name),
                    "value_per_open": round(qty[name] * price(name) / n),
                })
    write_csv(out / "drop_rates.csv", list(rate_rows[0]), rate_rows)
    write_csv(out / "containers.csv", list(group_rows[0]), group_rows)
    (out / "drop_rates.json").write_text(json.dumps(
        {"opens_read": len(opens), "groups": group_rows, "rates": rate_rows}, indent=1), encoding="utf-8")

    print(f"{len(opens)} opens read from {len(paths)} session(s). Wrote {out}/\n")
    print(f"{'container':<22}{'opens':>6}{'empty':>7}{'items':>7}{'$/open':>9}")
    for g in group_rows:
        if g["level"] == "container":
            print(f"{g['container']:<22}{g['opens']:>6}{g['empty_share']:>7.0%}"
                  f"{g['items_per_open']:>7}{g['value_per_open']:>9,}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare"); p.add_argument("day", type=Path)
    p.add_argument("--max-width", type=int, default=1600)
    c = sub.add_parser("check"); c.add_argument("days", type=Path, nargs="*")
    r = sub.add_parser("rates"); r.add_argument("days", type=Path, nargs="*")
    r.add_argument("--out", type=Path)
    a = ap.parse_args()

    logs = default_logs_dir()

    def obs_paths(days):
        days = days or sorted(d for d in logs.iterdir() if (d / "observations.csv").exists())
        return [d / "observations.csv" for d in days if (d / "observations.csv").exists()]

    if a.cmd == "prepare":
        cmd_prepare(a.day, a.max_width)
    elif a.cmd == "check":
        cmd_check(obs_paths(a.days))
    else:
        cmd_rates(obs_paths(a.days), a.out or logs / "results")


if __name__ == "__main__":
    main()
