#!/usr/bin/env python3
"""
TrainSwim - Personal Training Log
Session splits | Morning wellness | Lift tracker | Advanced trend analysis
Shares the GraphSwim dark theme and can load GraphSwim race CSV for correlation.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import csv
import os
from datetime import datetime, timedelta, date
from pathlib import Path
from collections import defaultdict
import statistics

import numpy as np
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.dates as mdates
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

# ─────────────────────────────────────────────────────────────
# COLOURS  (same dark palette as GraphSwim)
# ─────────────────────────────────────────────────────────────
C = {
    "bg":    "#13131f", "bg2":  "#1a1a2e", "bg3":  "#0f3460",
    "accent":"#e94560", "acc2": "#533483",
    "text":  "#eaeaea", "dim":  "#777799",
    "ok":    "#4ecca3", "warn": "#f5a623",
    "border":"#252540", "gbg":  "#0d0d1a", "grid": "#1a1a30",
    "c1":    "#00d4ff", "c2":   "#ff6b6b", "c3":   "#a29bfe",
    "c4":    "#fd79a8", "c5":   "#55efc4",
    "gold":  "#ffd700", "silver":"#c0c0c0","bronze":"#cd7f32",
}
PALETTE = [C["c1"], C["c2"], C["c3"], C["c4"], C["c5"]]

# ─────────────────────────────────────────────────────────────
# PATHS
# ─────────────────────────────────────────────────────────────
APP_DIR   = Path.home() / ".graphswim"
TRAIN_DIR = APP_DIR / "training"
TRAIN_DIR.mkdir(parents=True, exist_ok=True)

SESSIONS_CSV  = TRAIN_DIR / "sessions.csv"
WELLNESS_CSV  = TRAIN_DIR / "wellness.csv"
LIFTS_CSV     = TRAIN_DIR / "lifts.csv"

DEFAULT_DISTANCES = [15, 20, 25, 35]

# ─────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────

def parse_date(s):
    for fmt in ["%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d"]:
        try:
            return datetime.strptime(str(s).strip(), fmt).date()
        except Exception:
            pass
    return None

def fmt_date(d):
    if isinstance(d, (datetime,)):
        return d.strftime("%d/%m/%Y")
    if isinstance(d, date):
        return d.strftime("%d/%m/%Y")
    return str(d)

def week_start(d):
    """Monday of the week containing date d."""
    if isinstance(d, datetime):
        d = d.date()
    return d - timedelta(days=d.weekday())

def try_float(s):
    try:
        return float(str(s).strip())
    except Exception:
        return None

def rpe_color(rpe):
    if rpe is None: return C["dim"]
    if rpe <= 3:    return C["ok"]
    if rpe <= 6:    return C["warn"]
    return C["accent"]

def fatigue_color(f):
    if f is None: return C["dim"]
    if f <= 3:    return C["ok"]
    if f <= 6:    return C["warn"]
    return C["accent"]

def corr(xs, ys):
    """Pearson r, returns None if insufficient data."""
    try:
        xs = np.array(xs, dtype=float)
        ys = np.array(ys, dtype=float)
        if len(xs) < 3:
            return None
        r = np.corrcoef(xs, ys)[0, 1]
        return float(r)
    except Exception:
        return None

def interpret_r(r):
    if r is None: return "insufficient data", C["dim"]
    a = abs(r)
    direction = "positive" if r > 0 else "negative"
    if a < 0.2:   strength = "no clear"
    elif a < 0.4: strength = "weak"
    elif a < 0.6: strength = "moderate"
    elif a < 0.8: strength = "strong"
    else:          strength = "very strong"
    col = C["ok"] if a >= 0.5 else (C["warn"] if a >= 0.3 else C["dim"])
    return f"{strength} {direction} correlation (r={r:.2f})", col

# ─────────────────────────────────────────────────────────────
# UI HELPERS
# ─────────────────────────────────────────────────────────────

def btn(parent, text, cmd, color=None, **kw):
    b = tk.Button(parent, text=text, command=cmd,
                  bg=color or C["bg3"], fg=C["text"],
                  activebackground=C["acc2"], activeforeground=C["text"],
                  font=("Segoe UI", 9), relief="flat",
                  borderwidth=0, cursor="hand2", padx=10, pady=4, **kw)
    return b

def lbl(parent, text, size=9, fg=None, bold=False, bg=None, **kw):
    f = ("Segoe UI", size, "bold") if bold else ("Segoe UI", size)
    return tk.Label(parent, text=text, bg=bg or C["bg"],
                    fg=fg or C["text"], font=f, **kw)

def entry(parent, var, width=14):
    return tk.Entry(parent, textvariable=var,
                    bg=C["bg2"], fg=C["text"], insertbackground=C["text"],
                    relief="flat", font=("Segoe UI", 9), width=width,
                    highlightbackground=C["border"],
                    highlightcolor=C["accent"], highlightthickness=1)

def combo(parent, var, values, width=14, state="normal"):
    cb = ttk.Combobox(parent, textvariable=var, values=values,
                      width=width, state=state)
    return cb

def sep(parent):
    tk.Frame(parent, bg=C["border"], height=1).pack(fill="x", padx=8, pady=4)

def section(parent, title, color=None):
    f = tk.LabelFrame(parent, text=title, bg=C["bg2"],
                      fg=color or C["dim"],
                      font=("Segoe UI", 8, "bold"),
                      relief="solid", borderwidth=1)
    return f

def setup_styles():
    s = ttk.Style()
    s.theme_use("clam")
    s.configure("TNotebook",     background=C["bg"],  bordercolor=C["border"])
    s.configure("TNotebook.Tab", background=C["bg2"], foreground=C["dim"], padding=(12, 5))
    s.map("TNotebook.Tab", background=[("selected", C["bg3"])],
          foreground=[("selected", C["text"])])
    s.configure("TCombobox",     background=C["bg2"], foreground=C["text"],
                fieldbackground=C["bg2"], selectbackground=C["accent"],
                arrowcolor=C["dim"])
    s.configure("Vertical.TScrollbar", background=C["bg2"],
                troughcolor=C["bg"], arrowcolor=C["dim"])
    s.configure("TSpinbox", background=C["bg2"], foreground=C["text"],
                fieldbackground=C["bg2"])

def style_ax(ax, fig):
    ax.set_facecolor(C["gbg"])
    fig.patch.set_facecolor(C["gbg"])
    for sp in ax.spines.values():
        sp.set_color(C["border"])
    ax.spines["top"].set_color(C["gbg"])
    ax.spines["right"].set_color(C["gbg"])
    ax.tick_params(colors=C["dim"], labelsize=8)
    ax.grid(True, color=C["grid"], alpha=0.4, linewidth=0.5, zorder=0)

def embed_fig(fig, parent):
    cvs = FigureCanvasTkAgg(fig, parent)
    cvs.get_tk_widget().configure(bg=C["gbg"], highlightthickness=0)
    cvs.get_tk_widget().pack(fill="both", expand=True)
    return cvs

def scrollable(parent):
    """Return (outer_frame, inner_frame) with vertical scroll."""
    outer = tk.Frame(parent, bg=C["bg2"])
    cvs   = tk.Canvas(outer, bg=C["bg2"], highlightthickness=0)
    vsb   = ttk.Scrollbar(outer, orient="vertical", command=cvs.yview)
    inner = tk.Frame(cvs, bg=C["bg2"])
    inner.bind("<Configure>", lambda e: cvs.configure(scrollregion=cvs.bbox("all")))
    cvs.create_window((0, 0), window=inner, anchor="nw")
    cvs.configure(yscrollcommand=vsb.set)
    cvs.pack(side="left", fill="both", expand=True)
    vsb.pack(side="right", fill="y")
    return outer, inner

# ─────────────────────────────────────────────────────────────
# DATA MANAGER
# ─────────────────────────────────────────────────────────────

class TrainDB:
    """
    sessions  : list of dicts  {date, session_name, distance_m, time_sec, rep, rpe, notes}
    wellness  : list of dicts  {date, fatigue, notes}
    lifts     : list of dicts  {date, lift, set_no, reps, weight_kg, notes}
    """

    def __init__(self):
        self.sessions: list[dict] = []
        self.wellness: list[dict] = []
        self.lifts:    list[dict] = []
        self._load_all()

    # ── persistence ───────────────────────────────────────────
    def _load_all(self):
        self.sessions = self._read(SESSIONS_CSV,
            ["date","session","distance_m","time_sec","rep","rpe","notes"])
        self.wellness = self._read(WELLNESS_CSV,
            ["date","fatigue","notes"])
        self.lifts    = self._read(LIFTS_CSV,
            ["date","lift","set_no","reps","weight_kg","notes"])
        self._cast()

    def _read(self, path, fallback_fields):
        rows = []
        if not path.exists():
            return rows
        with open(path, "r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append(dict(row))
        return rows

    def _cast(self):
        for r in self.sessions:
            r["_date"]     = parse_date(r.get("date",""))
            r["_dist"]     = try_float(r.get("distance_m",""))
            r["_time"]     = try_float(r.get("time_sec",""))
            r["_rpe"]      = try_float(r.get("rpe",""))
        for r in self.wellness:
            r["_date"]    = parse_date(r.get("date",""))
            r["_fatigue"] = try_float(r.get("fatigue",""))
        for r in self.lifts:
            r["_date"]    = parse_date(r.get("date",""))
            r["_weight"]  = try_float(r.get("weight_kg",""))
            r["_reps"]    = try_float(r.get("reps",""))

    def _save_sessions(self):
        self._write(SESSIONS_CSV,
            ["date","session","distance_m","time_sec","rep","rpe","notes"],
            self.sessions)

    def _save_wellness(self):
        self._write(WELLNESS_CSV, ["date","fatigue","notes"], self.wellness)

    def _save_lifts(self):
        self._write(LIFTS_CSV,
            ["date","lift","set_no","reps","weight_kg","notes"], self.lifts)

    def _write(self, path, fields, rows):
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            for r in rows:
                w.writerow({k: r.get(k,"") for k in fields})

    # ── add helpers ───────────────────────────────────────────
    def add_split(self, date_str, session, dist_m, time_sec, rep, rpe, notes=""):
        r = {"date": date_str, "session": session,
             "distance_m": dist_m, "time_sec": time_sec,
             "rep": rep, "rpe": rpe, "notes": notes,
             "_date": parse_date(date_str),
             "_dist": try_float(dist_m), "_time": try_float(time_sec),
             "_rpe":  try_float(rpe)}
        self.sessions.append(r)
        self._save_sessions()

    def add_wellness(self, date_str, fatigue, notes=""):
        # replace existing entry for same date
        self.wellness = [r for r in self.wellness if r.get("date","") != date_str]
        r = {"date": date_str, "fatigue": fatigue, "notes": notes,
             "_date": parse_date(date_str), "_fatigue": try_float(fatigue)}
        self.wellness.append(r)
        self.wellness.sort(key=lambda x: (x["_date"] or date.min))
        self._save_wellness()

    def add_lift(self, date_str, lift, set_no, reps, weight_kg, notes=""):
        r = {"date": date_str, "lift": lift, "set_no": set_no,
             "reps": reps, "weight_kg": weight_kg, "notes": notes,
             "_date": parse_date(date_str),
             "_weight": try_float(weight_kg), "_reps": try_float(reps)}
        self.lifts.append(r)
        self._save_lifts()

    def delete_split(self, idx):
        if 0 <= idx < len(self.sessions):
            del self.sessions[idx]
            self._save_sessions()

    def delete_wellness(self, idx):
        if 0 <= idx < len(self.wellness):
            del self.wellness[idx]
            self._save_wellness()

    def delete_lift(self, idx):
        if 0 <= idx < len(self.lifts):
            del self.lifts[idx]
            self._save_lifts()

    # ── queries ───────────────────────────────────────────────
    def sessions_by_date(self):
        return sorted(self.sessions, key=lambda r: (r["_date"] or date.min))

    def distances(self):
        ds = set()
        for r in self.sessions:
            if r["_dist"] is not None:
                ds.add(r["_dist"])
        return sorted(ds)

    def session_names(self):
        return sorted(set(r.get("session","") for r in self.sessions if r.get("session","")))

    def lift_names(self):
        return sorted(set(r.get("lift","") for r in self.lifts if r.get("lift","")))

    def session_averages(self, dist_m=None, session_name=None):
        """
        Returns list of (date, session_name, avg_time, rpe) per training session.
        Groups by (date, session_name, dist_m).
        """
        groups = defaultdict(list)
        for r in self.sessions:
            if r["_time"] is None or r["_date"] is None:
                continue
            if dist_m is not None and r["_dist"] != dist_m:
                continue
            if session_name and r.get("session","") != session_name:
                continue
            key = (r["_date"], r.get("session",""), r["_dist"])
            groups[key].append(r)

        result = []
        for (d, sn, dist), rows in groups.items():
            times = [r["_time"] for r in rows]
            rpe   = rows[-1]["_rpe"]   # rpe constant per session
            result.append({
                "date": d, "session": sn, "dist": dist,
                "avg": statistics.mean(times),
                "best": min(times),
                "worst": max(times),
                "count": len(times),
                "rpe": rpe,
                "times": times,
            })
        result.sort(key=lambda x: (x["date"], x["dist"]))
        return result

    def weekly_avgs(self, dist_m=None):
        """Returns {week_start_date: {dist: avg_time}} """
        avgs = self.session_averages(dist_m)
        by_week = defaultdict(lambda: defaultdict(list))
        for a in avgs:
            ws = week_start(a["date"])
            by_week[ws][a["dist"]].append(a["avg"])
        result = {}
        for ws, dists in by_week.items():
            result[ws] = {d: statistics.mean(ts) for d, ts in dists.items()}
        return result

    def wellness_by_date(self):
        return sorted([r for r in self.wellness if r["_date"] is not None],
                      key=lambda r: r["_date"])

    def lift_averages(self, lift_name):
        rows = [r for r in self.lifts if r.get("lift","") == lift_name
                and r["_date"] is not None]
        by_date = defaultdict(list)
        for r in rows:
            by_date[r["_date"]].append(r)
        result = []
        for d, rs in sorted(by_date.items()):
            weights = [r["_weight"] for r in rs if r["_weight"] is not None]
            reps    = [r["_reps"]   for r in rs if r["_reps"]   is not None]
            # estimate 1RM via Epley: w*(1 + reps/30)
            one_rms = []
            for r in rs:
                if r["_weight"] and r["_reps"]:
                    one_rms.append(r["_weight"] * (1 + r["_reps"] / 30))
            result.append({
                "date": d,
                "max_weight": max(weights) if weights else None,
                "avg_weight": statistics.mean(weights) if weights else None,
                "est_1rm": max(one_rms) if one_rms else None,
                "rows": rs,
            })
        return result


# ─────────────────────────────────────────────────────────────
# TRAINING TAB
# ─────────────────────────────────────────────────────────────

class TrainingTab(tk.Frame):
    def __init__(self, parent, db: TrainDB):
        super().__init__(parent, bg=C["bg"])
        self.db = db
        self._build()

    def _build(self):
        # ── left: add form ───────────────────────────────────
        left = tk.Frame(self, bg=C["bg2"], width=260)
        left.pack(side="left", fill="y", padx=(8,0), pady=8)
        left.pack_propagate(False)

        lbl(left, "Log Training Splits", size=11, bold=True, fg=C["accent"],
            bg=C["bg2"]).pack(padx=10, pady=(10,6))

        # session info
        sf = section(left, "Session Info", C["c1"])
        sf.pack(fill="x", padx=6, pady=(4,2))

        self.v_date    = tk.StringVar(value=datetime.now().strftime("%d/%m/%Y"))
        self.v_session = tk.StringVar(value="AM Sprint")
        self.v_rpe     = tk.StringVar(value="6")

        for lab, var, wid, vals in [
            ("Date",    self.v_date,    14, None),
            ("Session", self.v_session, 14, ["AM Sprint","PM Tech","Time Trial","Race Pace","Endurance"]),
            ("RPE (1-10)", self.v_rpe,  5,  [str(i) for i in range(1,11)]),
        ]:
            r = tk.Frame(sf, bg=C["bg2"])
            r.pack(fill="x", padx=6, pady=3)
            lbl(r, lab+":", size=8, fg=C["dim"], bg=C["bg2"], width=12, anchor="e").pack(side="left")
            if vals:
                combo(r, var, vals, width=wid).pack(side="left", padx=(4,0))
            else:
                entry(r, var, wid).pack(side="left", padx=(4,0))

        # splits entry
        spl = section(left, "Add Splits", C["c1"])
        spl.pack(fill="x", padx=6, pady=(4,2))

        self.v_dist = tk.StringVar(value="15")
        r = tk.Frame(spl, bg=C["bg2"]); r.pack(fill="x", padx=6, pady=3)
        lbl(r, "Distance (m):", size=8, fg=C["dim"], bg=C["bg2"], width=13, anchor="e").pack(side="left")
        combo(r, self.v_dist, [str(d) for d in DEFAULT_DISTANCES]+["custom"], width=8).pack(side="left", padx=4)

        lbl(spl, "Times (one per line, seconds):", size=8, fg=C["dim"], bg=C["bg2"],
            anchor="w").pack(padx=6, pady=(4,0))
        self.times_txt = tk.Text(spl, bg=C["bg3"], fg=C["text"], insertbackground=C["text"],
                                 font=("Courier New", 10), relief="flat", height=6, width=22)
        self.times_txt.pack(padx=6, pady=4)
        lbl(spl, "e.g.  3.45  → Enter  3.52  → ...", size=7, fg=C["dim"], bg=C["bg2"]).pack(padx=6)

        self.split_status = lbl(spl, "", size=8, fg=C["ok"], bg=C["bg2"])
        self.split_status.pack(padx=6, pady=2)
        btn(spl, "Save Splits", self._save_splits, color=C["accent"]).pack(padx=6, pady=(2,8), fill="x")

        # view controls
        vc = section(left, "Graph Options", C["dim"])
        vc.pack(fill="x", padx=6, pady=4)

        self.v_view_dist = tk.StringVar(value="all")
        self.v_view_sn   = tk.StringVar(value="all")
        self.v_show_avg  = tk.BooleanVar(value=True)
        self.v_show_best = tk.BooleanVar(value=True)
        self.v_weeks     = tk.IntVar(value=8)
        self.v_week_comp = tk.BooleanVar(value=False)

        for lab, var, vals in [
            ("Distance", self.v_view_dist, ["all"]+[str(d) for d in DEFAULT_DISTANCES]),
            ("Session",  self.v_view_sn,   ["all"]),
        ]:
            r = tk.Frame(vc, bg=C["bg2"]); r.pack(fill="x", padx=6, pady=3)
            lbl(r, lab+":", size=8, fg=C["dim"], bg=C["bg2"], width=10, anchor="e").pack(side="left")
            cb = combo(r, var, vals, width=10)
            cb.pack(side="left", padx=4)

        self.dist_cb = self.nametowidget(vc.winfo_children()[-2].winfo_children()[1].winfo_pathname(
            vc.winfo_children()[-2].winfo_children()[1].winfo_id()))

        for lab, var in [("Session Avg", self.v_show_avg), ("Session Best", self.v_show_best),
                          ("Week comparison", self.v_week_comp)]:
            tk.Checkbutton(vc, text=lab, variable=var,
                           bg=C["bg2"], fg=C["text"], selectcolor=C["bg3"],
                           activebackground=C["bg2"], font=("Segoe UI",8),
                           command=self._refresh_graph).pack(padx=6, anchor="w")

        r2 = tk.Frame(vc, bg=C["bg2"]); r2.pack(fill="x", padx=6, pady=3)
        lbl(r2, "Weeks shown:", size=8, fg=C["dim"], bg=C["bg2"], width=12, anchor="e").pack(side="left")
        tk.Spinbox(r2, from_=2, to=52, textvariable=self.v_weeks, width=4,
                   bg=C["bg2"], fg=C["text"], insertbackground=C["text"],
                   buttonbackground=C["bg3"], relief="flat",
                   command=self._refresh_graph).pack(side="left", padx=4)

        btn(vc, "Refresh Graph", self._refresh_graph, color=C["bg3"]).pack(padx=6, pady=(4,8), fill="x")

        # ── center: graph + log ──────────────────────────────
        center = tk.Frame(self, bg=C["bg"])
        center.pack(side="left", fill="both", expand=True, padx=8, pady=8)

        self.fig = Figure(figsize=(9, 5), facecolor=C["gbg"])
        self.ax  = self.fig.add_subplot(111, facecolor=C["gbg"])
        style_ax(self.ax, self.fig)
        self.cvs = embed_fig(self.fig, center)

        # week comparison strip
        self.wk_frame = tk.Frame(center, bg=C["bg2"], height=70)
        self.wk_frame.pack(fill="x", pady=(4,0))

        # recent log
        lbl(center, "Recent Splits", size=9, bold=True, fg=C["dim"]).pack(anchor="w", padx=4, pady=(4,2))
        log_wrap, self.log_inner = scrollable(center)
        log_wrap.pack(fill="both", expand=False, pady=(0,4))
        log_wrap.configure(height=130)

        self._refresh_graph()
        self._refresh_log()

    def _save_splits(self):
        raw   = self.times_txt.get("1.0", "end").strip()
        times = [t.strip() for t in raw.replace(",", "\n").split("\n") if t.strip()]
        if not times:
            self.split_status.config(text="Enter at least one time", fg=C["accent"])
            return
        floats = [try_float(t) for t in times]
        if any(f is None for f in floats):
            self.split_status.config(text="Invalid time value", fg=C["accent"])
            return
        dist = self.v_dist.get()
        sn   = self.v_session.get().strip() or "Session"
        d    = self.v_date.get().strip()
        rpe  = self.v_rpe.get().strip()
        if not parse_date(d):
            self.split_status.config(text="Invalid date", fg=C["accent"])
            return
        for i, t in enumerate(floats, 1):
            self.db.add_split(d, sn, dist, str(t), str(i), rpe)
        self.split_status.config(text=f"Saved {len(floats)} splits!", fg=C["ok"])
        self.times_txt.delete("1.0", "end")
        self._update_session_combo()
        self._refresh_graph()
        self._refresh_log()

    def _update_session_combo(self):
        names = ["all"] + self.db.session_names()
        self.v_view_sn.set("all")
        # update the session combo in view controls
        for w in self.winfo_children():
            pass  # handled on next open

    def _refresh_graph(self):
        self.ax.clear()
        style_ax(self.ax, self.fig)

        dist_filter = try_float(self.v_view_dist.get())
        sn_filter   = self.v_view_sn.get()
        if sn_filter == "all": sn_filter = None
        weeks_n     = self.v_weeks.get()
        cutoff      = date.today() - timedelta(weeks=weeks_n)

        avgs = self.db.session_averages(dist_m=dist_filter, session_name=sn_filter)
        avgs = [a for a in avgs if a["date"] >= cutoff]

        if not avgs:
            self.ax.text(0.5, 0.5, "No training data yet\nLog some splits to see your graph",
                         transform=self.ax.transAxes, ha="center", va="center",
                         color=C["dim"], fontsize=11)
            self.cvs.draw()
            return

        # group by distance for colouring
        dists = sorted(set(a["dist"] for a in avgs))
        for i, d in enumerate(dists):
            color = PALETTE[i % len(PALETTE)]
            sub   = [a for a in avgs if a["dist"] == d]
            xs    = [a["date"] for a in sub]

            if self.v_show_avg.get():
                ys = [a["avg"] for a in sub]
                self.ax.plot(xs, ys, "o-", color=color, alpha=0.85,
                             linewidth=1.5, markersize=6, label=f"{int(d)}m avg", zorder=4)
            if self.v_show_best.get():
                yb = [a["best"] for a in sub]
                self.ax.plot(xs, yb, "^--", color=color, alpha=0.45,
                             linewidth=1, markersize=5, label=f"{int(d)}m best", zorder=3)

            # trend
            if len(sub) >= 3:
                xn = np.array([mdates.date2num(a["date"]) for a in sub], dtype=float)
                yn = np.array([a["avg"] for a in sub], dtype=float)
                z  = np.polyfit(xn, yn, 1)
                p  = np.poly1d(z)
                xl = np.linspace(xn.min(), xn.max(), 80)
                self.ax.plot([mdates.num2date(x) for x in xl], p(xl),
                             color=color, alpha=0.2, linewidth=2, zorder=2)

        self.ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
        self.ax.xaxis.set_major_locator(mdates.AutoDateLocator())
        self.fig.autofmt_xdate(rotation=25, ha="right")
        self.ax.set_ylabel("Time (s)", color=C["dim"], fontsize=9)
        self.ax.invert_yaxis()
        self.ax.legend(facecolor=C["bg2"], edgecolor=C["border"],
                       labelcolor=C["text"], fontsize=8)
        title = f"Training Splits — last {weeks_n} weeks"
        if sn_filter:
            title += f" | {sn_filter}"
        self.ax.set_title(title, color=C["text"], fontsize=10, fontweight="bold")
        self.cvs.draw()
        self._refresh_week_strip()

    def _refresh_week_strip(self):
        for w in self.wk_frame.winfo_children():
            w.destroy()
        if not self.v_week_comp.get():
            return

        dist_filter = try_float(self.v_view_dist.get())
        weekly = self.db.weekly_avgs(dist_filter)
        if not weekly:
            return

        weeks = sorted(weekly.keys(), reverse=True)[:4]   # latest 4 weeks
        dists = sorted(set(d for w in weekly.values() for d in w))

        tk.Label(self.wk_frame, text="Week Comparison", bg=C["bg2"], fg=C["accent"],
                 font=("Segoe UI",8,"bold")).grid(row=0, column=0, padx=8, pady=2, sticky="w")

        for j, ws in enumerate(weeks):
            lbl_text = "This wk" if j == 0 else (f"-{j}wk" if j==1 else f"-{j}wks")
            tk.Label(self.wk_frame, text=lbl_text, bg=C["bg2"], fg=C["dim"],
                     font=("Segoe UI",7)).grid(row=1, column=j+1, padx=8)

        for i, d in enumerate(dists):
            tk.Label(self.wk_frame, text=f"{int(d)}m", bg=C["bg2"], fg=PALETTE[i % len(PALETTE)],
                     font=("Segoe UI",8,"bold")).grid(row=i+2, column=0, padx=8, pady=1, sticky="e")
            prev_avg = None
            for j, ws in enumerate(weeks):
                avg = weekly.get(ws, {}).get(d)
                if avg is None:
                    tk.Label(self.wk_frame, text="—", bg=C["bg2"], fg=C["dim"],
                             font=("Segoe UI",8)).grid(row=i+2, column=j+1, padx=8)
                else:
                    if prev_avg is not None:
                        diff  = avg - prev_avg
                        col   = C["ok"] if diff < 0 else C["accent"]
                        extra = f" ({diff:+.2f})"
                    else:
                        col   = C["text"]
                        extra = ""
                    tk.Label(self.wk_frame, text=f"{avg:.2f}s{extra}", bg=C["bg2"],
                             fg=col, font=("Segoe UI",8)).grid(row=i+2, column=j+1, padx=8)
                    prev_avg = avg

    def _refresh_log(self):
        for w in self.log_inner.winfo_children():
            w.destroy()
        rows = self.db.sessions_by_date()[-40:]   # last 40 entries
        if not rows:
            lbl(self.log_inner, "No entries yet", fg=C["dim"], bg=C["bg2"]).pack()
            return
        hdrs = ["#","Date","Session","Dist","Time","Rep","RPE",""]
        wids = [3,  10,    14,       5,     7,      4,    4,   4]
        for j,(h,w) in enumerate(zip(hdrs,wids)):
            tk.Label(self.log_inner, text=h, bg=C["bg3"], fg=C["accent"],
                     font=("Segoe UI",7,"bold"), width=w, anchor="w",
                     padx=3, pady=2).grid(row=0, column=j, sticky="ew", padx=1, pady=1)
        for i, r in enumerate(reversed(rows)):
            idx = len(rows) - 1 - i
            bg  = C["bg2"] if i%2==0 else C["bg"]
            rc  = rpe_color(r["_rpe"])
            vals = [str(idx+1), r.get("date",""), r.get("session",""),
                    r.get("distance_m",""), r.get("time_sec",""),
                    r.get("rep",""), r.get("rpe","")]
            fgs  = [C["dim"],C["text"],C["c1"],C["c3"],C["ok"],C["dim"],rc]
            for j,(v,w,fg) in enumerate(zip(vals,wids,fgs)):
                tk.Label(self.log_inner, text=v, bg=bg, fg=fg,
                         font=("Segoe UI",7), width=w, anchor="w",
                         padx=3, pady=2).grid(row=i+1, column=j, sticky="ew", padx=1)
            # delete btn
            def mk_del(i=idx):
                return lambda: (self.db.delete_split(i), self._refresh_graph(), self._refresh_log())
            tk.Button(self.log_inner, text="✕", command=mk_del(),
                      bg=bg, fg=C["accent"], relief="flat", borderwidth=0,
                      font=("Segoe UI",7), width=2, cursor="hand2"
                      ).grid(row=i+1, column=7, padx=1)


# ─────────────────────────────────────────────────────────────
# WELLNESS TAB
# ─────────────────────────────────────────────────────────────

class WellnessTab(tk.Frame):
    def __init__(self, parent, db: TrainDB):
        super().__init__(parent, bg=C["bg"])
        self.db = db
        self._build()

    def _build(self):
        # left form
        left = tk.Frame(self, bg=C["bg2"], width=240)
        left.pack(side="left", fill="y", padx=(8,0), pady=8)
        left.pack_propagate(False)

        lbl(left, "Morning Wellness Log", size=11, bold=True, fg=C["accent"],
            bg=C["bg2"]).pack(padx=10, pady=(10,6))

        sf = section(left, "Today's Entry", C["ok"])
        sf.pack(fill="x", padx=6, pady=(4,2))

        self.v_date    = tk.StringVar(value=datetime.now().strftime("%d/%m/%Y"))
        self.v_fatigue = tk.StringVar(value="5")
        self.v_notes   = tk.StringVar()

        for lab, var, vals in [
            ("Date",         self.v_date,    None),
            ("Fatigue (1-10)", self.v_fatigue, [str(i) for i in range(1,11)]),
        ]:
            r = tk.Frame(sf, bg=C["bg2"]); r.pack(fill="x", padx=6, pady=4)
            lbl(r, lab+":", size=8, fg=C["dim"], bg=C["bg2"], width=14, anchor="e").pack(side="left")
            if vals:
                combo(r, var, vals, width=6).pack(side="left", padx=4)
            else:
                entry(r, var, 14).pack(side="left", padx=4)

        r = tk.Frame(sf, bg=C["bg2"]); r.pack(fill="x", padx=6, pady=4)
        lbl(r, "Notes:", size=8, fg=C["dim"], bg=C["bg2"], width=8, anchor="e").pack(side="left")
        entry(r, self.v_notes, 16).pack(side="left", padx=4)

        # visual slider
        lbl(sf, "Drag to set fatigue:", size=8, fg=C["dim"], bg=C["bg2"]).pack(padx=6)
        self.fatigue_scale = tk.Scale(sf, from_=1, to=10, orient="horizontal",
                                      variable=self.v_fatigue,
                                      bg=C["bg2"], fg=C["text"],
                                      troughcolor=C["bg3"], highlightthickness=0,
                                      activebackground=C["accent"],
                                      length=180, font=("Segoe UI",8),
                                      command=self._scale_moved)
        self.fatigue_scale.pack(padx=6, pady=4)
        self.v_fatigue.trace_add("write", self._update_fatigue_color)

        self.status_lbl = lbl(sf, "", size=8, fg=C["ok"], bg=C["bg2"])
        self.status_lbl.pack(padx=6, pady=2)
        btn(sf, "Log Entry", self._save, color=C["accent"]).pack(padx=6, pady=(2,8), fill="x")

        # graph options
        gf = section(left, "Graph Options", C["dim"])
        gf.pack(fill="x", padx=6, pady=4)
        self.v_weeks = tk.IntVar(value=12)
        r = tk.Frame(gf, bg=C["bg2"]); r.pack(fill="x", padx=6, pady=4)
        lbl(r, "Weeks:", size=8, fg=C["dim"], bg=C["bg2"], width=8, anchor="e").pack(side="left")
        tk.Spinbox(r, from_=2, to=52, textvariable=self.v_weeks, width=4,
                   bg=C["bg2"], fg=C["text"], relief="flat",
                   buttonbackground=C["bg3"],
                   command=self._refresh_graph).pack(side="left", padx=4)
        btn(gf, "Refresh", self._refresh_graph, color=C["bg3"]).pack(padx=6, pady=(2,8), fill="x")

        # center
        center = tk.Frame(self, bg=C["bg"])
        center.pack(side="left", fill="both", expand=True, padx=8, pady=8)

        # summary strip
        self.sum_frame = tk.Frame(center, bg=C["bg2"], height=48)
        self.sum_frame.pack(fill="x", pady=(0,4))

        self.fig = Figure(figsize=(9, 4.5), facecolor=C["gbg"])
        self.ax  = self.fig.add_subplot(111, facecolor=C["gbg"])
        style_ax(self.ax, self.fig)
        self.cvs = embed_fig(self.fig, center)

        # log table
        lbl(center, "Recent Entries", size=9, bold=True, fg=C["dim"]).pack(anchor="w", padx=4, pady=(4,2))
        log_wrap, self.log_inner = scrollable(center)
        log_wrap.pack(fill="both", expand=False)
        log_wrap.configure(height=120)

        self._refresh_graph()
        self._refresh_log()
        self._refresh_summary()

    def _scale_moved(self, _=None):
        self._update_fatigue_color()

    def _update_fatigue_color(self, *_):
        try:
            f = int(float(self.v_fatigue.get()))
            self.fatigue_scale.config(troughcolor=fatigue_color(f))
        except Exception:
            pass

    def _save(self):
        d = self.v_date.get().strip()
        f = self.v_fatigue.get().strip()
        if not parse_date(d):
            self.status_lbl.config(text="Invalid date", fg=C["accent"])
            return
        if not try_float(f) or not (1 <= float(f) <= 10):
            self.status_lbl.config(text="Fatigue must be 1–10", fg=C["accent"])
            return
        self.db.add_wellness(d, f, self.v_notes.get())
        self.status_lbl.config(text="Logged!", fg=C["ok"])
        self._refresh_graph()
        self._refresh_log()
        self._refresh_summary()

    def _refresh_summary(self):
        for w in self.sum_frame.winfo_children():
            w.destroy()
        rows = self.db.wellness_by_date()
        if not rows: return
        vals_7  = [r["_fatigue"] for r in rows[-7:]  if r["_fatigue"] is not None]
        vals_30 = [r["_fatigue"] for r in rows[-30:] if r["_fatigue"] is not None]
        today   = rows[-1]["_fatigue"] if rows else None

        for lab, val in [
            ("Today",       today),
            ("7-day avg",   statistics.mean(vals_7)  if vals_7  else None),
            ("30-day avg",  statistics.mean(vals_30) if vals_30 else None),
            ("High (30d)",  max(vals_30)             if vals_30 else None),
            ("Low (30d)",   min(vals_30)             if vals_30 else None),
        ]:
            f = tk.Frame(self.sum_frame, bg=C["bg2"])
            f.pack(side="left", expand=True, padx=8, pady=6)
            tk.Label(f, text=lab, bg=C["bg2"], fg=C["dim"],
                     font=("Segoe UI",7)).pack()
            disp = f"{val:.1f}" if val is not None else "—"
            tk.Label(f, text=disp, bg=C["bg2"],
                     fg=fatigue_color(val) if val else C["dim"],
                     font=("Segoe UI",13,"bold")).pack()

    def _refresh_graph(self):
        self.ax.clear()
        style_ax(self.ax, self.fig)
        rows = self.db.wellness_by_date()
        cutoff = date.today() - timedelta(weeks=self.v_weeks.get())
        rows   = [r for r in rows if r["_date"] and r["_date"] >= cutoff]
        if not rows:
            self.ax.text(0.5, 0.5, "No wellness data yet", transform=self.ax.transAxes,
                         ha="center", va="center", color=C["dim"], fontsize=11)
            self.cvs.draw()
            return

        xs = [r["_date"] for r in rows]
        ys = [r["_fatigue"] for r in rows]

        # bar chart coloured by fatigue
        for x, y in zip(xs, ys):
            self.ax.bar(x, y, color=fatigue_color(y), alpha=0.75, width=0.8, zorder=3)

        # 7-day rolling average
        if len(ys) >= 3:
            rolling = []
            for i in range(len(ys)):
                window = [v for v in ys[max(0,i-3):i+4] if v is not None]
                rolling.append(statistics.mean(window) if window else None)
            valid = [(x, y) for x, y in zip(xs, rolling) if y is not None]
            if valid:
                self.ax.plot([v[0] for v in valid], [v[1] for v in valid],
                             "-", color=C["c1"], linewidth=2, alpha=0.7, label="7-day avg", zorder=5)

        self.ax.set_ylim(0, 11)
        self.ax.set_yticks(range(1, 11))
        # colour band labels
        self.ax.axhspan(1, 4, alpha=0.04, color=C["ok"])
        self.ax.axhspan(4, 7, alpha=0.04, color=C["warn"])
        self.ax.axhspan(7, 10, alpha=0.04, color=C["accent"])
        self.ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
        self.ax.xaxis.set_major_locator(mdates.AutoDateLocator())
        self.fig.autofmt_xdate(rotation=25, ha="right")
        self.ax.set_ylabel("Morning Fatigue", color=C["dim"], fontsize=9)
        self.ax.set_title("Morning Fatigue / Wellness Log", color=C["text"],
                          fontsize=10, fontweight="bold")
        self.ax.legend(facecolor=C["bg2"], edgecolor=C["border"],
                       labelcolor=C["text"], fontsize=8)
        self.cvs.draw()

    def _refresh_log(self):
        for w in self.log_inner.winfo_children():
            w.destroy()
        rows = list(reversed(self.db.wellness_by_date()[-30:]))
        if not rows:
            lbl(self.log_inner, "No entries", fg=C["dim"], bg=C["bg2"]).pack()
            return
        for j, (h, w) in enumerate(zip(["#","Date","Fatigue","Notes",""], [3,12,8,30,4])):
            tk.Label(self.log_inner, text=h, bg=C["bg3"], fg=C["accent"],
                     font=("Segoe UI",7,"bold"), width=w, anchor="w",
                     padx=3, pady=2).grid(row=0, column=j, sticky="ew", padx=1, pady=1)
        for i, r in enumerate(rows):
            idx = len(self.db.wellness) - 1 - i
            bg  = C["bg2"] if i%2==0 else C["bg"]
            fc  = fatigue_color(r["_fatigue"])
            for j,(v,w,fg) in enumerate(zip(
                [str(i+1), r.get("date",""), str(r.get("fatigue","")), r.get("notes","")],
                [3, 12, 8, 30], [C["dim"],C["text"],fc,C["dim"]])):
                tk.Label(self.log_inner, text=v, bg=bg, fg=fg,
                         font=("Segoe UI",7), width=w, anchor="w",
                         padx=3, pady=2).grid(row=i+1, column=j, sticky="ew", padx=1)
            def mk_del(i=idx):
                return lambda: (self.db.delete_wellness(i),
                                self._refresh_graph(), self._refresh_log(), self._refresh_summary())
            tk.Button(self.log_inner, text="✕", command=mk_del(),
                      bg=bg, fg=C["accent"], relief="flat", borderwidth=0,
                      font=("Segoe UI",7), cursor="hand2"
                      ).grid(row=i+1, column=4, padx=1)


# ─────────────────────────────────────────────────────────────
# LIFTS TAB
# ─────────────────────────────────────────────────────────────

class LiftsTab(tk.Frame):
    def __init__(self, parent, db: TrainDB):
        super().__init__(parent, bg=C["bg"])
        self.db = db
        self._build()

    def _build(self):
        left = tk.Frame(self, bg=C["bg2"], width=260)
        left.pack(side="left", fill="y", padx=(8,0), pady=8)
        left.pack_propagate(False)

        lbl(left, "Strength Tracker", size=11, bold=True, fg=C["accent"],
            bg=C["bg2"]).pack(padx=10, pady=(10,6))

        sf = section(left, "Log a Lift", C["c2"])
        sf.pack(fill="x", padx=6, pady=(4,2))

        self.v_date   = tk.StringVar(value=datetime.now().strftime("%d/%m/%Y"))
        self.v_lift   = tk.StringVar()
        self.v_notes  = tk.StringVar()

        for lab, var, vals, w in [
            ("Date",  self.v_date, None, 14),
            ("Lift",  self.v_lift, ["Bench Press","Squat","Deadlift","Pull-ups",
                                    "Lat Pulldown","OHP","Dip","Row","Core"], 18),
        ]:
            r = tk.Frame(sf, bg=C["bg2"]); r.pack(fill="x", padx=6, pady=3)
            lbl(r, lab+":", size=8, fg=C["dim"], bg=C["bg2"], width=8, anchor="e").pack(side="left")
            if vals:
                cb = combo(r, var, vals, width=w, state="normal")
                cb.pack(side="left", padx=4)
            else:
                entry(r, var, w).pack(side="left", padx=4)

        r = tk.Frame(sf, bg=C["bg2"]); r.pack(fill="x", padx=6, pady=3)
        lbl(r, "Notes:", size=8, fg=C["dim"], bg=C["bg2"], width=8, anchor="e").pack(side="left")
        entry(r, self.v_notes, 18).pack(side="left", padx=4)

        # sets entry table
        lbl(sf, "Sets (Weight kg × Reps):", size=8, fg=C["dim"], bg=C["bg2"]).pack(padx=6, pady=(4,0))
        self.sets_frame = tk.Frame(sf, bg=C["bg2"])
        self.sets_frame.pack(fill="x", padx=6, pady=2)
        self._set_rows = []
        for _ in range(5):
            self._add_set_row()
        btn(sf, "+ Add Set Row", self._add_set_row, color=C["bg3"]).pack(padx=6, pady=2, fill="x")

        self.lift_status = lbl(sf, "", size=8, fg=C["ok"], bg=C["bg2"])
        self.lift_status.pack(padx=6, pady=2)
        btn(sf, "Save Lift", self._save_lift, color=C["accent"]).pack(padx=6, pady=(2,8), fill="x")

        # view
        vf = section(left, "View Lift", C["dim"])
        vf.pack(fill="x", padx=6, pady=4)
        self.v_view_lift = tk.StringVar()
        self.view_lift_cb = combo(vf, self.v_view_lift, [], width=20, state="normal")
        self.view_lift_cb.pack(padx=6, pady=4)
        self.v_metric = tk.StringVar(value="1RM")
        for t, v in [("Est. 1RM","1RM"),("Max Weight","max"),("Total Volume","vol")]:
            tk.Radiobutton(vf, text=t, variable=self.v_metric, value=v,
                           bg=C["bg2"], fg=C["text"], selectcolor=C["bg3"],
                           activebackground=C["bg2"], font=("Segoe UI",8),
                           command=self._refresh_graph).pack(padx=6, anchor="w")
        btn(vf, "Show", self._refresh_graph, color=C["bg3"]).pack(padx=6, pady=(2,8), fill="x")

        # center
        center = tk.Frame(self, bg=C["bg"])
        center.pack(side="left", fill="both", expand=True, padx=8, pady=8)

        self.fig = Figure(figsize=(9, 4.8), facecolor=C["gbg"])
        self.ax  = self.fig.add_subplot(111, facecolor=C["gbg"])
        style_ax(self.ax, self.fig)
        self.cvs = embed_fig(self.fig, center)

        # stats strip
        self.stats_frame = tk.Frame(center, bg=C["bg2"], height=50)
        self.stats_frame.pack(fill="x", pady=(4,0))

        lbl(center, "Recent Lifts", size=9, bold=True, fg=C["dim"]).pack(anchor="w", padx=4, pady=(4,2))
        log_wrap, self.log_inner = scrollable(center)
        log_wrap.pack(fill="both", expand=False)
        log_wrap.configure(height=130)

        self._update_lift_combo()
        self._refresh_graph()
        self._refresh_log()

    def _add_set_row(self):
        r = tk.Frame(self.sets_frame, bg=C["bg2"])
        r.pack(fill="x", pady=1)
        n = len(self._set_rows) + 1
        lbl(r, f"Set {n}:", size=8, fg=C["dim"], bg=C["bg2"], width=6).pack(side="left")
        wv = tk.StringVar(); rv = tk.StringVar()
        entry(r, wv, 6).pack(side="left", padx=(0,2))
        lbl(r, "kg ×", size=8, fg=C["dim"], bg=C["bg2"]).pack(side="left")
        entry(r, rv, 4).pack(side="left", padx=(2,0))
        lbl(r, "reps", size=8, fg=C["dim"], bg=C["bg2"]).pack(side="left", padx=2)
        self._set_rows.append((wv, rv))

    def _save_lift(self):
        d    = self.v_date.get().strip()
        lift = self.v_lift.get().strip()
        if not parse_date(d) or not lift:
            self.lift_status.config(text="Date and lift name required", fg=C["accent"])
            return
        saved = 0
        for i, (wv, rv) in enumerate(self._set_rows, 1):
            w = wv.get().strip(); r = rv.get().strip()
            if w or r:
                wf = try_float(w); rf = try_float(r)
                if wf is None or rf is None:
                    self.lift_status.config(text=f"Invalid set {i}", fg=C["accent"])
                    return
                self.db.add_lift(d, lift, str(i), str(rf), str(wf), self.v_notes.get())
                saved += 1
        if saved == 0:
            self.lift_status.config(text="Enter at least one set", fg=C["accent"])
            return
        self.lift_status.config(text=f"Saved {saved} sets!", fg=C["ok"])
        for wv, rv in self._set_rows:
            wv.set(""); rv.set("")
        self._update_lift_combo()
        self._refresh_graph()
        self._refresh_log()

    def _update_lift_combo(self):
        names = self.db.lift_names()
        self.view_lift_cb.configure(values=names)
        if names and not self.v_view_lift.get():
            self.v_view_lift.set(names[0])

    def _refresh_graph(self):
        self.ax.clear()
        style_ax(self.ax, self.fig)
        lift = self.v_view_lift.get().strip()
        if not lift:
            self.ax.text(0.5, 0.5, "Select a lift to view", transform=self.ax.transAxes,
                         ha="center", va="center", color=C["dim"], fontsize=11)
            self.cvs.draw()
            return
        data = self.db.lift_averages(lift)
        if not data:
            self.ax.text(0.5, 0.5, f"No data for {lift}", transform=self.ax.transAxes,
                         ha="center", va="center", color=C["dim"], fontsize=11)
            self.cvs.draw()
            return

        xs = [d["date"] for d in data]
        metric = self.v_metric.get()
        if metric == "1RM":
            ys    = [d["est_1rm"] for d in data]
            ylabel = "Est. 1RM (kg)"
        elif metric == "max":
            ys    = [d["max_weight"] for d in data]
            ylabel = "Max Weight (kg)"
        else:
            ys = []
            for d in data:
                vol = sum((r["_weight"] or 0) * (r["_reps"] or 0) for r in d["rows"])
                ys.append(vol)
            ylabel = "Total Volume (kg)"

        ys_clean = [y for y in ys if y is not None]
        xs_clean = [x for x, y in zip(xs, ys) if y is not None]

        self.ax.plot(xs_clean, ys_clean, "o-", color=C["c2"], linewidth=2,
                     markersize=7, alpha=0.9, zorder=4, label=metric)
        self.ax.fill_between(xs_clean, ys_clean, alpha=0.08, color=C["c2"])

        if len(xs_clean) >= 3:
            xn = np.array([mdates.date2num(x) for x in xs_clean], dtype=float)
            yn = np.array(ys_clean, dtype=float)
            z  = np.polyfit(xn, yn, 1)
            p  = np.poly1d(z)
            xl = np.linspace(xn.min(), xn.max(), 80)
            self.ax.plot([mdates.num2date(x) for x in xl], p(xl),
                         "--", color=C["c2"], alpha=0.3, linewidth=2, label="trend")

        self.ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b '%y"))
        self.ax.xaxis.set_major_locator(mdates.AutoDateLocator())
        self.fig.autofmt_xdate(rotation=25, ha="right")
        self.ax.set_ylabel(ylabel, color=C["dim"], fontsize=9)
        self.ax.set_title(f"{lift} — {metric}", color=C["text"], fontsize=10, fontweight="bold")
        self.ax.legend(facecolor=C["bg2"], edgecolor=C["border"],
                       labelcolor=C["text"], fontsize=8)
        self.cvs.draw()
        self._refresh_stats(data)

    def _refresh_stats(self, data):
        for w in self.stats_frame.winfo_children():
            w.destroy()
        if not data: return
        one_rms = [d["est_1rm"] for d in data if d["est_1rm"] is not None]
        maxws   = [d["max_weight"] for d in data if d["max_weight"] is not None]
        for lab, val, col in [
            ("Best 1RM",   f"{max(one_rms):.1f} kg"   if one_rms else "—", C["gold"]),
            ("Latest 1RM", f"{one_rms[-1]:.1f} kg"    if one_rms else "—", C["c2"]),
            ("Max Weight", f"{max(maxws):.1f} kg"      if maxws   else "—", C["ok"]),
            ("Sessions",   str(len(data)),                                   C["dim"]),
        ]:
            f = tk.Frame(self.stats_frame, bg=C["bg2"])
            f.pack(side="left", expand=True, padx=8, pady=6)
            tk.Label(f, text=lab, bg=C["bg2"], fg=C["dim"], font=("Segoe UI",7)).pack()
            tk.Label(f, text=val, bg=C["bg2"], fg=col, font=("Segoe UI",11,"bold")).pack()

    def _refresh_log(self):
        for w in self.log_inner.winfo_children():
            w.destroy()
        rows = list(reversed(self.db.lifts[-40:]))
        if not rows:
            lbl(self.log_inner, "No lifts logged", fg=C["dim"], bg=C["bg2"]).pack()
            return
        hdrs  = ["#","Date","Lift","Set","Weight","Reps","1RM est",""]
        widths= [3,  12,   16,    4,    8,       5,     8,        4]
        for j,(h,w) in enumerate(zip(hdrs,widths)):
            tk.Label(self.log_inner, text=h, bg=C["bg3"], fg=C["accent"],
                     font=("Segoe UI",7,"bold"), width=w, anchor="w",
                     padx=3, pady=2).grid(row=0, column=j, sticky="ew", padx=1, pady=1)
        for i, r in enumerate(rows):
            bg = C["bg2"] if i%2==0 else C["bg"]
            idx = len(self.db.lifts) - 1 - i
            w_v = r["_weight"]; rep_v = r["_reps"]
            one_rm = f"{w_v*(1+rep_v/30):.1f}" if w_v and rep_v else "—"
            vals = [str(i+1), r.get("date",""), r.get("lift",""), r.get("set_no",""),
                    f"{w_v}kg" if w_v else "—", str(int(rep_v)) if rep_v else "—", one_rm]
            fgs  = [C["dim"],C["text"],C["c2"],C["dim"],C["ok"],C["dim"],C["gold"]]
            for j,(v,w,fg) in enumerate(zip(vals,widths,fgs)):
                tk.Label(self.log_inner, text=v, bg=bg, fg=fg,
                         font=("Segoe UI",7), width=w, anchor="w",
                         padx=3, pady=2).grid(row=i+1, column=j, sticky="ew", padx=1)
            def mk_del(i=idx):
                return lambda: (self.db.delete_lift(i), self._refresh_graph(), self._refresh_log())
            tk.Button(self.log_inner, text="✕", command=mk_del(),
                      bg=bg, fg=C["accent"], relief="flat", borderwidth=0,
                      font=("Segoe UI",7), cursor="hand2"
                      ).grid(row=i+1, column=7, padx=1)


# ─────────────────────────────────────────────────────────────
# ANALYSIS TAB
# ─────────────────────────────────────────────────────────────

class AnalysisTab(tk.Frame):
    def __init__(self, parent, db: TrainDB):
        super().__init__(parent, bg=C["bg"])
        self.db        = db
        self.race_data = []   # loaded from GraphSwim CSV
        self._build()

    def _build(self):
        # ── left controls ────────────────────────────────────
        left = tk.Frame(self, bg=C["bg2"], width=270)
        left.pack(side="left", fill="y", padx=(8,0), pady=8)
        left.pack_propagate(False)

        lbl(left, "Advanced Analysis", size=11, bold=True, fg=C["accent"],
            bg=C["bg2"]).pack(padx=10, pady=(10,6))

        # load race CSV
        rf = section(left, "Race Data (GraphSwim)", C["gold"])
        rf.pack(fill="x", padx=6, pady=(4,2))
        self.race_lbl = lbl(rf, "No race data loaded", size=8, fg=C["dim"], bg=C["bg2"])
        self.race_lbl.pack(padx=6, pady=4)
        btn(rf, "Load GraphSwim CSV...", self._load_race_csv, color=C["bg3"]).pack(padx=6, pady=(0,8), fill="x")

        # analysis type
        af = section(left, "Analysis Type", C["c3"])
        af.pack(fill="x", padx=6, pady=4)
        self.v_analysis = tk.StringVar(value="fatigue_vs_split")
        analyses = [
            ("fatigue_vs_split",   "Fatigue → Split Time"),
            ("fatigue_vs_race",    "Fatigue → Race PB"),
            ("split_vs_race",      "Training Split → Race PB"),
            ("lift_vs_race",       "Lift Strength → Race PB"),
            ("lift_vs_split",      "Lift Strength → Split Time"),
            ("weekly_load",        "Weekly Training Load"),
            ("form_score",         "Form Score Timeline"),
        ]
        for val, text in analyses:
            tk.Radiobutton(af, text=text, variable=self.v_analysis, value=val,
                           bg=C["bg2"], fg=C["text"], selectcolor=C["bg3"],
                           activebackground=C["bg2"], font=("Segoe UI",8),
                           command=self._run_analysis).pack(padx=6, anchor="w", pady=1)

        # params
        pf = section(left, "Parameters", C["dim"])
        pf.pack(fill="x", padx=6, pady=4)

        self.v_dist   = tk.StringVar(value="15")
        self.v_lift   = tk.StringVar()
        self.v_window = tk.IntVar(value=7)  # days window for correlation matching

        for lab, var, vals, w in [
            ("Training dist", self.v_dist, ["15","20","25","35","all"], 8),
            ("Lift",          self.v_lift, [],                          16),
        ]:
            r = tk.Frame(pf, bg=C["bg2"]); r.pack(fill="x", padx=6, pady=3)
            lbl(r, lab+":", size=8, fg=C["dim"], bg=C["bg2"], width=14, anchor="e").pack(side="left")
            if lab == "Lift":
                self.lift_cb = combo(r, var, vals, width=w)
                self.lift_cb.pack(side="left", padx=4)
            else:
                combo(r, var, vals, width=w).pack(side="left", padx=4)

        r = tk.Frame(pf, bg=C["bg2"]); r.pack(fill="x", padx=6, pady=3)
        lbl(r, "Match window (days):", size=8, fg=C["dim"], bg=C["bg2"], width=18, anchor="e").pack(side="left")
        tk.Spinbox(r, from_=1, to=30, textvariable=self.v_window, width=4,
                   bg=C["bg2"], fg=C["text"], relief="flat",
                   buttonbackground=C["bg3"]).pack(side="left", padx=4)

        btn(pf, "Run Analysis", self._run_analysis, color=C["accent"]).pack(padx=6, pady=(4,8), fill="x")

        # insight box
        lbl(left, "Insights", size=9, bold=True, fg=C["dim"], bg=C["bg2"]).pack(padx=8, pady=(8,2), anchor="w")
        self.insight_txt = tk.Text(left, bg=C["gbg"], fg=C["text"],
                                   font=("Segoe UI",8), relief="flat",
                                   height=10, wrap="word",
                                   state="disabled", padx=6, pady=6)
        self.insight_txt.pack(fill="both", expand=True, padx=6, pady=(0,8))

        # ── right: graph ─────────────────────────────────────
        center = tk.Frame(self, bg=C["bg"])
        center.pack(side="left", fill="both", expand=True, padx=8, pady=8)

        self.fig = Figure(figsize=(9, 5.5), facecolor=C["gbg"])
        self.ax  = self.fig.add_subplot(111, facecolor=C["gbg"])
        style_ax(self.ax, self.fig)
        self.cvs = embed_fig(self.fig, center)

        # correlation badge
        self.badge = tk.Label(center, text="", bg=C["bg2"], fg=C["dim"],
                              font=("Segoe UI",9,"bold"), anchor="center", pady=6)
        self.badge.pack(fill="x")

    def _load_race_csv(self):
        fp = filedialog.askopenfilename(
            title="Load GraphSwim race CSV",
            filetypes=[("CSV","*.csv"),("All","*.*")],
            initialdir=str(APP_DIR/"data"))
        if not fp: return
        rows = []
        with open(fp, "r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                d = parse_date(row.get("Date",""))
                t = try_float(row.get("Time",""))
                if d and t:
                    rows.append({"date": d, "time": t,
                                 "round": row.get("Round",""),
                                 "meet": row.get("Meet","")})
        rows.sort(key=lambda x: x["date"])
        self.race_data = rows
        n = len(rows)
        self.race_lbl.config(text=f"{Path(fp).stem}\n{n} entries loaded", fg=C["ok"])
        self._run_analysis()

    def _set_insight(self, text):
        self.insight_txt.config(state="normal")
        self.insight_txt.delete("1.0", "end")
        self.insight_txt.insert("1.0", text)
        self.insight_txt.config(state="disabled")

    def _run_analysis(self):
        # update lift combo
        names = self.db.lift_names()
        self.lift_cb.configure(values=names)
        if names and not self.v_lift.get():
            self.v_lift.set(names[0])

        analysis = self.v_analysis.get()
        try:
            if analysis == "fatigue_vs_split":
                self._analysis_fatigue_vs_split()
            elif analysis == "fatigue_vs_race":
                self._analysis_fatigue_vs_race()
            elif analysis == "split_vs_race":
                self._analysis_split_vs_race()
            elif analysis == "lift_vs_race":
                self._analysis_lift_vs_race()
            elif analysis == "lift_vs_split":
                self._analysis_lift_vs_split()
            elif analysis == "weekly_load":
                self._analysis_weekly_load()
            elif analysis == "form_score":
                self._analysis_form_score()
        except Exception as ex:
            self._show_empty(f"Error: {ex}")

    def _match(self, target_date, source_rows, window_days=7, key="_fatigue"):
        """Find the nearest matching value within window_days of target_date."""
        best = None
        best_diff = float("inf")
        for r in source_rows:
            d = r.get("_date") or r.get("date")
            if d is None: continue
            diff = abs((target_date - d).days)
            if diff <= window_days and diff < best_diff:
                val = r.get(key)
                if val is not None:
                    best = val
                    best_diff = diff
        return best

    def _show_empty(self, msg="Insufficient data"):
        self.ax.clear()
        style_ax(self.ax, self.fig)
        self.ax.text(0.5, 0.5, msg, transform=self.ax.transAxes,
                     ha="center", va="center", color=C["dim"], fontsize=11)
        self.cvs.draw()
        self.badge.config(text="", bg=C["bg2"])

    # ── individual analyses ───────────────────────────────────

    def _analysis_fatigue_vs_split(self):
        dist_f = try_float(self.v_dist.get())
        avgs   = self.db.session_averages(dist_m=dist_f)
        well   = self.db.wellness_by_date()
        if not avgs or not well:
            self._show_empty("Need training splits AND wellness data")
            return
        xs, ys = [], []
        for a in avgs:
            fat = self._match(a["date"], well, self.v_window.get(), "_fatigue")
            if fat is not None:
                xs.append(fat)
                ys.append(a["avg"])
        if len(xs) < 3:
            self._show_empty("Not enough matching pairs yet\n(log more wellness entries)")
            return
        self._scatter_plot(xs, ys, "Morning Fatigue (1-10)",
                           f"Avg Split Time — {int(dist_f) if dist_f else 'all'}m (s)",
                           "Fatigue vs Split Performance",
                           invert_y=True)
        r = corr(xs, ys)
        txt, col = interpret_r(r)
        self.badge.config(text=f"Correlation: {txt}", fg=col, bg=C["bg2"])
        self._gen_fatigue_split_insight(xs, ys, r)

    def _analysis_fatigue_vs_race(self):
        if not self.race_data:
            self._show_empty("Load race CSV first (GraphSwim export)")
            return
        well = self.db.wellness_by_date()
        if not well:
            self._show_empty("No wellness data logged yet")
            return
        xs, ys, labels = [], [], []
        for race in self.race_data:
            fat = self._match(race["date"], well, self.v_window.get(), "_fatigue")
            if fat is not None:
                xs.append(fat)
                ys.append(race["time"])
                labels.append(race["date"].strftime("%d %b %y"))
        if len(xs) < 3:
            self._show_empty("Not enough matching pairs")
            return
        self._scatter_plot(xs, ys, "Morning Fatigue (1-10)", "Race Time (s)",
                           "Fatigue vs Race Performance", invert_y=True, labels=labels)
        r = corr(xs, ys)
        txt, col = interpret_r(r)
        self.badge.config(text=f"Correlation: {txt}", fg=col, bg=C["bg2"])
        self._set_insight(
            f"Fatigue vs Race Time Analysis\n\n"
            f"Pairs found: {len(xs)}\n"
            f"Correlation: {txt}\n\n"
            + ("Higher fatigue appears linked to slower race times.\n"
               "Consider monitoring fatigue in race week." if r and r > 0.3 else
               "No clear fatigue-race link found yet. Keep logging!"))

    def _analysis_split_vs_race(self):
        if not self.race_data:
            self._show_empty("Load race CSV first")
            return
        dist_f = try_float(self.v_dist.get())
        avgs   = self.db.session_averages(dist_m=dist_f)
        if not avgs:
            self._show_empty("No training split data")
            return
        xs, ys, labels = [], [], []
        for race in self.race_data:
            # find avg split in the 2 weeks before the race
            window_avgs = [a["avg"] for a in avgs
                           if 0 <= (race["date"] - a["date"]).days <= 14]
            if window_avgs:
                xs.append(statistics.mean(window_avgs))
                ys.append(race["time"])
                labels.append(race["date"].strftime("%d %b %y"))
        if len(xs) < 3:
            self._show_empty("Not enough matching pairs\n(need race + split data within 14 days)")
            return
        d_lbl = f"{int(dist_f)}m" if dist_f else "all"
        self._scatter_plot(xs, ys, f"Avg Training Split {d_lbl} (s)", "Race Time (s)",
                           "Training Split → Race Performance", invert_y=True, labels=labels)
        r = corr(xs, ys)
        txt, col = interpret_r(r)
        self.badge.config(text=f"Correlation: {txt}", fg=col, bg=C["bg2"])
        self._set_insight(
            f"Training Split → Race Time\n\n"
            f"Pairs found: {len(xs)}\nCorrelation: {txt}\n\n"
            + ("Strong predictor: when your training splits improve, "
               "race times follow." if r and r > 0.5 else
               "Keep building the dataset for clearer patterns."))

    def _analysis_lift_vs_race(self):
        if not self.race_data:
            self._show_empty("Load race CSV first")
            return
        lift = self.v_lift.get().strip()
        if not lift:
            self._show_empty("Select a lift")
            return
        lift_data = self.db.lift_averages(lift)
        if not lift_data:
            self._show_empty(f"No data for {lift}")
            return
        xs, ys, labels = [], [], []
        for race in self.race_data:
            near = min(lift_data, key=lambda d: abs((race["date"]-d["date"]).days), default=None)
            if near and abs((race["date"]-near["date"]).days) <= 30 and near["est_1rm"]:
                xs.append(near["est_1rm"])
                ys.append(race["time"])
                labels.append(race["date"].strftime("%d %b %y"))
        if len(xs) < 3:
            self._show_empty("Not enough matching pairs")
            return
        self._scatter_plot(xs, ys, f"{lift} Est. 1RM (kg)", "Race Time (s)",
                           f"{lift} Strength → Race Time", invert_y=True, labels=labels)
        r = corr(xs, ys)
        txt, col = interpret_r(r)
        self.badge.config(text=f"Correlation: {txt}", fg=col, bg=C["bg2"])
        self._set_insight(
            f"{lift} → Race Time\n\nPairs: {len(xs)}\nCorrelation: {txt}\n\n"
            + ("Stronger correlates with faster swimming." if r and r < -0.3 else
               "Keep tracking to find your strength-speed link."))

    def _analysis_lift_vs_split(self):
        lift   = self.v_lift.get().strip()
        dist_f = try_float(self.v_dist.get())
        avgs   = self.db.session_averages(dist_m=dist_f)
        lift_d = self.db.lift_averages(lift) if lift else []
        if not avgs or not lift_d:
            self._show_empty("Need both lift and split data")
            return
        xs, ys = [], []
        for a in avgs:
            near = min(lift_d, key=lambda d: abs((a["date"]-d["date"]).days), default=None)
            if near and abs((a["date"]-near["date"]).days) <= 14 and near["est_1rm"]:
                xs.append(near["est_1rm"])
                ys.append(a["avg"])
        if len(xs) < 3:
            self._show_empty("Not enough overlapping data points")
            return
        d_lbl = f"{int(dist_f)}m" if dist_f else "all"
        self._scatter_plot(xs, ys, f"{lift} Est. 1RM (kg)", f"Avg Split {d_lbl} (s)",
                           f"{lift} vs Training Splits", invert_y=True)
        r = corr(xs, ys)
        txt, col = interpret_r(r)
        self.badge.config(text=f"Correlation: {txt}", fg=col, bg=C["bg2"])
        self._set_insight(f"{lift} → Training Splits\n\nPairs: {len(xs)}\nCorrelation: {txt}")

    def _analysis_weekly_load(self):
        """Bar chart: weekly split count + wellness avg."""
        self.ax.clear()
        style_ax(self.ax, self.fig)
        ax2 = self.ax.twinx()
        ax2.set_facecolor(C["gbg"])
        ax2.tick_params(colors=C["dim"], labelsize=8)

        avgs = self.db.session_averages()
        if not avgs:
            self._show_empty("No training data")
            return

        cutoff = date.today() - timedelta(weeks=16)
        by_week = defaultdict(int)
        for a in avgs:
            if a["date"] >= cutoff:
                ws = week_start(a["date"])
                by_week[ws] += a["count"]

        weeks  = sorted(by_week.keys())
        counts = [by_week[w] for w in weeks]

        self.ax.bar(weeks, counts, color=C["c1"], alpha=0.7, width=5, zorder=3, label="Reps logged")

        well = self.db.wellness_by_date()
        well = [r for r in well if r["_date"] and r["_date"] >= cutoff]
        ww = defaultdict(list)
        for r in well:
            ww[week_start(r["_date"])].append(r["_fatigue"])
        wf_weeks = sorted(ww.keys())
        wf_avgs  = [statistics.mean([v for v in ww[w] if v]) for w in wf_weeks]
        if wf_weeks:
            ax2.plot(wf_weeks, wf_avgs, "o-", color=C["accent"],
                     linewidth=2, markersize=5, label="Avg Fatigue", zorder=5)
            ax2.set_ylabel("Avg Fatigue", color=C["accent"], fontsize=8)
            ax2.set_ylim(0, 11)

        self.ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
        self.ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=0))
        self.fig.autofmt_xdate(rotation=30, ha="right")
        self.ax.set_ylabel("Reps Logged", color=C["dim"], fontsize=9)
        self.ax.set_title("Weekly Training Load + Fatigue", color=C["text"],
                          fontsize=10, fontweight="bold")

        lines1, labs1 = self.ax.get_legend_handles_labels()
        lines2, labs2 = ax2.get_legend_handles_labels()
        self.ax.legend(lines1+lines2, labs1+labs2,
                       facecolor=C["bg2"], edgecolor=C["border"],
                       labelcolor=C["text"], fontsize=8)
        self.cvs.draw()
        self.badge.config(text="", bg=C["bg2"])
        self._set_insight(
            "Weekly Training Load\n\n"
            f"Weeks tracked: {len(weeks)}\n"
            f"Total reps: {sum(counts)}\n"
            f"Peak week: {max(counts) if counts else 0} reps\n\n"
            "Watch for spikes in load alongside high fatigue — that's overreach territory.")

    def _analysis_form_score(self):
        """
        Form Score = composite of:
          - Recent split improvement vs 4-week avg (↑ good)
          - Inverse fatigue (low fatigue = good)
          - Lift trend (↑ good)
        Displayed as a timeline.
        """
        self.ax.clear()
        style_ax(self.ax, self.fig)

        cutoff = date.today() - timedelta(weeks=16)
        all_dates = sorted(set(
            list(r["_date"] for r in self.db.sessions if r["_date"] and r["_date"] >= cutoff) +
            list(r["_date"] for r in self.db.wellness if r["_date"] and r["_date"] >= cutoff)
        ))

        if not all_dates:
            self._show_empty("Not enough data for Form Score")
            return

        scores = []
        dates  = []
        well   = self.db.wellness_by_date()
        avgs   = self.db.session_averages()

        for d in all_dates:
            score = 5.0   # neutral baseline
            components = []

            # fatigue component (inverted — low fatigue = high score)
            fat = self._match(d, well, 3, "_fatigue")
            if fat is not None:
                fat_score = 10 - fat   # 1=fresh(9pts), 10=exhausted(0pts) → scale to 0-3
                score += (fat_score - 4.5) * 0.4
                components.append(f"Fatigue: {fat}/10")

            # split trend: compare last 7d avg vs prev 7-21d avg
            recent_avgs = [a["avg"] for a in avgs
                           if 0 <= (d - a["date"]).days <= 7]
            older_avgs  = [a["avg"] for a in avgs
                           if 7 < (d - a["date"]).days <= 21]
            if recent_avgs and older_avgs:
                delta = statistics.mean(older_avgs) - statistics.mean(recent_avgs)  # positive = faster
                score += delta * 2
                components.append(f"Split trend: {delta:+.2f}s")

            scores.append(max(0, min(10, score)))
            dates.append(d)

        if not dates:
            self._show_empty("Not enough data")
            return

        # smooth
        smoothed = []
        for i in range(len(scores)):
            w = scores[max(0,i-2):i+3]
            smoothed.append(statistics.mean(w))

        # colour gradient
        for i in range(len(dates)-1):
            col = C["ok"] if smoothed[i] >= 6 else (C["warn"] if smoothed[i] >= 4 else C["accent"])
            self.ax.fill_between([dates[i],dates[i+1]],
                                 [smoothed[i],smoothed[i+1]], alpha=0.25, color=col)
        self.ax.plot(dates, smoothed, "-", color=C["c1"], linewidth=2.5, zorder=4, label="Form Score")
        self.ax.axhline(7, color=C["ok"],    alpha=0.4, linewidth=1, linestyle="--", label="Peak form")
        self.ax.axhline(4, color=C["accent"],alpha=0.4, linewidth=1, linestyle="--", label="Low form")
        self.ax.set_ylim(0, 10)
        self.ax.set_yticks(range(0,11))
        self.ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
        self.ax.xaxis.set_major_locator(mdates.AutoDateLocator())
        self.fig.autofmt_xdate(rotation=25, ha="right")
        self.ax.set_ylabel("Form Score", color=C["dim"], fontsize=9)
        self.ax.set_title("Form Score Timeline (composite)", color=C["text"],
                          fontsize=10, fontweight="bold")
        self.ax.legend(facecolor=C["bg2"], edgecolor=C["border"],
                       labelcolor=C["text"], fontsize=8)
        self.cvs.draw()
        latest = smoothed[-1] if smoothed else 5
        self.badge.config(
            text=f"Current Form Score: {latest:.1f}/10",
            fg=C["ok"] if latest >= 6 else (C["warn"] if latest >= 4 else C["accent"]),
            bg=C["bg2"])
        self._set_insight(
            f"Form Score Analysis\n\n"
            f"Current score: {latest:.1f}/10\n"
            f"Score combines morning fatigue + split trend.\n\n"
            "≥ 7 : Peak form — good time to race/test.\n"
            "4–7 : Normal training range.\n"
            "< 4 : Consider recovery session.\n\n"
            "Load race data for a richer score that includes race-day sharpness.")

    def _scatter_plot(self, xs, ys, xlabel, ylabel, title, invert_y=False, labels=None):
        self.ax.clear()
        style_ax(self.ax, self.fig)

        colors = [C["ok"] if y == min(ys) else C["c1"] for y in ys]
        self.ax.scatter(xs, ys, c=colors, s=70, alpha=0.85, zorder=4, edgecolors="white",
                        linewidths=0.4)
        if labels:
            for x, y, lab in zip(xs, ys, labels):
                self.ax.annotate(lab, (x, y), textcoords="offset points",
                                 xytext=(4, 4), fontsize=6, color=C["dim"], alpha=0.8)

        # regression line
        if len(xs) >= 3:
            xn = np.array(xs, dtype=float)
            yn = np.array(ys, dtype=float)
            z  = np.polyfit(xn, yn, 1)
            p  = np.poly1d(z)
            xl = np.linspace(xn.min(), xn.max(), 100)
            self.ax.plot(xl, p(xl), "--", color=C["accent"], alpha=0.6, linewidth=2, label="trend")

        self.ax.set_xlabel(xlabel, color=C["dim"], fontsize=9)
        self.ax.set_ylabel(ylabel, color=C["dim"], fontsize=9)
        self.ax.set_title(title, color=C["text"], fontsize=10, fontweight="bold")
        if invert_y:
            self.ax.invert_yaxis()
        self.cvs.draw()

    def _gen_fatigue_split_insight(self, xs, ys, r):
        if r is None:
            self._set_insight("Not enough data for insight yet.")
            return
        pairs = sorted(zip(xs, ys))
        low_fat  = [y for x,y in pairs if x <= 4]
        high_fat = [y for x,y in pairs if x >= 7]
        lines = [
            "Fatigue → Split Time Analysis",
            f"\nPairs found: {len(xs)}",
            f"Correlation: {interpret_r(r)[0]}",
        ]
        if low_fat and high_fat:
            diff = statistics.mean(high_fat) - statistics.mean(low_fat)
            lines += [
                f"\nAvg split when fresh (≤4): {statistics.mean(low_fat):.2f}s",
                f"Avg split when fatigued (≥7): {statistics.mean(high_fat):.2f}s",
                f"Difference: {diff:+.2f}s",
                "",
                ("You swim noticeably slower when fatigued. "
                 "Plan hard training around low-fatigue mornings."
                 if diff > 0.05 else
                 "Your splits are consistent regardless of fatigue — good resilience!"),
            ]
        else:
            lines.append("\nNeed more entries across different fatigue levels.")
        self._set_insight("\n".join(lines))


# ─────────────────────────────────────────────────────────────
# MAIN APP
# ─────────────────────────────────────────────────────────────

class TrainSwimApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("TrainSwim — Personal Training Log")
        self.root.configure(bg=C["bg"])
        self.root.geometry("1380x860")
        self.root.minsize(1000, 660)

        self.db = TrainDB()
        setup_styles()
        self._build()

    def _build(self):
        # top bar
        bar = tk.Frame(self.root, bg=C["bg2"], height=46)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        tk.Label(bar, text="TRAINSWIM", bg=C["bg2"], fg=C["text"],
                 font=("Segoe UI",14,"bold")).pack(side="left", padx=16, pady=8)
        tk.Label(bar, text="Personal Training Log", bg=C["bg2"], fg=C["dim"],
                 font=("Segoe UI",10)).pack(side="left")
        tk.Label(bar, text=datetime.now().strftime("Today: %A %d %b %Y"),
                 bg=C["bg2"], fg=C["dim"],
                 font=("Segoe UI",9)).pack(side="right", padx=16)

        # notebook
        nb = ttk.Notebook(self.root)
        nb.pack(fill="both", expand=True, padx=4, pady=4)

        self.train_tab    = TrainingTab(nb, self.db)
        self.wellness_tab = WellnessTab(nb, self.db)
        self.lifts_tab    = LiftsTab(nb, self.db)
        self.analysis_tab = AnalysisTab(nb, self.db)

        nb.add(self.train_tab,    text="  Training Splits  ")
        nb.add(self.wellness_tab, text="  Morning Wellness  ")
        nb.add(self.lifts_tab,    text="  Lifts  ")
        nb.add(self.analysis_tab, text="  Advanced Analysis  ")


# ─────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────

def main():
    root = tk.Tk()
    TrainSwimApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
