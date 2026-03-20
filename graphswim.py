#!/usr/bin/env python3
"""
GraphSwim - Swimming Performance Tracker
Dark-mode interactive app for tracking, visualising, and analysing swim times.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import subprocess
import sys
import json
import csv
import math
import os
from datetime import datetime
from pathlib import Path
from collections import defaultdict

import numpy as np
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
import matplotlib.patches as mpatches

# ─────────────────────────────────────────────────────────────
# COLOURS
# ─────────────────────────────────────────────────────────────
C = {
    "bg":        "#13131f",
    "bg2":       "#1a1a2e",
    "bg3":       "#0f3460",
    "accent":    "#e94560",
    "accent2":   "#533483",
    "text":      "#eaeaea",
    "dim":       "#777799",
    "success":   "#4ecca3",
    "warn":      "#f5a623",
    "border":    "#252540",
    "gbg":       "#0d0d1a",
    "grid":      "#1a1a30",
    "ds1":       "#00d4ff",
    "ds2":       "#ff6b6b",
    "gold":      "#ffd700",
    "silver":    "#c0c0c0",
    "bronze":    "#cd7f32",
}

DS_COLORS = [C["ds1"], C["ds2"]]

# ─────────────────────────────────────────────────────────────
# PATHS
# ─────────────────────────────────────────────────────────────
APP_DIR      = Path.home() / ".graphswim"
DATA_DIR     = APP_DIR / "data"
SETTINGS_FILE = APP_DIR / "settings.json"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# ─────────────────────────────────────────────────────────────
# DEFAULT WORLD RECORDS  (seconds)
# ─────────────────────────────────────────────────────────────
DEFAULT_WR = {
    # ---- Long Course ----
    "50 Free LC (W)":   {"wr": 23.67, "holder": "Sarah Sjostrom",      "date": "2017-07-29"},
    "50 Free LC (M)":   {"wr": 20.88, "holder": "Cameron Mcevoy",         "date": "2009-12-18"},
    "100 Free LC (W)":  {"wr": 51.71, "holder": "Sarah Sjostrom",      "date": "2017-07-23"},
    "100 Free LC (M)":  {"wr": 46.86, "holder": "David Popovici",      "date": "2022-08-13"},
    "200 Free LC (W)":  {"wr": 112.98,"holder": "Federica Pellegrini", "date": "2009-07-26"},
    "200 Free LC (M)":  {"wr": 102.00,"holder": "Paul Biedermann",     "date": "2009-07-28"},
    "400 Free LC (W)":  {"wr": 238.68,"holder": "Katie Ledecky",       "date": "2016-08-07"},
    "400 Free LC (M)":  {"wr": 220.07,"holder": "Paul Biedermann",     "date": "2009-07-26"},
    "800 Free LC (W)":  {"wr": 491.36,"holder": "Katie Ledecky",       "date": "2016-08-12"},
    "800 Free LC (M)":  {"wr": 455.40,"holder": "Zhang Lin",           "date": "2009-07-29"},
    "1500 Free LC (W)": {"wr": 924.69,"holder": "Katie Ledecky",       "date": "2018-07-20"},
    "1500 Free LC (M)": {"wr": 870.73,"holder": "Sun Yang",            "date": "2012-08-04"},
    "50 Back LC (W)":   {"wr": 27.06, "holder": "Liu Xiang",           "date": "2018-10-21"},
    "50 Back LC (M)":   {"wr": 24.00, "holder": "Thomas Ceccon",       "date": "2023-07-28"},
    "100 Back LC (W)":  {"wr": 57.33, "holder": "Regan Smith",         "date": "2019-07-28"},
    "100 Back LC (M)":  {"wr": 51.60, "holder": "Thomas Ceccon",       "date": "2022-06-19"},
    "200 Back LC (W)":  {"wr": 122.20,"holder": "Regan Smith",         "date": "2019-07-26"},
    "200 Back LC (M)":  {"wr": 113.53,"holder": "Aaron Peirsol",       "date": "2009-07-31"},
    "50 Breast LC (W)": {"wr": 29.30, "holder": "Benedetta Pilato",    "date": "2021-05-02"},
    "50 Breast LC (M)": {"wr": 26.67, "holder": "Adam Peaty",          "date": "2017-08-06"},
    "100 Breast LC (W)":{"wr": 64.13, "holder": "Lilly King",          "date": "2017-07-25"},
    "100 Breast LC (M)":{"wr": 57.10, "holder": "Adam Peaty",          "date": "2019-07-28"},
    "200 Breast LC (W)":{"wr": 139.34,"holder": "Alia Atkinson",       "date": "2016-10-07"},
    "200 Breast LC (M)":{"wr": 125.95,"holder": "Zac Stubblety-Cook",  "date": "2021-07-27"},
    "50 Fly LC (W)":    {"wr": 24.43, "holder": "Sarah Sjostrom",      "date": "2014-08-05"},
    "50 Fly LC (M)":    {"wr": 22.27, "holder": "Andriy Govorov",      "date": "2018-06-27"},
    "100 Fly LC (W)":   {"wr": 55.48, "holder": "Sarah Sjostrom",      "date": "2016-07-16"},
    "100 Fly LC (M)":   {"wr": 49.45, "holder": "Caeleb Dressel",      "date": "2019-07-26"},
    "200 Fly LC (W)":   {"wr": 121.81,"holder": "Liu Zige",            "date": "2009-10-21"},
    "200 Fly LC (M)":   {"wr": 111.51,"holder": "Kristof Milak",       "date": "2022-06-23"},
    "200 IM LC (W)":    {"wr": 125.99,"holder": "Katinka Hosszu",      "date": "2015-08-03"},
    "200 IM LC (M)":    {"wr": 113.68,"holder": "Ryan Lochte",         "date": "2011-07-28"},
    "400 IM LC (W)":    {"wr": 266.36,"holder": "Katinka Hosszu",      "date": "2016-08-06"},
    "400 IM LC (M)":    {"wr": 242.50,"holder": "Michael Phelps",      "date": "2008-08-10"},
    # ---- Short Course ----
    "50 Free SC (W)":   {"wr": 22.93, "holder": "Ranomi Kromowidjojo", "date": "2013-10-05"},
    "50 Free SC (M)":   {"wr": 19.90, "holder": "Jordan Crooks",       "date": "2024-11-08"},
    "100 Free SC (W)":  {"wr": 50.25, "holder": "Cate Campbell",       "date": "2017-10-26"},
    "100 Free SC (M)":  {"wr": 44.84, "holder": "Kyle Chalmers",       "date": "2024-11-08"},
}

# ─────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────

def time_to_sec(s):
    s = str(s).strip()
    try:
        if ":" in s:
            m, sec = s.split(":", 1)
            return float(m) * 60 + float(sec)
        return float(s)
    except Exception:
        return None


def sec_to_time(sec):
    try:
        sec = float(sec)
        if sec >= 60:
            m = int(sec // 60)
            return f"{m}:{sec - m*60:05.2f}"
        return f"{sec:.2f}"
    except Exception:
        return str(sec)


def parse_date(s):
    s = str(s).strip()
    for fmt in ["%d/%m/%y", "%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"]:
        try:
            return datetime.strptime(s, fmt)
        except Exception:
            pass
    return None


def wa_points(t_sec, wr_sec):
    """WA Points = 1000 × (WR / T)³"""
    try:
        if t_sec > 0 and wr_sec > 0:
            return round(1000 * (wr_sec / t_sec) ** 3)
    except Exception:
        pass
    return 0


def time_from_points(pts, wr_sec):
    """Reverse: T = WR × (1000 / pts)^(1/3)"""
    try:
        return wr_sec * (1000 / pts) ** (1 / 3)
    except Exception:
        return None


def points_level(pts):
    if pts >= 1000: return "World Record", C["gold"]
    if pts >= 900:  return "World Class",  C["success"]
    if pts >= 800:  return "International",C["success"]
    if pts >= 700:  return "National",     "#7ec8e3"
    if pts >= 600:  return "Regional",     C["text"]
    if pts >= 500:  return "County",       C["dim"]
    return "Club", C["dim"]


# ─────────────────────────────────────────────────────────────
# DATA MANAGER
# ─────────────────────────────────────────────────────────────

class DataManager:
    def __init__(self):
        self.datasets: dict[str, list[dict]] = {}
        self._load_settings()

    # ── settings ──────────────────────────────────────────────
    def _load_settings(self):
        try:
            if SETTINGS_FILE.exists():
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    self.settings = json.load(f)
                # fill missing keys
                if "world_records" not in self.settings:
                    self.settings["world_records"] = DEFAULT_WR
            else:
                self.settings = {"world_records": dict(DEFAULT_WR)}
                self._save_settings()
        except Exception:
            self.settings = {"world_records": dict(DEFAULT_WR)}

    def _save_settings(self):
        SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(self.settings, f, indent=2)

    def get_wr(self):
        return self.settings.get("world_records", DEFAULT_WR)

    def set_wr(self, event, wr_time_str, holder="", date_str=""):
        sec = time_to_sec(wr_time_str)
        if not sec:
            return False
        self.settings.setdefault("world_records", {})[event] = {
            "wr": sec, "holder": holder, "date": date_str
        }
        self._save_settings()
        return True

    def add_wr_event(self, event, wr_time_str, holder="", date_str=""):
        return self.set_wr(event, wr_time_str, holder, date_str)

    # ── parsing ───────────────────────────────────────────────
    def _parse_row(self, row: dict):
        t = time_to_sec(row.get("Time", ""))
        d = parse_date(row.get("Date", ""))
        if not t or not d:
            return None
        pts_raw = row.get("WA Pts", "")
        try:
            pts = int(float(pts_raw)) if str(pts_raw).strip() else None
        except Exception:
            pts = None
        return {
            "time":     t,
            "time_str": sec_to_time(t),
            "date":     d,
            "date_str": d.strftime("%d/%m/%Y"),
            "round":    row.get("Round", "").strip(),
            "meet":     row.get("Meet", "").strip(),
            "venue":    row.get("Venue", "").strip(),
            "club":     row.get("Club Swam Under", "").strip(),
            "level":    row.get("Level", "").strip(),
            "wa_pts":   pts,
        }

    # ── import ────────────────────────────────────────────────
    def import_text(self, text: str, name: str = "Imported"):
        lines = [l for l in text.strip().split("\n") if l.strip()]
        if not lines:
            raise ValueError("No data found")

        # detect header
        first = lines[0].split("\t")
        try:
            float(first[0])
            header = ["Time","WA Pts","Round","Date","Meet","Venue","Club Swam Under","Level"]
            data_lines = lines
        except Exception:
            header = [h.strip() for h in first]
            data_lines = lines[1:]

        entries = []
        for line in data_lines:
            parts = line.split("\t")
            row = {header[i]: (parts[i].strip() if i < len(parts) else "") for i in range(len(header))}
            e = self._parse_row(row)
            if e:
                entries.append(e)

        if not entries:
            raise ValueError("No valid rows parsed (check date/time format)")

        entries.sort(key=lambda x: x["date"])
        self.datasets[name] = entries
        return name, entries

    def load_csv(self, filepath: str, name: str = None):
        entries = []
        with open(filepath, "r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                e = self._parse_row(row)
                if e:
                    entries.append(e)
        if not entries:
            raise ValueError("No valid entries in CSV")
        if name is None:
            name = Path(filepath).stem
        entries.sort(key=lambda x: x["date"])
        self.datasets[name] = entries
        return name, entries

    def save_csv(self, name: str, filepath=None):
        entries = self.datasets.get(name, [])
        if not entries:
            return None
        if filepath is None:
            filepath = DATA_DIR / f"{name}.csv"
        fields = ["Time","WA Pts","Round","Date","Meet","Venue","Club Swam Under","Level"]
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for e in entries:
                w.writerow({
                    "Time": e["time_str"], "WA Pts": e.get("wa_pts",""),
                    "Round": e["round"],   "Date":    e["date_str"],
                    "Meet":  e["meet"],    "Venue":   e["venue"],
                    "Club Swam Under": e["club"], "Level": e["level"],
                })
        return str(filepath)

    def add_entry(self, name: str, row: dict):
        e = self._parse_row(row)
        if not e:
            return False
        self.datasets.setdefault(name, []).append(e)
        self.datasets[name].sort(key=lambda x: x["date"])
        return True

    def sorted_entries(self, name: str):
        return sorted(self.datasets.get(name, []), key=lambda x: x["date"])

    def stats(self, name: str, wr_sec=None):
        entries = self.datasets.get(name, [])
        if not entries:
            return {}
        times = [e["time"] for e in entries]
        pb    = min(times)
        finals = [e for e in entries if e["round"] == "F"]
        heats  = [e for e in entries if e["round"] == "H"]
        first  = min(entries, key=lambda x: x["date"])
        latest = max(entries, key=lambda x: x["date"])
        impr   = (first["time"] - pb) / first["time"] * 100
        pb_pts = wa_points(pb, wr_sec) if wr_sec else None
        return {
            "count":      len(entries),
            "pb":         pb,
            "pb_str":     sec_to_time(pb),
            "pb_pts":     pb_pts,
            "worst":      max(times),
            "average":    sum(times)/len(times),
            "pb_final":   min((e["time"] for e in finals), default=None),
            "pb_heat":    min((e["time"] for e in heats),  default=None),
            "first":      first,
            "latest":     latest,
            "improvement":impr,
            "years":      (latest["date"] - first["date"]).days / 365.25,
        }


# ─────────────────────────────────────────────────────────────
# STYLE HELPERS
# ─────────────────────────────────────────────────────────────

def dark_btn(parent, text, cmd, color=None, **kw):
    bg = color or C["bg3"]
    b = tk.Button(parent, text=text, command=cmd,
                  bg=bg, fg=C["text"], activebackground=C["accent2"],
                  activeforeground=C["text"], font=("Segoe UI", 9),
                  relief="flat", borderwidth=0, cursor="hand2",
                  padx=10, pady=4, **kw)
    return b


def dark_label(parent, text, size=9, fg=None, bold=False, **kw):
    font = ("Segoe UI", size, "bold") if bold else ("Segoe UI", size)
    return tk.Label(parent, text=text, bg=C["bg"], fg=fg or C["text"],
                    font=font, **kw)


def dark_entry(parent, var, width=18):
    return tk.Entry(parent, textvariable=var,
                    bg=C["bg2"], fg=C["text"], insertbackground=C["text"],
                    relief="flat", font=("Segoe UI", 9), width=width,
                    highlightbackground=C["border"], highlightcolor=C["accent"],
                    highlightthickness=1)


def setup_styles():
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("TNotebook",          background=C["bg"],  bordercolor=C["border"])
    style.configure("TNotebook.Tab",      background=C["bg2"], foreground=C["dim"],   padding=(10,4))
    style.map("TNotebook.Tab",            background=[("selected", C["bg3"])],
              foreground=[("selected", C["text"])])
    style.configure("TCombobox",          background=C["bg2"], foreground=C["text"],
                    fieldbackground=C["bg2"], selectbackground=C["accent"],
                    arrowcolor=C["dim"])
    style.configure("Vertical.TScrollbar", background=C["bg2"], troughcolor=C["bg"],
                    arrowcolor=C["dim"])


# ─────────────────────────────────────────────────────────────
# BASE DIALOG
# ─────────────────────────────────────────────────────────────

class BaseDialog(tk.Toplevel):
    def __init__(self, parent, title, w=640, h=520):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=C["bg"])
        self.geometry(f"{w}x{h}")
        self.resizable(True, True)
        self.transient(parent)
        self.grab_set()
        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width()  - w) // 2
        y = parent.winfo_y() + (parent.winfo_height() - h) // 2
        self.geometry(f"+{x}+{y}")

    def _sep(self, parent=None):
        f = tk.Frame(parent or self, bg=C["border"], height=1)
        f.pack(fill="x", padx=12, pady=4)


# ─────────────────────────────────────────────────────────────
# IMPORT DIALOG
# ─────────────────────────────────────────────────────────────

class ImportDialog(BaseDialog):
    def __init__(self, parent, dm: DataManager, ds_idx: int, callback):
        super().__init__(parent, f"Import Data → Dataset {ds_idx+1}", 720, 560)
        self.dm = dm
        self.ds_idx = ds_idx
        self.callback = callback
        self._build()

    def _build(self):
        top = tk.Frame(self, bg=C["bg"])
        top.pack(fill="x", padx=14, pady=(12,4))
        tk.Label(top, text="Paste tab-separated data:", bg=C["bg"], fg=C["dim"],
                 font=("Segoe UI",9)).pack(side="left")
        tk.Label(top, text="Format: Time  WA Pts  Round  Date  Meet  Venue  Club  Level",
                 bg=C["bg"], fg=C["dim"], font=("Courier New",8)).pack(side="left", padx=12)

        nf = tk.Frame(self, bg=C["bg"])
        nf.pack(fill="x", padx=14, pady=4)
        tk.Label(nf, text="Name:", bg=C["bg"], fg=C["text"],
                 font=("Segoe UI",9)).pack(side="left")
        self.name_var = tk.StringVar(value=f"Swimmer {self.ds_idx+1}")
        dark_entry(nf, self.name_var, 28).pack(side="left", padx=8)

        wrap = tk.Frame(self, bg=C["border"], padx=1, pady=1)
        wrap.pack(fill="both", expand=True, padx=14, pady=4)
        inner = tk.Frame(wrap, bg=C["bg2"])
        inner.pack(fill="both", expand=True)
        self.txt = tk.Text(inner, bg=C["bg2"], fg=C["text"], insertbackground=C["text"],
                           font=("Courier New",9), relief="flat", wrap="none", undo=True)
        sy = tk.Scrollbar(inner, command=self.txt.yview, bg=C["bg2"])
        sx = tk.Scrollbar(inner, orient="horizontal", command=self.txt.xview, bg=C["bg2"])
        self.txt.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        sy.pack(side="right", fill="y")
        sx.pack(side="bottom", fill="x")
        self.txt.pack(fill="both", expand=True)

        bf = tk.Frame(self, bg=C["bg"])
        bf.pack(fill="x", padx=14, pady=8)
        self.status = tk.Label(bf, text="", bg=C["bg"], fg=C["success"], font=("Segoe UI",8))
        self.status.pack(side="left")
        dark_btn(bf, "Cancel", self.destroy).pack(side="right", padx=4)
        dark_btn(bf, "Import", self._do_import, color=C["accent"]).pack(side="right", padx=4)

    def _do_import(self):
        text = self.txt.get("1.0", "end").strip()
        if not text:
            self.status.config(text="Nothing to import", fg=C["accent"])
            return
        name = self.name_var.get().strip() or "Dataset"
        try:
            name, entries = self.dm.import_text(text, name)
            self.status.config(text=f"Imported {len(entries)} entries!", fg=C["success"])
            self.callback(name, entries, self.ds_idx)
            self.after(900, self.destroy)
        except Exception as ex:
            self.status.config(text=f"Error: {ex}", fg=C["accent"])


# ─────────────────────────────────────────────────────────────
# ADD ENTRY DIALOG
# ─────────────────────────────────────────────────────────────

class AddEntryDialog(BaseDialog):
    def __init__(self, parent, dm: DataManager, active_datasets: list, callback):
        super().__init__(parent, "Add New Entry", 420, 430)
        self.dm = dm
        self.active = active_datasets
        self.callback = callback
        self._build()

    def _build(self):
        tk.Label(self, text="Add New Swim Entry", bg=C["bg"], fg=C["text"],
                 font=("Segoe UI",12,"bold")).pack(pady=(14,8))
        form = tk.Frame(self, bg=C["bg"])
        form.pack(padx=24)

        names = [n for n in self.active if n]
        if not names:
            names = ["My Swims"]

        fields = [
            ("Dataset",        "dataset",  "combo",  names),
            ("Time",           "time",     "entry",  "23.58"),
            ("Date (DD/MM/YY)","date",     "entry",  datetime.now().strftime("%d/%m/%y")),
            ("Round",          "round",    "combo",  ["F","H","T","B","S"]),
            ("Meet",           "meet",     "entry",  ""),
            ("Venue",          "venue",    "entry",  ""),
            ("Club",           "club",     "entry",  ""),
            ("Level",          "level",    "entry",  "1"),
        ]
        self.vars = {}
        for i, (label, key, wtype, default) in enumerate(fields):
            tk.Label(form, text=label+":", bg=C["bg"], fg=C["dim"],
                     font=("Segoe UI",9), width=18, anchor="e").grid(
                         row=i, column=0, padx=(0,10), pady=5, sticky="e")
            var = tk.StringVar(value=default if isinstance(default, str) else default[0])
            self.vars[key] = var
            if wtype == "combo":
                w = ttk.Combobox(form, textvariable=var, values=default, width=24, state="normal")
            else:
                w = dark_entry(form, var, 26)
            w.grid(row=i, column=1, pady=5, sticky="w")

        bf = tk.Frame(self, bg=C["bg"])
        bf.pack(fill="x", padx=20, pady=12)
        self.status = tk.Label(bf, text="", bg=C["bg"], fg=C["success"], font=("Segoe UI",8))
        self.status.pack(side="left")
        dark_btn(bf, "Cancel", self.destroy).pack(side="right", padx=4)
        dark_btn(bf, "Add Entry", self._add, color=C["accent"]).pack(side="right", padx=4)

    def _add(self):
        row = {
            "Time": self.vars["time"].get(),
            "Date": self.vars["date"].get(),
            "Round": self.vars["round"].get(),
            "Meet":  self.vars["meet"].get(),
            "Venue": self.vars["venue"].get(),
            "Club Swam Under": self.vars["club"].get(),
            "Level": self.vars["level"].get(),
            "WA Pts": "",
        }
        name = self.vars["dataset"].get().strip() or "My Swims"
        if not row["Time"] or not row["Date"]:
            self.status.config(text="Time and Date required", fg=C["accent"])
            return
        if self.dm.add_entry(name, row):
            self.status.config(text="Added!", fg=C["success"])
            self.callback(name)
            self.after(800, self.destroy)
        else:
            self.status.config(text="Invalid time or date", fg=C["accent"])


# ─────────────────────────────────────────────────────────────
# WA POINTS CALCULATOR DIALOG
# ─────────────────────────────────────────────────────────────

class WACalcDialog(BaseDialog):
    def __init__(self, parent, dm: DataManager):
        super().__init__(parent, "WA Points Calculator", 520, 440)
        self.dm = dm
        self.wr_sec = None
        self._build()

    def _build(self):
        tk.Label(self, text="World Aquatics Points Calculator", bg=C["bg"], fg=C["text"],
                 font=("Segoe UI",12,"bold")).pack(pady=(14,2))
        tk.Label(self, text="Formula:  Points = 1000 × (WR / Time)³", bg=C["bg"], fg=C["dim"],
                 font=("Segoe UI",9)).pack()
        self._sep()

        form = tk.Frame(self, bg=C["bg"])
        form.pack(padx=24, pady=6)

        def row(r, label, widget_fn):
            tk.Label(form, text=label+":", bg=C["bg"], fg=C["dim"],
                     font=("Segoe UI",9), width=16, anchor="e").grid(
                         row=r, column=0, padx=(0,10), pady=6, sticky="e")
            w = widget_fn()
            w.grid(row=r, column=1, pady=6, sticky="w")
            return w

        events = list(self.dm.get_wr().keys())
        self.ev_var = tk.StringVar(value=events[0] if events else "")
        ev_cb = row(0, "Event", lambda: ttk.Combobox(form, textvariable=self.ev_var,
                    values=events, width=28, state="readonly"))
        ev_cb.bind("<<ComboboxSelected>>", self._ev_changed)

        self.wr_lbl = tk.Label(form, text="", bg=C["bg"], fg=C["gold"],
                               font=("Segoe UI",9,"bold"))
        self.wr_lbl.grid(row=1, column=1, sticky="w", pady=6)
        tk.Label(form, text="World Record:", bg=C["bg"], fg=C["dim"],
                 font=("Segoe UI",9), width=16, anchor="e").grid(row=1, column=0, sticky="e", padx=(0,10))

        self.t_var = tk.StringVar()
        te = row(2, "Your Time", lambda: dark_entry(form, self.t_var, 16))
        te.bind("<KeyRelease>", self._calc)

        # result box
        rbox = tk.Frame(self, bg=C["bg3"], padx=2, pady=2)
        rbox.pack(fill="x", padx=24, pady=8)
        inner = tk.Frame(rbox, bg=C["bg2"])
        inner.pack(fill="x", padx=1, pady=1)
        self.pts_lbl  = tk.Label(inner, text="—", bg=C["bg2"], fg=C["success"],
                                 font=("Segoe UI",28,"bold"))
        self.pts_lbl.pack(pady=(10,2))
        self.lvl_lbl  = tk.Label(inner, text="", bg=C["bg2"], fg=C["dim"],
                                 font=("Segoe UI",10))
        self.lvl_lbl.pack(pady=(0,10))

        # progress bar (visual)
        self.pb_canvas = tk.Canvas(inner, bg=C["bg2"], height=12,
                                   highlightthickness=0)
        self.pb_canvas.pack(fill="x", padx=16, pady=(0,12))

        # reverse
        self._sep()
        rf = tk.Frame(self, bg=C["bg"])
        rf.pack(fill="x", padx=24, pady=4)
        tk.Label(rf, text="Target pts → time:", bg=C["bg"], fg=C["dim"],
                 font=("Segoe UI",9)).pack(side="left", padx=(0,8))
        self.rpts_var = tk.StringVar()
        re = dark_entry(rf, self.rpts_var, 8)
        re.pack(side="left")
        re.bind("<KeyRelease>", self._rev_calc)
        self.rev_lbl = tk.Label(rf, text="", bg=C["bg"], fg=C["accent2"],
                                font=("Segoe UI",10,"bold"))
        self.rev_lbl.pack(side="left", padx=10)

        # update wr label
        self._ev_changed()

    def _ev_changed(self, _=None):
        ev = self.ev_var.get()
        info = self.dm.get_wr().get(ev, {})
        self.wr_sec = info.get("wr")
        if self.wr_sec:
            self.wr_lbl.config(
                text=f"{sec_to_time(self.wr_sec)}  ({info.get('holder','?')}  {info.get('date','')})")
        else:
            self.wr_lbl.config(text="No WR data")
        self._calc()

    def _calc(self, _=None):
        t = time_to_sec(self.t_var.get())
        if not t or not self.wr_sec:
            self.pts_lbl.config(text="—")
            self.lvl_lbl.config(text="")
            self._draw_bar(0)
            return
        pts = wa_points(t, self.wr_sec)
        lvl, col = points_level(pts)
        self.pts_lbl.config(text=str(pts), fg=col)
        self.lvl_lbl.config(text=lvl, fg=col)
        self._draw_bar(min(pts, 1000))

    def _draw_bar(self, pts):
        self.pb_canvas.update_idletasks()
        w = self.pb_canvas.winfo_width() or 400
        h = 12
        self.pb_canvas.delete("all")
        self.pb_canvas.create_rectangle(0, 0, w, h, fill=C["bg3"], outline="")
        fill_w = int(w * pts / 1000)
        _, col = points_level(pts)
        if fill_w > 0:
            self.pb_canvas.create_rectangle(0, 0, fill_w, h, fill=col, outline="")
        # tick marks
        for t in [500, 600, 700, 800, 900, 1000]:
            x = int(w * t / 1000)
            self.pb_canvas.create_line(x, 0, x, h, fill=C["bg"], width=2)

    def _rev_calc(self, _=None):
        try:
            pts = int(self.rpts_var.get())
            t = time_from_points(pts, self.wr_sec)
            self.rev_lbl.config(text=f"→  {sec_to_time(t)}" if t else "")
        except Exception:
            self.rev_lbl.config(text="")


# ─────────────────────────────────────────────────────────────
# WORLD RECORDS MANAGER
# ─────────────────────────────────────────────────────────────

class WRManagerDialog(BaseDialog):
    def __init__(self, parent, dm: DataManager, callback):
        super().__init__(parent, "World Records Manager", 700, 580)
        self.dm = dm
        self.callback = callback
        self._build()

    def _build(self):
        tk.Label(self, text="World Records Manager", bg=C["bg"], fg=C["text"],
                 font=("Segoe UI",12,"bold")).pack(pady=(12,2))
        tk.Label(self, text="Edit world records used for WA Points calculations",
                 bg=C["bg"], fg=C["dim"], font=("Segoe UI",9)).pack()
        self._sep()

        # scrollable table
        wrap = tk.Frame(self, bg=C["border"], padx=1, pady=1)
        wrap.pack(fill="both", expand=True, padx=12, pady=4)
        inner = tk.Frame(wrap, bg=C["bg2"])
        inner.pack(fill="both", expand=True)

        hdrs = ["Event","World Record","Holder","Date Set"]
        wids = [22, 12, 22, 12]
        for j,(h,w) in enumerate(zip(hdrs,wids)):
            tk.Label(inner, text=h, bg=C["bg3"], fg=C["accent"],
                     font=("Segoe UI",8,"bold"), width=w, anchor="w",
                     padx=4, pady=4).grid(row=0, column=j, sticky="ew", padx=1, pady=1)

        cvs = tk.Canvas(inner, bg=C["bg2"], highlightthickness=0)
        vsb = ttk.Scrollbar(inner, orient="vertical", command=cvs.yview)
        sf  = tk.Frame(cvs, bg=C["bg2"])
        sf.bind("<Configure>", lambda e: cvs.configure(scrollregion=cvs.bbox("all")))
        cvs.create_window((0,0), window=sf, anchor="nw")
        cvs.configure(yscrollcommand=vsb.set)
        cvs.grid(row=1, column=0, columnspan=4, sticky="nsew")
        vsb.grid(row=1, column=4, sticky="ns")
        inner.grid_rowconfigure(1, weight=1)
        for j in range(4): inner.grid_columnconfigure(j, weight=1)

        self.wr_vars = {}
        for i, (event, info) in enumerate(self.dm.get_wr().items()):
            bg = C["bg2"] if i%2==0 else C["bg"]
            tk.Label(sf, text=event, bg=bg, fg=C["text"],
                     font=("Segoe UI",8), width=22, anchor="w", padx=4
                     ).grid(row=i, column=0, sticky="ew", pady=1)
            wr_v  = tk.StringVar(value=sec_to_time(info["wr"]))
            hld_v = tk.StringVar(value=info.get("holder",""))
            dt_v  = tk.StringVar(value=info.get("date",""))
            self.wr_vars[event] = (wr_v, hld_v, dt_v)
            for j,(v,w) in enumerate([(wr_v,12),(hld_v,22),(dt_v,12)]):
                tk.Entry(sf, textvariable=v, bg=bg, fg=C["text"],
                         insertbackground=C["text"], relief="flat",
                         font=("Segoe UI",8), width=w
                         ).grid(row=i, column=j+1, sticky="ew", padx=2, pady=1)

        # add new
        self._sep()
        af = tk.Frame(self, bg=C["bg"])
        af.pack(fill="x", padx=12, pady=4)
        tk.Label(af, text="Add event:", bg=C["bg"], fg=C["dim"],
                 font=("Segoe UI",9)).pack(side="left")
        self.nev  = tk.StringVar(); self.nwr = tk.StringVar(); self.nhld = tk.StringVar()
        for v,ph,w in [(self.nev,"Event name",20),(self.nwr,"WR time",10),(self.nhld,"Holder",20)]:
            dark_entry(af, v, w).pack(side="left", padx=4)
        dark_btn(af, "Add", self._add_new, color=C["success"]).pack(side="left", padx=4)

        # save/cancel
        bf = tk.Frame(self, bg=C["bg"])
        bf.pack(fill="x", padx=12, pady=8)
        self.status = tk.Label(bf, text="", bg=C["bg"], fg=C["success"], font=("Segoe UI",8))
        self.status.pack(side="left")
        dark_btn(bf, "Cancel", self.destroy).pack(side="right", padx=4)
        dark_btn(bf, "Save All", self._save_all, color=C["accent"]).pack(side="right", padx=4)

    def _add_new(self):
        ev, wr, hld = self.nev.get().strip(), self.nwr.get().strip(), self.nhld.get().strip()
        if ev and wr and self.dm.add_wr_event(ev, wr, hld):
            self.status.config(text=f"Added: {ev}")
            self.nev.set(""); self.nwr.set(""); self.nhld.set("")

    def _save_all(self):
        n = 0
        for ev,(wr_v,hld_v,dt_v) in self.wr_vars.items():
            if self.dm.set_wr(ev, wr_v.get(), hld_v.get(), dt_v.get()):
                n += 1
        self.status.config(text=f"Saved {n} records")
        self.callback()
        self.after(900, self.destroy)


# ─────────────────────────────────────────────────────────────
# PROGRESSION DIALOG
# ─────────────────────────────────────────────────────────────

class ProgressionDialog(BaseDialog):
    def __init__(self, parent, dm: DataManager, name: str, event: str):
        super().__init__(parent, "Progression Analyzer", 760, 560)
        self.dm = dm
        self.name = name
        self.event = event
        self._build()

    def _build(self):
        tk.Label(self, text=f"Progression Analyzer — {self.name}", bg=C["bg"], fg=C["text"],
                 font=("Segoe UI",12,"bold")).pack(pady=(12,4))

        entries = self.dm.sorted_entries(self.name)
        wr_info = self.dm.get_wr().get(self.event, {})
        wr_sec  = wr_info.get("wr")

        # custom range
        rf = tk.Frame(self, bg=C["bg"])
        rf.pack(fill="x", padx=12, pady=4)
        tk.Label(rf, text="Range progression:", bg=C["bg"], fg=C["dim"],
                 font=("Segoe UI",9)).pack(side="left")
        self.idx1 = tk.StringVar(value="1")
        self.idx2 = tk.StringVar(value=str(len(entries)))
        for v in [self.idx1, self.idx2]:
            dark_entry(rf, v, 5).pack(side="left", padx=4)
            v.trace_add("write", self._update_range)
        self.range_lbl = tk.Label(rf, text="", bg=C["bg"], fg=C["success"],
                                  font=("Segoe UI",9,"bold"))
        self.range_lbl.pack(side="left", padx=12)

        # scrollable table
        wrap = tk.Frame(self, bg=C["border"], padx=1, pady=1)
        wrap.pack(fill="both", expand=True, padx=12, pady=4)
        inner = tk.Frame(wrap, bg=C["bg2"])
        inner.pack(fill="both", expand=True)
        cvs = tk.Canvas(inner, bg=C["bg2"], highlightthickness=0)
        vsb = ttk.Scrollbar(inner, orient="vertical", command=cvs.yview)
        sf  = tk.Frame(cvs, bg=C["bg2"])
        sf.bind("<Configure>", lambda e: cvs.configure(scrollregion=cvs.bbox("all")))
        cvs.create_window((0,0), window=sf, anchor="nw")
        cvs.configure(yscrollcommand=vsb.set)
        cvs.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        hdrs  = ["#","Date","Time","Rnd","WA Pts","Δ Time","Δ %","Meet"]
        widths= [4,   10,    9,     4,    7,        8,       8,    28]
        for j,(h,w) in enumerate(zip(hdrs,widths)):
            tk.Label(sf, text=h, bg=C["bg3"], fg=C["accent"],
                     font=("Segoe UI",8,"bold"), width=w, anchor="w",
                     padx=3, pady=3).grid(row=0, column=j, sticky="ew", padx=1, pady=1)

        prev = None
        self.row_refs = []
        for i, e in enumerate(entries):
            bg = C["bg2"] if i%2==0 else C["bg"]
            pts = e.get("wa_pts") or (wa_points(e["time"], wr_sec) if wr_sec else "—")
            if prev is not None:
                dt   = e["time"] - prev
                dpct = dt / prev * 100
                dt_s = f"{dt:+.2f}s"
                dp_s = f"{dpct:+.2f}%"
                dc   = C["success"] if dt < 0 else C["accent"]
            else:
                dt_s = dp_s = "—"; dc = C["dim"]
            vals = [
                (str(i+1),   C["dim"]),
                (e["date_str"], C["text"]),
                (e["time_str"], C["success"] if (prev and e["time"]<prev) else C["text"]),
                (e["round"],    C["dim"]),
                (str(pts),      C["text"]),
                (dt_s,          dc),
                (dp_s,          dc),
                (e["meet"][:28] if e["meet"] else "—", C["dim"]),
            ]
            row_lbls = []
            for j,((v,fg),w) in enumerate(zip(vals,widths)):
                lbl = tk.Label(sf, text=v, bg=bg, fg=fg, font=("Segoe UI",8),
                               width=w, anchor="w", padx=3, pady=2)
                lbl.grid(row=i+1, column=j, sticky="ew", padx=1)
                row_lbls.append(lbl)
            self.row_refs.append((i+1, e, row_lbls, bg))
            prev = e["time"]

        self.entries = entries

        # summary strip
        stats = self.dm.stats(self.name, wr_sec)
        sf2 = tk.Frame(self, bg=C["bg3"])
        sf2.pack(fill="x", padx=12, pady=4)
        cols = [
            ("Swims",       str(stats.get("count",""))),
            ("PB",          stats.get("pb_str","")),
            ("Total Impr.", f"{stats.get('improvement',0):.2f}%"),
            ("Yrs Active",  f"{stats.get('years',0):.1f}"),
        ]
        for lbl,val in cols:
            f = tk.Frame(sf2, bg=C["bg3"])
            f.pack(side="left", expand=True, padx=12, pady=8)
            tk.Label(f, text=lbl, bg=C["bg3"], fg=C["dim"],  font=("Segoe UI",7)).pack()
            tk.Label(f, text=val, bg=C["bg3"], fg=C["success"],font=("Segoe UI",11,"bold")).pack()

        self._update_range()

    def _update_range(self, *_):
        try:
            i1 = int(self.idx1.get()) - 1
            i2 = int(self.idx2.get()) - 1
            e1 = self.entries[i1]
            e2 = self.entries[i2]
            dt   = e2["time"] - e1["time"]
            dpct = dt / e1["time"] * 100
            direction = "IMPROVEMENT" if dt < 0 else "SLOWER"
            col = C["success"] if dt < 0 else C["accent"]
            self.range_lbl.config(
                text=f"#{i1+1}→#{i2+1}  {e1['time_str']} → {e2['time_str']}  "
                     f"({dt:+.2f}s / {dpct:+.2f}%)  {direction}",
                fg=col)
        except Exception:
            self.range_lbl.config(text="", fg=C["dim"])


# ─────────────────────────────────────────────────────────────
# BEST TIMES DIALOG
# ─────────────────────────────────────────────────────────────

class BestTimesDialog(BaseDialog):
    def __init__(self, parent, dm: DataManager, name: str, event: str):
        super().__init__(parent, "Best Times", 560, 480)
        self.dm = dm
        self.name = name
        self.event = event
        self._build()

    def _build(self):
        tk.Label(self, text=f"Best Times — {self.name}", bg=C["bg"], fg=C["text"],
                 font=("Segoe UI",12,"bold")).pack(pady=(12,8))
        entries = self.dm.sorted_entries(self.name)
        wr_info = self.dm.get_wr().get(self.event, {})
        wr_sec  = wr_info.get("wr")

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=12, pady=4)

        sets = [
            ("All",    sorted(entries, key=lambda x: x["time"])),
            ("Finals", sorted([e for e in entries if e["round"]=="F"], key=lambda x: x["time"])),
            ("Heats",  sorted([e for e in entries if e["round"]=="H"], key=lambda x: x["time"])),
        ]
        hdrs  = ["#","Time","WA Pts","Date","Round","Meet"]
        widths= [3,   9,     7,       10,    5,       32]
        medal = [C["gold"], C["silver"], C["bronze"]]

        for tab_name, data in sets:
            tab = tk.Frame(nb, bg=C["bg2"])
            nb.add(tab, text=tab_name)
            for j,(h,w) in enumerate(zip(hdrs,widths)):
                tk.Label(tab, text=h, bg=C["bg3"], fg=C["accent"],
                         font=("Segoe UI",8,"bold"), width=w, anchor="w",
                         padx=3, pady=3).grid(row=0, column=j, sticky="ew", padx=1, pady=1)
            for i,e in enumerate(data[:25]):
                bg  = C["bg2"] if i%2==0 else C["bg"]
                col = medal[i] if i < 3 else C["text"]
                pts = e.get("wa_pts") or (wa_points(e["time"], wr_sec) if wr_sec else "—")
                vals = [str(i+1), e["time_str"], str(pts), e["date_str"],
                        e["round"], e["meet"][:32] if e["meet"] else "—"]
                for j,(v,w) in enumerate(zip(vals,widths)):
                    fg = col if j < 2 else C["dim"]
                    tk.Label(tab, text=v, bg=bg, fg=fg, font=("Segoe UI",8),
                             width=w, anchor="w", padx=3, pady=3
                             ).grid(row=i+1, column=j, sticky="ew", padx=1)


# ─────────────────────────────────────────────────────────────
# MEET HISTORY DIALOG
# ─────────────────────────────────────────────────────────────

class MeetHistoryDialog(BaseDialog):
    def __init__(self, parent, dm: DataManager, name: str):
        super().__init__(parent, "Meet History", 660, 540)
        self.dm = dm
        self.name = name
        self._build()

    def _build(self):
        tk.Label(self, text=f"Meet History — {self.name}", bg=C["bg"], fg=C["text"],
                 font=("Segoe UI",12,"bold")).pack(pady=(12,8))
        entries = sorted(self.dm.sorted_entries(self.name), key=lambda x: x["date"], reverse=True)

        cvs = tk.Canvas(self, bg=C["bg"], highlightthickness=0)
        vsb = ttk.Scrollbar(self, orient="vertical", command=cvs.yview)
        sf  = tk.Frame(cvs, bg=C["bg"])
        sf.bind("<Configure>", lambda e: cvs.configure(scrollregion=cvs.bbox("all")))
        cvs.create_window((0,0), window=sf, anchor="nw")
        cvs.configure(yscrollcommand=vsb.set)
        cvs.pack(side="left", fill="both", expand=True, padx=8)
        vsb.pack(side="right", fill="y")

        meets = defaultdict(list)
        for e in entries:
            meets[e["meet"] or "Unknown Meet"].append(e)
        for meet_name, mes in sorted(meets.items(),
                                     key=lambda x: max(e["date"] for e in x[1]),
                                     reverse=True):
            hdr = tk.Frame(sf, bg=C["bg3"])
            hdr.pack(fill="x", padx=4, pady=(8,2))
            best = min(mes, key=lambda x: x["time"])
            tk.Label(hdr, text=meet_name, bg=C["bg3"], fg=C["text"],
                     font=("Segoe UI",9,"bold"), padx=8, pady=4).pack(side="left")
            tk.Label(hdr, text=max(e["date"] for e in mes).strftime("%d %b %Y"),
                     bg=C["bg3"], fg=C["dim"], font=("Segoe UI",8), padx=8).pack(side="right")
            tk.Label(hdr, text=f"Best: {best['time_str']}", bg=C["bg3"],
                     fg=C["success"], font=("Segoe UI",8,"bold"), padx=8).pack(side="right")
            for e in sorted(mes, key=lambda x: x["time"]):
                row = tk.Frame(sf, bg=C["bg2"])
                row.pack(fill="x", padx=12, pady=1)
                rc = C["success"] if e["round"]=="F" else C["dim"]
                for text, fg, w in [
                    (e["round"],    rc,       4),
                    (e["time_str"], C["text"],10),
                    (e["date_str"], C["dim"], 12),
                    (e["venue"],    C["dim"], 16),
                    (e["club"],     C["dim"], 14),
                ]:
                    tk.Label(row, text=text, bg=C["bg2"], fg=fg,
                             font=("Segoe UI",8), width=w, anchor="w",
                             padx=4, pady=3).pack(side="left")


# ─────────────────────────────────────────────────────────────
# SEASON STATS DIALOG
# ─────────────────────────────────────────────────────────────

class SeasonStatsDialog(BaseDialog):
    def __init__(self, parent, dm: DataManager, name: str, event: str):
        super().__init__(parent, "Season Stats", 620, 500)
        self.dm = dm
        self.name = name
        self.event = event
        self._build()

    def _build(self):
        tk.Label(self, text=f"Season Breakdown — {self.name}", bg=C["bg"], fg=C["text"],
                 font=("Segoe UI",12,"bold")).pack(pady=(12,4))
        entries = self.dm.sorted_entries(self.name)
        wr_info = self.dm.get_wr().get(self.event, {})
        wr_sec  = wr_info.get("wr")

        # group by year
        by_year = defaultdict(list)
        for e in entries:
            by_year[e["date"].year].append(e)

        # embed a small bar chart
        fig = Figure(figsize=(6,2.8), facecolor=C["gbg"])
        ax  = fig.add_subplot(111, facecolor=C["gbg"])
        years = sorted(by_year.keys())
        pbs   = [min(by_year[y], key=lambda x: x["time"])["time"] for y in years]
        ax.bar(years, [wa_points(p, wr_sec) if wr_sec else 0 for p in pbs],
               color=C["ds1"], alpha=0.8, zorder=3)
        for y, p in zip(years, pbs):
            ax.text(y, (wa_points(p, wr_sec) if wr_sec else 0)+2,
                    sec_to_time(p), ha="center", va="bottom",
                    color=C["text"], fontsize=7)
        ax.set_facecolor(C["gbg"])
        ax.tick_params(colors=C["dim"]); ax.set_ylabel("WA Points", color=C["dim"], fontsize=8)
        for sp in ax.spines.values(): sp.set_color(C["border"])
        ax.grid(axis="y", color=C["grid"], alpha=0.5)
        fig.tight_layout()
        cvs = FigureCanvasTkAgg(fig, self)
        cvs.get_tk_widget().pack(fill="x", padx=12, pady=4)
        cvs.draw()

        # table
        wrap = tk.Frame(self, bg=C["border"], padx=1, pady=1)
        wrap.pack(fill="both", expand=True, padx=12, pady=4)
        inner = tk.Frame(wrap, bg=C["bg2"])
        inner.pack(fill="both", expand=True)
        hdrs  = ["Year","Swims","Season PB","WA Pts","Best Meet","vs Prev"]
        widths= [6,      6,      10,          7,        30,         10]
        for j,(h,w) in enumerate(zip(hdrs,widths)):
            tk.Label(inner, text=h, bg=C["bg3"], fg=C["accent"],
                     font=("Segoe UI",8,"bold"), width=w, anchor="w",
                     padx=3, pady=3).grid(row=0, column=j, sticky="ew", padx=1, pady=1)

        prev_pb = None
        for i,yr in enumerate(years):
            bg   = C["bg2"] if i%2==0 else C["bg"]
            yes  = by_year[yr]
            pb_e = min(yes, key=lambda x: x["time"])
            pb_t = pb_e["time"]
            pts  = wa_points(pb_t, wr_sec) if wr_sec else "—"
            if prev_pb:
                diff = pb_t - prev_pb
                vs   = f"{diff:+.2f}s"
                vc   = C["success"] if diff < 0 else C["accent"]
            else:
                vs = "—"; vc = C["dim"]
            vals = [str(yr), str(len(yes)), sec_to_time(pb_t), str(pts),
                    pb_e["meet"][:30] if pb_e["meet"] else "—", vs]
            fgs  = [C["text"],C["dim"],C["success"],C["text"],C["dim"],vc]
            for j,(v,w,fg) in enumerate(zip(vals,widths,fgs)):
                tk.Label(inner, text=v, bg=bg, fg=fg, font=("Segoe UI",8),
                         width=w, anchor="w", padx=3, pady=3
                         ).grid(row=i+1, column=j, sticky="ew", padx=1)
            prev_pb = pb_t


# ─────────────────────────────────────────────────────────────
# MAIN APPLICATION
# ─────────────────────────────────────────────────────────────

class GraphSwimApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("GraphSwim")
        self.root.configure(bg=C["bg"])
        self.root.geometry("1440x900")
        self.root.minsize(1000, 680)

        self.dm = DataManager()
        self.active = [None, None]       # dataset names for DS1 / DS2
        self.view   = tk.StringVar(value="time")
        self.show_f = tk.BooleanVar(value=True)
        self.show_h = tk.BooleanVar(value=True)
        self.show_o = tk.BooleanVar(value=True)
        self.show_trend = tk.BooleanVar(value=True)
        self.show_pb    = tk.BooleanVar(value=True)
        self.show_annotations = tk.BooleanVar(value=False)
        self.marker_size = tk.IntVar(value=7)
        self.ev_var = tk.StringVar(value=list(self.dm.get_wr().keys())[0])
        self.select_mode = tk.BooleanVar(value=False)
        self._sel_pts: list[dict] = []
        self._artists: list       = []   # (scatter, entries, ds_idx)

        setup_styles()
        self._build_menu()
        self._build_topbar()
        self._build_main()
        self._restore_last_session()

    # ── menu ──────────────────────────────────────────────────
    def _build_menu(self):
        mb = tk.Menu(self.root, bg=C["bg2"], fg=C["text"],
                     activebackground=C["accent"], activeforeground="white",
                     borderwidth=0, relief="flat")
        self.root.config(menu=mb)

        def m(label):
            sub = tk.Menu(mb, tearoff=0, bg=C["bg2"], fg=C["text"],
                          activebackground=C["accent"], activeforeground="white")
            mb.add_cascade(label=label, menu=sub)
            return sub

        fm = m("File")
        fm.add_command(label="Import Tab Data (DS1)...",  command=lambda: self._import(0))
        fm.add_command(label="Import Tab Data (DS2)...",  command=lambda: self._import(1))
        fm.add_command(label="Open CSV (DS1)...",         command=lambda: self._open_csv(0))
        fm.add_command(label="Open CSV (DS2)...",         command=lambda: self._open_csv(1))
        fm.add_separator()
        fm.add_command(label="Save Active Dataset...",    command=self._save_dataset)
        fm.add_command(label="Export Graph as PNG...",    command=self._export_graph)
        fm.add_separator()
        fm.add_command(label="Exit", command=self.root.quit)

        lm = m("Launch")
        lm.add_command(label="Open TrainSwim (Training Log)...",
                       command=self._open_trainswim)

        tm = m("Tools")
        tm.add_command(label="Add Entry",               command=self._open_add_entry)
        tm.add_command(label="WA Points Calculator",    command=self._open_wa_calc)
        tm.add_separator()
        tm.add_command(label="Progression Analyzer",    command=self._open_progression)
        tm.add_command(label="Best Times Table",        command=self._open_best_times)
        tm.add_command(label="Meet History",            command=self._open_meet_history)
        tm.add_command(label="Season Stats",            command=self._open_season_stats)

        sm = m("Settings")
        sm.add_command(label="World Records Manager",   command=self._open_wr_manager)

    # ── top bar ───────────────────────────────────────────────
    def _build_topbar(self):
        bar = tk.Frame(self.root, bg=C["bg2"], height=48)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        tk.Label(bar, text="GRAPHSWIM", bg=C["bg2"], fg=C["text"],
                 font=("Segoe UI",14,"bold")).pack(side="left", padx=16, pady=10)
        tk.Label(bar, text="Performance Tracker", bg=C["bg2"], fg=C["dim"],
                 font=("Segoe UI",10)).pack(side="left")

        ef = tk.Frame(bar, bg=C["bg2"])
        ef.pack(side="right", padx=16, pady=8)
        tk.Label(ef, text="Event:", bg=C["bg2"], fg=C["dim"],
                 font=("Segoe UI",9)).pack(side="left", padx=(0,6))
        events = list(self.dm.get_wr().keys())
        self.ev_cb = ttk.Combobox(ef, textvariable=self.ev_var, values=events,
                                  width=22, state="readonly")
        self.ev_cb.pack(side="left")
        self.ev_cb.bind("<<ComboboxSelected>>", self._ev_changed)

    # ── main layout ───────────────────────────────────────────
    def _build_main(self):
        main = tk.Frame(self.root, bg=C["bg"])
        main.pack(fill="both", expand=True)

        self._build_left(main).pack(side="left", fill="y", padx=(8,0), pady=8)

        center = tk.Frame(main, bg=C["bg"])
        center.pack(side="left", fill="both", expand=True, padx=8, pady=8)
        self._build_graph(center)
        self._build_controls(center)

        self._build_right(main).pack(side="right", fill="y", padx=(0,8), pady=8)

    # ── left panel ────────────────────────────────────────────
    def _build_left(self, parent):
        frame = tk.Frame(parent, bg=C["bg2"], width=230)
        frame.pack_propagate(False)

        def ds_block(idx, color):
            lf = tk.LabelFrame(frame, text=f"Dataset {idx+1}",
                               bg=C["bg2"], fg=color,
                               font=("Segoe UI",8,"bold"),
                               relief="solid", borderwidth=1)
            lf.pack(fill="x", padx=6, pady=(8 if idx==0 else 4, 4))
            lbl = tk.Label(lf, text="No data", bg=C["bg2"], fg=C["dim"],
                           font=("Segoe UI",8), wraplength=200)
            lbl.pack(padx=6, pady=(4,2))
            bf = tk.Frame(lf, bg=C["bg2"])
            bf.pack(fill="x", padx=4, pady=(0,4))
            for t,cmd in [("Load", lambda i=idx: self._open_csv(i)),
                          ("Import", lambda i=idx: self._import(i)),
                          ("Clear", lambda i=idx: self._clear_ds(i))]:
                c = C["accent"] if t=="Clear" else C["bg3"]
                tk.Button(bf, text=t, command=cmd, bg=c, fg=C["text"],
                          relief="flat", borderwidth=0, font=("Segoe UI",8),
                          padx=6, pady=2, cursor="hand2").pack(side="left", padx=2)
            return lbl

        self.ds_lbls = [ds_block(0, C["ds1"]), ds_block(1, C["ds2"])]

        # view options
        def checkbox(parent, text, var, cmd=None):
            tk.Checkbutton(parent, text=text, variable=var,
                           bg=C["bg2"], fg=C["text"], selectcolor=C["bg3"],
                           activebackground=C["bg2"], activeforeground=C["text"],
                           font=("Segoe UI",8),
                           command=(cmd or self._refresh)).pack(padx=6, pady=2, anchor="w")

        vf = tk.LabelFrame(frame, text="View Options", bg=C["bg2"], fg=C["dim"],
                           font=("Segoe UI",8,"bold"), relief="solid", borderwidth=1)
        vf.pack(fill="x", padx=6, pady=4)
        checkbox(vf, "Show Finals",    self.show_f)
        checkbox(vf, "Show Heats",     self.show_h)
        checkbox(vf, "Show Other",     self.show_o)
        checkbox(vf, "Trend Lines",    self.show_trend)
        checkbox(vf, "PB Line",        self.show_pb)
        checkbox(vf, "Annotate PBs",   self.show_annotations)

        # progression tool
        pf = tk.LabelFrame(frame, text="Progression Tool", bg=C["bg2"], fg=C["dim"],
                           font=("Segoe UI",8,"bold"), relief="solid", borderwidth=1)
        pf.pack(fill="x", padx=6, pady=4)
        tk.Label(pf, text="Toggle, then click 2 graph\npoints to measure",
                 bg=C["bg2"], fg=C["dim"], font=("Segoe UI",7), justify="center").pack(pady=(4,2))
        tk.Checkbutton(pf, text="Select Mode", variable=self.select_mode,
                       bg=C["bg2"], fg=C["success"], selectcolor=C["bg3"],
                       activebackground=C["bg2"], activeforeground=C["success"],
                       font=("Segoe UI",8,"bold"),
                       command=self._toggle_select).pack(padx=6, pady=2, anchor="w")
        self.prog_lbl = tk.Label(pf, text="", bg=C["bg2"], fg=C["success"],
                                 font=("Segoe UI",8), wraplength=200, justify="left")
        self.prog_lbl.pack(padx=6, pady=(0,2), fill="x")
        tk.Button(pf, text="Clear", command=self._clear_sel,
                  bg=C["bg3"], fg=C["dim"], relief="flat", borderwidth=0,
                  font=("Segoe UI",8), padx=6, pady=2, cursor="hand2").pack(padx=6, pady=(0,6))

        # quick actions
        qa = tk.LabelFrame(frame, text="Quick Actions", bg=C["bg2"], fg=C["dim"],
                           font=("Segoe UI",8,"bold"), relief="solid", borderwidth=1)
        qa.pack(fill="x", padx=6, pady=4)
        for txt, cmd in [
            ("Add Entry",        self._open_add_entry),
            ("Save Dataset",     self._save_dataset),
            ("WA Calc",          self._open_wa_calc),
            ("Meet History",     self._open_meet_history),
            ("Best Times",       self._open_best_times),
            ("Season Stats",     self._open_season_stats),
            ("Progression",      self._open_progression),
            ("Export Graph",     self._export_graph),
        ]:
            tk.Button(qa, text=txt, command=cmd,
                      bg=C["bg3"], fg=C["text"], relief="flat", borderwidth=0,
                      font=("Segoe UI",8), padx=4, pady=3, cursor="hand2",
                      width=19).pack(padx=6, pady=2)
        tk.Frame(qa, bg=C["bg2"], height=4).pack()

        return frame

    # ── graph area ────────────────────────────────────────────
    def _build_graph(self, parent):
        gf = tk.Frame(parent, bg=C["gbg"])
        gf.pack(fill="both", expand=True)

        self.fig = Figure(figsize=(9,5.5), facecolor=C["gbg"])
        self.ax  = self.fig.add_subplot(111, facecolor=C["gbg"])
        self._style_ax()

        self.canvas = FigureCanvasTkAgg(self.fig, gf)
        self.canvas.get_tk_widget().configure(bg=C["gbg"], highlightthickness=0)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        tbf = tk.Frame(gf, bg=C["gbg"])
        tbf.pack(fill="x")
        self.toolbar = NavigationToolbar2Tk(self.canvas, tbf)
        self.toolbar.config(background=C["gbg"])
        for ch in self.toolbar.winfo_children():
            try: ch.config(background=C["gbg"])
            except Exception: pass
        self.toolbar.update()

        self.canvas.mpl_connect("motion_notify_event", self._on_hover)
        self.canvas.mpl_connect("button_press_event",  self._on_click)

        self._empty_graph()

    # ── controls ──────────────────────────────────────────────
    def _build_controls(self, parent):
        cf = tk.Frame(parent, bg=C["bg2"], height=44)
        cf.pack(fill="x", pady=(4,0))
        cf.pack_propagate(False)

        # Y-axis toggle
        tf = tk.Frame(cf, bg=C["bg2"])
        tf.pack(side="left", padx=12, pady=6)
        tk.Label(tf, text="Y-Axis:", bg=C["bg2"], fg=C["dim"],
                 font=("Segoe UI",9)).pack(side="left", padx=(0,6))
        for t,v in [("Time","time"),("WA Points","points")]:
            tk.Radiobutton(tf, text=t, variable=self.view, value=v,
                           bg=C["bg2"], fg=C["text"], selectcolor=C["bg3"],
                           activebackground=C["bg2"], activeforeground=C["text"],
                           font=("Segoe UI",9), command=self._refresh).pack(side="left", padx=4)

        tk.Frame(cf, bg=C["border"], width=1).pack(side="left", fill="y", pady=6)

        # marker size
        mf = tk.Frame(cf, bg=C["bg2"])
        mf.pack(side="left", padx=10, pady=6)
        tk.Label(mf, text="Dot Size:", bg=C["bg2"], fg=C["dim"],
                 font=("Segoe UI",9)).pack(side="left", padx=(0,4))
        tk.Scale(mf, from_=3, to=15, orient="horizontal", variable=self.marker_size,
                 bg=C["bg2"], fg=C["text"], troughcolor=C["bg3"], highlightthickness=0,
                 length=80, showvalue=False,
                 command=lambda _: self._refresh()).pack(side="left")

        self.status_lbl = tk.Label(cf, text="Ready", bg=C["bg2"], fg=C["dim"],
                                   font=("Segoe UI",8))
        self.status_lbl.pack(side="right", padx=12)

    # ── right panel ───────────────────────────────────────────
    def _build_right(self, parent):
        frame = tk.Frame(parent, bg=C["bg2"], width=210)
        frame.pack_propagate(False)

        tk.Label(frame, text="STATISTICS", bg=C["bg2"], fg=C["accent"],
                 font=("Segoe UI",9,"bold")).pack(padx=8, pady=(8,4), anchor="w")

        self.stat_frames = []
        self.stat_lbls   = []
        for i, col in enumerate([C["ds1"], C["ds2"]]):
            lf = tk.LabelFrame(frame, text=f"Dataset {i+1}",
                               bg=C["bg2"], fg=col,
                               font=("Segoe UI",8,"bold"), relief="solid", borderwidth=1)
            lf.pack(fill="x", padx=6, pady=4)
            lbl = tk.Label(lf, text="No data", bg=C["bg2"], fg=C["dim"],
                           font=("Segoe UI",8), justify="left", anchor="w")
            lbl.pack(padx=6, pady=4, fill="x")
            self.stat_frames.append(lf)
            self.stat_lbls.append(lbl)

        # hover info
        hf = tk.LabelFrame(frame, text="Point Info", bg=C["bg2"], fg=C["dim"],
                           font=("Segoe UI",8,"bold"), relief="solid", borderwidth=1)
        hf.pack(fill="x", padx=6, pady=4)
        self.hover_lbl = tk.Label(hf, text="Hover over a point",
                                  bg=C["bg2"], fg=C["dim"],
                                  font=("Segoe UI",8), justify="left",
                                  wraplength=185, anchor="w")
        self.hover_lbl.pack(padx=6, pady=6, fill="x")

        # WR info
        wrf = tk.LabelFrame(frame, text="World Record", bg=C["bg2"], fg=C["dim"],
                            font=("Segoe UI",8,"bold"), relief="solid", borderwidth=1)
        wrf.pack(fill="x", padx=6, pady=4)
        self.wr_lbl = tk.Label(wrf, text="", bg=C["bg2"], fg=C["gold"],
                               font=("Segoe UI",8), justify="left",
                               wraplength=185, anchor="w")
        self.wr_lbl.pack(padx=6, pady=6, fill="x")
        self._update_wr_lbl()

        return frame

    # ── graphing ──────────────────────────────────────────────
    def _style_ax(self):
        ax = self.ax
        ax.set_facecolor(C["gbg"])
        ax.spines["bottom"].set_color(C["border"])
        ax.spines["top"].set_color(C["gbg"])
        ax.spines["left"].set_color(C["border"])
        ax.spines["right"].set_color(C["gbg"])
        ax.tick_params(colors=C["dim"], which="both", labelsize=8)
        ax.xaxis.label.set_color(C["dim"])
        ax.yaxis.label.set_color(C["dim"])
        self.fig.patch.set_facecolor(C["gbg"])

    def _empty_graph(self):
        self.ax.clear()
        self._style_ax()
        self.ax.text(0.5, 0.5,
                     "No data loaded\n\nUse File → Import or Load CSV to begin",
                     transform=self.ax.transAxes, ha="center", va="center",
                     color=C["dim"], fontsize=11, fontfamily="Segoe UI")
        self.ax.grid(True, color=C["grid"], alpha=0.3, linewidth=0.5)
        self.canvas.draw()

    def _refresh(self, *_):
        self.ax.clear()
        self._style_ax()
        self._artists = []
        has = False

        ev      = self.ev_var.get()
        wr_info = self.dm.get_wr().get(ev, {})
        wr_sec  = wr_info.get("wr")
        ms      = self.marker_size.get()

        for di, name in enumerate(self.active):
            if not name or name not in self.dm.datasets:
                continue
            entries = self.dm.sorted_entries(name)
            if not entries:
                continue
            has   = True
            color = DS_COLORS[di]

            def yval(e):
                if self.view.get() == "time":
                    return e["time"]
                pts = e.get("wa_pts") or (wa_points(e["time"], wr_sec) if wr_sec else 0)
                return pts

            subsets = []
            if self.show_f.get():
                subsets.append(([e for e in entries if e["round"]=="F"], "o", "Final"))
            if self.show_h.get():
                subsets.append(([e for e in entries if e["round"]=="H"], "^", "Heat"))
            if self.show_o.get():
                subsets.append(([e for e in entries if e["round"] not in ("F","H")], "s", "Other"))

            for subset, marker, lsuffix in subsets:
                if not subset:
                    continue
                xs = [e["date"] for e in subset]
                ys = [yval(e) for e in subset]
                label = f"DS{di+1} {lsuffix}" if any(self.active[1-di:]) else lsuffix
                sc = self.ax.scatter(xs, ys, c=color, marker=marker,
                                     s=ms**2, alpha=0.88, zorder=5, label=label,
                                     edgecolors="white" if marker=="o" else color,
                                     linewidths=0.4)
                self._artists.append((sc, subset, di))

                # annotate PBs
                if self.show_annotations.get():
                    pb_val = min(ys)
                    for x, y in zip(xs, ys):
                        if y == pb_val:
                            self.ax.annotate(f"PB {sec_to_time(e['time']) if self.view.get()=='time' else y}",
                                             xy=(x, y), xytext=(8, -12),
                                             textcoords="offset points",
                                             color=color, fontsize=7, alpha=0.8)

            # trend line
            if self.show_trend.get() and len(entries) >= 2:
                all_x = np.array([mdates.date2num(e["date"]) for e in entries], dtype=float)
                all_y = np.array([yval(e) for e in entries], dtype=float)
                z = np.polyfit(all_x, all_y, 1)
                p = np.poly1d(z)
                xl = np.linspace(all_x.min(), all_x.max(), 100)
                self.ax.plot([mdates.num2date(x) for x in xl], p(xl),
                             color=color, alpha=0.3, linewidth=1.5,
                             linestyle="--", zorder=3)

            # PB line
            if self.show_pb.get() and entries:
                all_y = [yval(e) for e in entries]
                pb_v  = min(all_y) if self.view.get()=="time" else max(all_y)
                self.ax.axhline(y=pb_v, color=color, alpha=0.25,
                                linewidth=1, linestyle=":", zorder=2)
                self.ax.text(entries[-1]["date"], pb_v,
                             f"  PB {sec_to_time(pb_v) if self.view.get()=='time' else int(pb_v)}",
                             color=color, alpha=0.55, fontsize=7, va="bottom")

        if has:
            self.ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
            self.ax.xaxis.set_major_locator(mdates.AutoDateLocator())
            self.fig.autofmt_xdate(rotation=28, ha="right")
            if self.view.get() == "time":
                self.ax.set_ylabel("Time", color=C["dim"], fontsize=9)
                ytks = self.ax.get_yticks()
                self.ax.set_yticklabels([sec_to_time(t) for t in ytks],
                                        color=C["dim"], fontsize=8)
                pass  # lower time = lower on graph (trend descends as you improve)
            else:
                self.ax.set_ylabel("WA Points", color=C["dim"], fontsize=9)
            self.ax.set_xlabel("Date", color=C["dim"], fontsize=9)

            active_names = [n for n in self.active if n]
            if active_names:
                legend = self.ax.legend(facecolor=C["bg2"], edgecolor=C["border"],
                                        labelcolor=C["text"], fontsize=8)
            self.ax.grid(True, color=C["grid"], alpha=0.4, linewidth=0.5, zorder=0)
            title = " vs ".join([n for n in self.active if n])
            self.ax.set_title(f"{title}  |  {ev}", color=C["text"],
                              fontsize=10, fontweight="bold")
        else:
            self._empty_graph()
            return

        self.canvas.draw()
        self._update_stats()

    # ── hover / click ─────────────────────────────────────────
    def _on_hover(self, event):
        if event.inaxes != self.ax:
            return
        ev      = self.ev_var.get()
        wr_info = self.dm.get_wr().get(ev, {})
        wr_sec  = wr_info.get("wr")
        found   = False
        for sc, entries, di in self._artists:
            cont, ind = sc.contains(event)
            if cont and ind["ind"]:
                e   = entries[ind["ind"][0]]
                pts = e.get("wa_pts") or (wa_points(e["time"], wr_sec) if wr_sec else "N/A")
                lvl, _ = points_level(pts) if isinstance(pts, int) else ("—", C["dim"])
                self.hover_lbl.config(
                    text=f"Time:  {e['time_str']}\n"
                         f"Date:  {e['date_str']}\n"
                         f"Round: {e['round']}\n"
                         f"WA Pts: {pts}  ({lvl})\n"
                         f"Meet:  {e['meet'][:28] if e['meet'] else '—'}",
                    fg=C["text"])
                found = True
                break
        if not found:
            self.hover_lbl.config(text="Hover over a point", fg=C["dim"])

    def _on_click(self, event):
        if event.inaxes != self.ax or not self.select_mode.get():
            return
        ev      = self.ev_var.get()
        wr_info = self.dm.get_wr().get(ev, {})
        wr_sec  = wr_info.get("wr")
        for sc, entries, di in self._artists:
            cont, ind = sc.contains(event)
            if cont and ind["ind"]:
                e = entries[ind["ind"][0]]
                self._sel_pts.append(e)
                # star the clicked point
                yv = e["time"] if self.view.get()=="time" else (
                    e.get("wa_pts") or wa_points(e["time"], wr_sec) or 0)
                self.ax.scatter([e["date"]], [yv], c=C["gold"],
                                s=(ms:=self.marker_size.get()+5)**2,
                                zorder=10, marker="*")
                self.canvas.draw()
                if len(self._sel_pts) >= 2:
                    self._show_progression()
                break

    def _show_progression(self):
        p1, p2 = self._sel_pts[-2], self._sel_pts[-1]
        dt   = p2["time"] - p1["time"]
        dpct = dt / p1["time"] * 100
        impr = dt < 0
        col  = C["success"] if impr else C["accent"]
        self.prog_lbl.config(
            text=f"{'IMPROVEMENT' if impr else 'SLOWER'}\n"
                 f"From: {p1['time_str']} ({p1['date_str']})\n"
                 f"To:   {p2['time_str']} ({p2['date_str']})\n"
                 f"Δ: {dt:+.2f}s  ({dpct:+.2f}%)",
            fg=col)
        self._sel_pts.clear()
        self.select_mode.set(False)

    def _toggle_select(self):
        if self.select_mode.get():
            self._sel_pts.clear()
            self.prog_lbl.config(text="Click 2 points on the graph", fg=C["dim"])
            self.status_lbl.config(text="Select mode ON — click 2 points", fg=C["success"])
        else:
            self.status_lbl.config(text="Ready", fg=C["dim"])

    def _clear_sel(self):
        self._sel_pts.clear()
        self.prog_lbl.config(text="")
        self.select_mode.set(False)
        self._refresh()

    # ── stats ─────────────────────────────────────────────────
    def _update_stats(self):
        ev      = self.ev_var.get()
        wr_info = self.dm.get_wr().get(ev, {})
        wr_sec  = wr_info.get("wr")
        for i, name in enumerate(self.active):
            if not name or name not in self.dm.datasets:
                self.stat_lbls[i].config(text="No data", fg=C["dim"])
                continue
            s = self.dm.stats(name, wr_sec)
            if not s:
                continue
            pbf = sec_to_time(s["pb_final"]) if s["pb_final"] else "N/A"
            pbh = sec_to_time(s["pb_heat"])  if s["pb_heat"]  else "N/A"
            self.stat_lbls[i].config(
                text=f"Swims: {s['count']}\n"
                     f"PB:    {s['pb_str']}\n"
                     f"Pts:   {s['pb_pts'] or '—'}\n"
                     f"Final: {pbf}\n"
                     f"Heat:  {pbh}\n"
                     f"Impr:  {s['improvement']:.1f}%\n"
                     f"Years: {s['years']:.1f}",
                fg=C["text"])

    def _update_wr_lbl(self):
        ev   = self.ev_var.get()
        info = self.dm.get_wr().get(ev, {})
        if info:
            self.wr_lbl.config(
                text=f"{ev}\nWR: {sec_to_time(info['wr'])}\n{info.get('holder','?')}")
        else:
            self.wr_lbl.config(text="No WR data")

    def _ev_changed(self, _=None):
        self._update_wr_lbl()
        self._refresh()

    # ── dataset management ────────────────────────────────────
    def _import(self, idx):
        ImportDialog(self.root, self.dm, idx, self._on_import)

    def _on_import(self, name, entries, idx):
        self.active[idx] = name
        self.ds_lbls[idx].config(text=f"{name}\n({len(entries)} entries)", fg=C["text"])
        self._refresh()
        self._autosave(name)

    def _open_csv(self, idx):
        fp = filedialog.askopenfilename(
            title=f"Open CSV for Dataset {idx+1}",
            filetypes=[("CSV","*.csv"),("All","*.*")],
            initialdir=str(DATA_DIR))
        if not fp:
            return
        try:
            name, entries = self.dm.load_csv(fp)
            self.active[idx] = name
            self.ds_lbls[idx].config(text=f"{name}\n({len(entries)} entries)", fg=C["text"])
            self._refresh()
            self.status_lbl.config(text=f"Loaded: {name}", fg=C["success"])
        except Exception as ex:
            messagebox.showerror("Load Error", str(ex))

    def _clear_ds(self, idx):
        self.active[idx] = None
        self.ds_lbls[idx].config(text="No data", fg=C["dim"])
        self._refresh()

    def _save_dataset(self):
        name = next((n for n in self.active if n), None)
        if not name:
            messagebox.showinfo("No Data", "Load a dataset first.")
            return
        fp = filedialog.asksaveasfilename(
            title="Save Dataset",
            defaultextension=".csv",
            filetypes=[("CSV","*.csv")],
            initialdir=str(DATA_DIR),
            initialfile=f"{name}.csv")
        if fp:
            saved = self.dm.save_csv(name, fp)
            if saved:
                messagebox.showinfo("Saved", f"Saved to:\n{saved}")

    def _autosave(self, name):
        try:
            p = self.dm.save_csv(name)
            self.status_lbl.config(text=f"Auto-saved: {Path(p).name}", fg=C["success"])
        except Exception:
            pass

    def _export_graph(self):
        fp = filedialog.asksaveasfilename(
            title="Export Graph",
            defaultextension=".png",
            filetypes=[("PNG","*.png"),("SVG","*.svg"),("PDF","*.pdf")],
            initialdir=str(DATA_DIR))
        if fp:
            self.fig.savefig(fp, dpi=150, facecolor=C["gbg"],
                             bbox_inches="tight")
            self.status_lbl.config(text=f"Exported: {Path(fp).name}", fg=C["success"])

    # ── tool dialogs ──────────────────────────────────────────
    def _active_name(self):
        name = next((n for n in self.active if n), None)
        if not name:
            messagebox.showinfo("No Data", "Load a dataset first.")
        return name

    def _open_add_entry(self):
        AddEntryDialog(self.root, self.dm, self.active, self._on_entry_added)

    def _on_entry_added(self, name):
        for i in range(2):
            if self.active[i] == name:
                n = len(self.dm.datasets[name])
                self.ds_lbls[i].config(text=f"{name}\n({n} entries)", fg=C["text"])
        if name not in self.active:
            self.active[0] = name
            n = len(self.dm.datasets[name])
            self.ds_lbls[0].config(text=f"{name}\n({n} entries)", fg=C["text"])
        self._refresh()
        self._autosave(name)

    def _open_wa_calc(self):
        WACalcDialog(self.root, self.dm)

    def _open_progression(self):
        name = self._active_name()
        if name:
            ProgressionDialog(self.root, self.dm, name, self.ev_var.get())

    def _open_best_times(self):
        name = self._active_name()
        if name:
            BestTimesDialog(self.root, self.dm, name, self.ev_var.get())

    def _open_meet_history(self):
        name = self._active_name()
        if name:
            MeetHistoryDialog(self.root, self.dm, name)

    def _open_season_stats(self):
        name = self._active_name()
        if name:
            SeasonStatsDialog(self.root, self.dm, name, self.ev_var.get())

    def _open_wr_manager(self):
        WRManagerDialog(self.root, self.dm, self._on_wr_updated)

    def _on_wr_updated(self):
        self._update_wr_lbl()
        events = list(self.dm.get_wr().keys())
        self.ev_cb.configure(values=events)
        self._refresh()

    # ── cross-launch ──────────────────────────────────────────
    def _open_trainswim(self):
        script = Path(__file__).parent / "trainswim.py"
        if not script.exists():
            messagebox.showerror("Not Found", f"trainswim.py not found at:\n{script}")
            return
        subprocess.Popen([sys.executable, str(script)],
                         creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))

    # ── session restore ───────────────────────────────────────
    def _restore_last_session(self):
        try:
            files = sorted(DATA_DIR.glob("*.csv"),
                           key=lambda f: f.stat().st_mtime, reverse=True)
            if files:
                name, entries = self.dm.load_csv(str(files[0]))
                self.active[0] = name
                self.ds_lbls[0].config(text=f"{name}\n({len(entries)} entries)", fg=C["text"])
                self._refresh()
        except Exception:
            pass


# ─────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────

def main():
    root = tk.Tk()
    app  = GraphSwimApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
