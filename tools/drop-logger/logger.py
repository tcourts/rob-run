"""Rob Run drop logger: press a hotkey, get a tagged, timestamped screenshot.

Anti-cheat safety (Easy Anti-Cheat):
  * This is a separate, ordinary Windows program. It never opens, reads, hooks
    or injects into the game process, and it never sends keys or clicks.
  * Hotkeys use the documented RegisterHotKey API (the same one Discord, OBS
    and Snipping Tool use). There is no keyboard hook.
  * Screenshots copy the visible desktop with GDI BitBlt through the mss
    library, the same way Snipping Tool or Win+PrtScn do.

Run:  python logger.py            (Windows; see README.md)
Test: python logger.py --selftest (any OS; fakes key presses, no real capture)
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOG_FIELDS = ["time", "file", "raid", "open_id", "part", "poi", "container", "event"]


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "x"


def load_config(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["output_dir"] = os.path.expandvars(os.path.expanduser(cfg["output_dir"]))
    return cfg


class Session:
    """Tag state, file naming and the per-day log.csv. No Windows calls here."""

    def __init__(self, cfg: dict, grab, say=lambda text: None, beep=lambda kind: None):
        self.cfg = cfg
        self.grab = grab          # grab(path) saves a screenshot to path
        self.say = say
        self.beep = beep
        self.poi_i = 0
        self.cont_i = 0
        self.lock = threading.Lock()
        self.day = None
        self._open_day()

    # ---- day folder and counters -------------------------------------------
    def _open_day(self):
        today = dt.date.today().isoformat()
        if today == self.day:
            return
        self.day = today
        self.dir = Path(self.cfg["output_dir"]) / today
        self.dir.mkdir(parents=True, exist_ok=True)
        self.log_path = self.dir / "log.csv"
        self.raid, self.open_id, self.part = 1, 0, 0
        self.last_file = None
        if self.log_path.exists():  # resume counters if restarted mid-session
            with open(self.log_path, newline="", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            if rows:
                self.raid = max(int(r["raid"]) for r in rows)
                self.open_id = max(int(r["open_id"]) for r in rows)

    @property
    def poi(self):
        return self.cfg["pois"][self.poi_i]

    @property
    def container(self):
        return self.cfg["containers"][self.cont_i]

    def _log(self, file, event):
        new = not self.log_path.exists()
        with open(self.log_path, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=LOG_FIELDS)
            if new:
                w.writeheader()
            w.writerow({
                "time": dt.datetime.now().isoformat(timespec="seconds"),
                "file": file or "",
                "raid": self.raid,
                "open_id": self.open_id,
                "part": self.part,
                "poi": self.poi,
                "container": self.container,
                "event": event,
            })

    # ---- actions -----------------------------------------------------------
    def capture(self, same_open=False):
        with self.lock:
            self._open_day()
            if same_open and self.open_id > 0:
                self.part += 1
            else:
                self.open_id += 1
                self.part = 1
            stamp = dt.datetime.now().strftime("%H%M%S")
            ext = "jpg" if self.cfg.get("image_format") == "jpg" else "png"
            name = (f"{stamp}_r{self.raid:02d}_o{self.open_id:03d}"
                    f"{'' if self.part == 1 else f'-{self.part}'}"
                    f"_{slug(self.poi)}_{slug(self.container)}.{ext}")
            path = self.dir / name
            try:
                self.grab(path)
            except Exception as e:  # keep running; log the failure
                print(f"  ! capture failed: {e}")
                self.beep("error")
                return None
            self.last_file = name
            self._log(name, "capture" if self.part == 1 else "capture_more")
            self.beep("capture" if self.part == 1 else "more")
            print(f"  [{self.raid:02d}/{self.open_id:03d}.{self.part}] {self.poi} / {self.container} -> {name}")
            return path

    def step_poi(self, d):
        with self.lock:
            self.poi_i = (self.poi_i + d) % len(self.cfg["pois"])
        print(f"  POI: {self.poi}")
        self.say(self.poi)

    def step_container(self, d):
        with self.lock:
            self.cont_i = (self.cont_i + d) % len(self.cfg["containers"])
        print(f"  Container: {self.container}")
        self.say(self.container)

    def new_raid(self):
        with self.lock:
            self._open_day()
            self.raid += 1
            self.poi_i = self.cont_i = 0
            self._log(None, "new_raid")
        print(f"  --- Raid {self.raid} ---  (tags reset to Unknown)")
        self.say(f"Raid {self.raid}")

    def void_last(self):
        with self.lock:
            if not self.last_file:
                return
            self._log(self.last_file, "void")
        print(f"  voided {self.last_file}")
        self.beep("void")
        self.say("Voided")

    def status(self):
        text = f"Raid {self.raid}, {self.poi}, {self.container}, {self.open_id} opens"
        print("  " + text)
        self.say(text)


# ---- Windows plumbing ------------------------------------------------------
VK = {**{f"F{i}": 0x6F + i for i in range(1, 25)},
      **{chr(c): c for c in range(ord("A"), ord("Z") + 1)},
      **{str(d): 0x30 + d for d in range(10)}}
MODS = {"alt": 0x1, "ctrl": 0x2, "shift": 0x4}
MOD_NOREPEAT = 0x4000


def parse_hotkey(spec: str):
    parts = [p.strip() for p in spec.split("+")]
    mods = 0
    for p in parts[:-1]:
        mods |= MODS[p.lower()]
    key = parts[-1].upper()
    if key not in VK:
        raise ValueError(f"Unknown key '{parts[-1]}' in hotkey '{spec}'")
    return mods, VK[key]


def make_grabber(cfg):
    import mss
    import mss.tools
    monitor_index = int(cfg.get("monitor", 1))
    fmt = cfg.get("image_format", "png")
    local = threading.local()

    def grab(path: Path):
        if not hasattr(local, "sct"):
            local.sct = mss.mss()
        mons = local.sct.monitors
        mon = mons[monitor_index] if monitor_index < len(mons) else mons[1]
        shot = local.sct.grab(mon)
        if fmt == "jpg":
            from PIL import Image
            Image.frombytes("RGB", shot.size, shot.rgb).save(path, quality=92)
        else:
            mss.tools.to_png(shot.rgb, shot.size, output=str(path))
    return grab


def make_feedback(cfg):
    speak_on = cfg.get("speak_tags", True)
    beep_on = cfg.get("beep", True)
    tones = {"capture": [(1400, 70)], "more": [(1000, 60)],
             "void": [(500, 120)], "error": [(300, 300)]}

    def beep(kind):
        if not beep_on:
            return
        import winsound

        def run():
            for freq, ms in tones.get(kind, [(800, 80)]):
                winsound.Beep(freq, ms)
        threading.Thread(target=run, daemon=True).start()

    def say(text):
        if not speak_on:
            return
        safe = text.replace("'", "")
        ps = ("Add-Type -AssemblyName System.Speech; "
              "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer; "
              f"$s.Rate=3; $s.Speak('{safe}')")
        subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
                         creationflags=0x08000000)  # CREATE_NO_WINDOW
    return say, beep


def run_windows(cfg):
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    # Make captures full resolution on scaled (125%/150%) displays.
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass

    say, beep = make_feedback(cfg)
    s = Session(cfg, make_grabber(cfg), say, beep)
    actions = {
        "capture_new_open": lambda: s.capture(False),
        "capture_same_open": lambda: s.capture(True),
        "next_poi": lambda: s.step_poi(1),
        "prev_poi": lambda: s.step_poi(-1),
        "next_container": lambda: s.step_container(1),
        "prev_container": lambda: s.step_container(-1),
        "new_raid": s.new_raid,
        "void_last": s.void_last,
        "say_status": s.status,
    }
    ids = {}
    for i, (name, spec) in enumerate(cfg["hotkeys"].items(), start=1):
        if name not in actions or not spec:
            continue
        mods, vk = parse_hotkey(spec)
        if not user32.RegisterHotKey(None, i, mods | MOD_NOREPEAT, vk):
            print(f"  ! Could not register {spec} for {name} (another app is using it).")
            continue
        ids[i] = name
        print(f"  {spec:>12}  {name.replace('_', ' ')}")

    print(f"\nSaving to {s.dir}\nRunning. Close this window or press Ctrl+C to stop.\n")
    msg = wintypes.MSG()
    WM_HOTKEY = 0x0312
    try:
        while True:
            while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                if msg.message == WM_HOTKEY and msg.wParam in ids:
                    # Run off the message thread so a slow save never drops a key.
                    threading.Thread(target=actions[ids[msg.wParam]], daemon=True).start()
            time.sleep(0.01)
    except KeyboardInterrupt:
        pass
    finally:
        for i in ids:
            user32.UnregisterHotKey(None, i)
        print("Stopped.")


def selftest():
    import tempfile
    cfg = load_config(HERE / "config.json")
    tmp = tempfile.mkdtemp()
    cfg["output_dir"] = tmp
    for spec in cfg["hotkeys"].values():
        parse_hotkey(spec)
    s = Session(cfg, grab=lambda p: Path(p).write_bytes(b"fake"))
    s.step_poi(1); s.step_container(1)
    s.capture(); s.capture(same_open=True)
    s.step_container(1); s.capture(); s.void_last()
    s.new_raid(); s.step_poi(2); s.capture()
    s2 = Session(cfg, grab=lambda p: Path(p).write_bytes(b"fake"))  # restart resumes counters
    assert (s2.raid, s2.open_id) == (2, 3), (s2.raid, s2.open_id)
    print(open(s.log_path, encoding="utf-8").read())
    print("selftest OK:", tmp)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(HERE / "config.json"))
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if sys.platform != "win32":
        sys.exit("The logger runs on Windows. Use --selftest to check it elsewhere.")
    print("Rob Run drop logger\n")
    run_windows(load_config(Path(a.config)))


if __name__ == "__main__":
    main()
