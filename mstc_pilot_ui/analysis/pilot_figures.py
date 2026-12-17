"""Figures for docs/pilot_analysis.md -- aggregate, anonymised (people shown as P1..Pn), so safe for the repo.

    ../.venv/bin/python analysis/pilot_figures.py        # from mstc_pilot_ui/

Same inclusion rule as pilot_report.py: passed the comprehension check and `sum_valid`.
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
from check_firebase import default_url, fetch_submissions, load_tables  # noqa: E402

OUT = HERE.parents[1] / "docs" / "pilot_analysis"
# reference palette (dataviz skill): fixed categorical order, recessive greys
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 12, "axes.titleweight": "bold",
    "axes.titlecolor": INK, "axes.titlelocation": "left", "figure.facecolor": "white", "savefig.bbox": "tight",
})
as01 = lambda s: s.astype(str).str.lower().map({"true": 1.0, "false": 0.0})  # noqa: E731
ts = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))  # noqa: E731


def hbars(ax, labels, values, fmt, color=BLUE, xmax=None):
    y = range(len(labels))[::-1]
    ax.barh(list(y), values, color=color, height=0.6)
    for yi, v in zip(y, values):
        ax.text(v + (xmax or max(values)) * 0.015, yi, fmt(v), va="center", color=INK, fontsize=9)
    ax.set_yticks(list(y), labels)
    ax.set_xlim(0, (xmax or max(values)) * 1.15)
    ax.tick_params(left=False)
    ax.xaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.savefig(OUT / name, dpi=160)
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    parts, trials, jsons = load_tables(fetch_submissions(default_url()))
    parts = parts[parts["_study"] == "pilot_study"]
    valid = parts[(as01(parts["sum_check1_passed"]) == 1) & (as01(parts["sum_valid"]) == 1)].sort_values("started")
    alias = {pid: f"P{i + 1}" for i, pid in enumerate(valid["participant_id"])}
    m = trials[(trials["kind"] == "main") & trials["participant_id"].isin(alias)].copy()
    m["chm"] = as01(m["chose_higher_mstc"])
    m["rt_s"] = pd.to_numeric(m["rt_ms"]) / 1000

    # 1. where the time goes, per person
    phases = [("Instructions + check", "instr_at", "practice_at", BLUE),
              ("Practice", "practice_at", "main_at", AQUA), ("Main task (20 pairs)", "main_at", "main_end", ORANGE),
              ("Debrief", "post_at", "bg_at", YELLOW), ("Background", "bg_at", "end_at", MAGENTA)]
    rows = []
    for pid in alias:
        tm = dict(jsons[pid]["timings"], started=jsons[pid]["meta"]["started"])
        rows.append([(ts(tm[b]) - ts(tm[a])).total_seconds() / 60 for _, a, b, _ in phases])
    df = pd.DataFrame(rows, index=list(alias.values()), columns=[p[0] for p in phases])
    fig, ax = plt.subplots(figsize=(8, 3.4))
    left = pd.Series(0.0, index=df.index)
    for (name, *_, col) in phases:
        ax.barh(df.index[::-1], df[name][::-1], left=left[::-1], color=col, label=name, height=0.6, edgecolor="white", lw=1.5)
        left += df[name]
    for i, (p, tot) in enumerate(left[::-1].items()):
        ax.text(tot + 0.1, i, f"{tot:.1f} min", va="center", fontsize=9, color=INK)
    ax.set_xlabel("minutes")
    ax.set_title("Where the time goes: the task itself is only ~2 of ~7 minutes")
    ax.legend(ncol=3, fontsize=8, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.22))
    ax.tick_params(left=False)
    save(fig, "time_per_phase.png")
    df.round(2).to_csv(OUT / "time_per_phase.csv")

    # 2. speed over the task
    m["block"] = pd.cut(m["main_index"], [0, 5, 10, 15, 20], labels=["1-5", "6-10", "11-15", "16-20"])
    blk = m.groupby("block", observed=True)["rt_s"].median()
    fig, ax = plt.subplots(figsize=(6.5, 3))
    for pid, g in m.groupby("participant_id"):
        ax.plot(g.groupby("block", observed=True)["rt_s"].median().values, color="#c8c8c8", lw=1)
    ax.plot(blk.values, color=BLUE, lw=2.5, marker="o", ms=8, label="median of everyone")
    for i, v in enumerate(blk.values):
        ax.text(i, v + 0.35, f"{v:.1f}s", ha="center", fontsize=9, color=INK)
    ax.set_xticks(range(len(blk)), blk.index)
    ax.set(xlabel="pair number", ylabel="seconds per pair", ylim=(0, None))
    ax.yaxis.grid(True, color=GRID)
    ax.set_title("People get faster, without getting sloppier")
    ax.legend([ax.lines[0], ax.lines[-1]], ["each person", "median of everyone"], frameon=False, fontsize=8, loc="lower left")
    save(fig, "speed_over_task.png")

    # 3. debrief: cues
    cues = valid["post_cues"].dropna().str.split(";").explode().value_counts()
    fig, ax = plt.subplots(figsize=(7, 2.8))
    hbars(ax, list(cues.index), list(cues.values), lambda v: f"{v} of {len(valid)}", xmax=len(valid))
    ax.set_title("What made a heatmap 'readable'? (pick all that apply)")
    save(fig, "debrief_cues.png")

    # 4. debrief: length, fatigue, difficulty
    qs = [("Session length", "post_length_rating", ["Too short", "About right", "A bit long", "Much too long"]),
          ("Felt tired...", "post_fatigue_onset", ["I didn't", "In the first third", "In the middle third", "In the last third"]),
          ("Difficulty (1 = very easy)", "post_difficulty", ["1", "2", "3", "4", "5"])]
    fig, axes = plt.subplots(1, 3, figsize=(11, 2.6))
    for ax, (title, col, opts) in zip(axes, qs):
        vals = valid[col].astype(str).str.replace(r"\.0$", "", regex=True).value_counts().reindex(opts).fillna(0).astype(int)
        hbars(ax, opts, list(vals.values), lambda v: str(v), xmax=len(valid))
        ax.set_xticks([])
        ax.spines["bottom"].set_visible(False)
        ax.set_title(title, fontsize=11)
    fig.tight_layout()
    save(fig, "debrief_ratings.png")

    # 5. methods
    long = pd.concat([m[["method_left", "mstc_left"]].set_axis(["method", "mstc"], axis=1),
                      m[["method_right", "mstc_right"]].set_axis(["method", "mstc"], axis=1)])
    shown = long["method"].value_counts()
    win = (m["chosen_method"].value_counts().reindex(shown.index).fillna(0) / shown).sort_values(ascending=False)
    mstc = long.groupby("method")["mstc"].mean()
    nice = {"lrp_epsilonplus": "LRP-ε+", "lrp_epsilon": "LRP-ε", "lime": "LIME", "integrated_gradients": "Integrated Gradients", "gradcam": "Grad-CAM"}
    fig, ax = plt.subplots(figsize=(7, 2.8))
    hbars(ax, [f"{nice.get(k, k)}  (MST-C {mstc[k]:.0f})" for k in win.index], list(win.values * 100), lambda v: f"{v:.0f}%", xmax=100)
    ax.axvline(50, color=INK2, lw=1, ls="--")
    ax.text(51, 0, "chance", color=INK2, fontsize=8, va="center")
    ax.set_xlabel("% of times picked when shown")
    ax.set_title("Which method wins? Not the one MST-C likes best")
    save(fig, "method_wins.png")

    # 6. agreement with MST-C
    h2 = m.groupby("bin")["chm"].agg(["mean", "size"]).reindex(["small", "medium", "large"])
    fig, ax = plt.subplots(figsize=(5.5, 2.8))
    ax.bar(h2.index, h2["mean"] * 100, color=BLUE, width=0.55)
    for i, (r, n) in enumerate(zip(h2["mean"], h2["size"])):
        ax.text(i, r * 100 + 2, f"{r * 100:.0f}%", ha="center", fontsize=9, color=INK)
    ax.axhline(50, color=INK2, lw=1, ls="--")
    ax.set(ylim=(0, 100), xlabel="how different the two MST-C scores were", ylabel="% picked higher MST-C")
    ax.set_title("Agreement with MST-C stays at chance")
    save(fig, "mstc_agreement.png")

    print(f"wrote figures to {OUT}")
    print(df.round(1).to_string())
    print(df.median().round(2))


if __name__ == "__main__":
    main()
