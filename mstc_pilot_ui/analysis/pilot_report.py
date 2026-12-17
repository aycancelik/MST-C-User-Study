"""Pilot results report, pulled live from Firebase -- tests the study plan's hypotheses on what we have.

    ../.venv/bin/python analysis/pilot_report.py                 # from mstc_pilot_ui/
    ../.venv/bin/python analysis/pilot_report.py --study pilot_study --out ../outputs/pilot_analysis

Inclusion: finished the task, passed the start comprehension check, and summary `sum_valid`
(fewer than `failThreshold` failed hidden attention checks). Practice trials are dropped.

Hypotheses (docs/context/mst_c_user_study_plan_overview.md), with pilot-sized caveats:
  H1  people pick the higher-MST-C heatmap more often than chance      -> binomial test vs 0.5
  H2  agreement rises with |dMSTC|                                     -> agreement per bin
  H3  method rank from people ~ method rank by MST-C (tau >= 0.7)      -> Kendall tau over 5 methods
  H5  do people share MST-C's preference for coarse blobs (Grad-CAM)?  -> Grad-CAM win rate
The binomial tests treat trials as independent, which overstates certainty with 6 people x 20
trials; the main study's mixed-effects model (participant + pair random effects) fixes that.

Writes tables + figures to --out. The output holds participant-level data (demographics, free
text): keep it OUT of the public repo.
"""
from __future__ import annotations

import argparse
import itertools
import math
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
from check_firebase import default_url, fetch_submissions, load_tables  # noqa: E402

TRUE = {"true": 1.0, "false": 0.0}


def as01(s: pd.Series) -> pd.Series:
    return s.astype(str).str.lower().map(TRUE)


def binom_two_sided(k: int, n: int) -> float:
    """Exact two-sided binomial test vs p = 0.5 (no scipy needed)."""
    probs = [math.comb(n, i) / 2**n for i in range(n + 1)]
    return min(1.0, sum(p for p in probs if p <= probs[k] + 1e-12))


def kendall_tau(a: dict, b: dict) -> float:
    keys = sorted(set(a) & set(b))
    c = d = 0
    for x, y in itertools.combinations(keys, 2):
        s = (a[x] - a[y]) * (b[x] - b[y])
        c += s > 0
        d += s < 0
    return (c - d) / max(1, c + d)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=None, help="Firebase submissions URL (default: from config.js)")
    ap.add_argument("--study", default="pilot_study", help="study tag to keep ('' = all)")
    ap.add_argument("--out", type=Path, default=HERE.parents[1] / "outputs" / "pilot_analysis")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    parts, trials, _ = load_tables(fetch_submissions(args.url or default_url()))
    if args.study:
        parts = parts[parts["_study"] == args.study]
        trials = trials[trials["study"] == args.study]
    parts = parts[as01(parts["sum_simulated"]) != 1.0]

    # ---- inclusion ----
    screened = parts[as01(parts["sum_check1_passed"]) != 1.0]
    failed_att = parts[(as01(parts["sum_check1_passed"]) == 1.0) & (as01(parts["sum_valid"]) != 1.0)]
    valid = parts[(as01(parts["sum_check1_passed"]) == 1.0) & (as01(parts["sum_valid"]) == 1.0)]
    ids = set(valid["participant_id"])
    m = trials[(trials["kind"] == "main") & trials["participant_id"].isin(ids)].copy()
    m["chm"] = as01(m["chose_higher_mstc"])
    m["pair"] = m[["method_a", "method_b"]].apply(lambda r: " vs ".join(sorted(r)), axis=1)
    lines = [f"sessions: {len(parts)} | screened out at comprehension check: {len(screened)} | "
             f"failed attention checks: {len(failed_att)} | analysed: {len(ids)} people, {len(m)} main trials"]

    # ---- H1 ----
    k, n = int(m["chm"].sum()), int(m["chm"].count())
    lines.append(f"\nH1  chose higher-MST-C: {k}/{n} = {k / n:.2f}  (binomial p = {binom_two_sided(k, n):.3f}; 0.5 = chance)")
    per_person = m.groupby("participant_id")["chm"].mean()
    lines.append(f"    per person: {', '.join(f'{v:.2f}' for v in sorted(per_person))}  ({(per_person > 0.5).sum()}/{len(per_person)} above 0.5)")

    # ---- H2 ----
    h2 = m.groupby("bin")["chm"].agg(rate="mean", n="size").reindex(["small", "medium", "large"])
    h2.round(3).to_csv(args.out / "h2_agreement_by_bin.csv")
    lines.append("\nH2  agreement by |dMSTC| bin:\n" + h2.round(2).to_string())

    # ---- methods: human win rate vs mean MST-C (H3, H5) ----
    long = pd.concat([
        m[["method_left", "mstc_left"]].set_axis(["method", "mstc"], axis=1),
        m[["method_right", "mstc_right"]].set_axis(["method", "mstc"], axis=1)])
    shown = long["method"].value_counts()
    won = m["chosen_method"].value_counts().reindex(shown.index).fillna(0)
    meth = pd.DataFrame({"shown": shown, "won": won.astype(int), "win_rate": won / shown,
                         "mean_mstc": long.groupby("method")["mstc"].mean()})
    meth["p_vs_0.5"] = [binom_two_sided(int(r.won), int(r.shown)) for r in meth.itertuples()]
    for mod, g in m.groupby("model"):
        s = pd.concat([g["method_left"], g["method_right"]]).value_counts()
        meth[f"win_{mod}"] = g["chosen_method"].value_counts().reindex(s.index).fillna(0) / s
    meth = meth.sort_values("win_rate", ascending=False)
    meth.round(3).to_csv(args.out / "methods.csv")
    tau = kendall_tau(meth["win_rate"].to_dict(), meth["mean_mstc"].to_dict())
    lines.append("\nmethods (win rate = share of appearances where it was picked):\n"
                 + meth[["shown", "won", "win_rate", "mean_mstc", "p_vs_0.5"]].round(3).to_string())
    lines.append(f"\nH3  Kendall tau(human win rate, mean MST-C) over {len(meth)} methods = {tau:+.2f}  (plan target >= +0.7)")
    if "gradcam" in meth.index:
        g = meth.loc["gradcam"]
        lines.append(f"H5  Grad-CAM (blob-like, highest mean MST-C) won {int(g.won)}/{int(g.shown)} = {g.win_rate:.2f}")

    # ---- head to head + by model ----
    m["loser"] = m.apply(lambda r: r.method_right if r.chosen_method == r.method_left else r.method_left, axis=1)
    pd.crosstab(m["chosen_method"], m["loser"]).to_csv(args.out / "head_to_head_wins.csv")
    pairs = m.groupby("pair")["chm"].agg(chose_higher_mstc="mean", n="size")
    pairs.round(3).to_csv(args.out / "pairs.csv")
    by_model = m.groupby("model")["chm"].agg(rate="mean", n="size")
    lines.append("\nchose higher-MST-C by model:\n" + by_model.round(2).to_string())

    # ---- data quality ----
    m["rt_ms"] = pd.to_numeric(m["rt_ms"], errors="coerce")
    thirds = m.groupby(pd.cut(m["main_index"], [0, 7, 14, 20], labels=["1-7", "8-14", "15-20"]), observed=True)["rt_ms"].median()
    lines.append(f"\nquality: left-choice rate {(m['chosen_side'] == 'L').mean():.2f}, median RT {m['rt_ms'].median() / 1000:.1f}s, "
                 f"median RT by trial thirds {', '.join(f'{v / 1000:.1f}s' for v in thirds)}, "
                 f"median session {valid['sum_duration_total_s'].median() / 60:.1f} min")

    # ---- participant table + free text (private) ----
    pcols = ["participant_id", "bg_age", "bg_gender", "bg_occupation", "bg_education", "bg_colour_vision", "post_cues",
             "post_fatigue_onset", "post_length_rating", "post_difficulty", "post_strategy", "post_comments",
             "sum_attention_passed", "sum_check1_attempts", "sum_duration_total_s"]
    valid.reindex(columns=pcols).assign(chose_higher_mstc=valid["participant_id"].map(per_person)) \
        .to_csv(args.out / "participants.csv", index=False)
    cues = valid["post_cues"].dropna().str.split(";").explode().value_counts()
    lines.append(f"\ndebrief cues ({len(valid)} people, multi-select):\n" + cues.to_string())

    # ---- figures ----
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
        ax[0].scatter(meth["mean_mstc"], meth["win_rate"], s=60)
        for name, r in meth.iterrows():
            ax[0].annotate(name, (r.mean_mstc, r.win_rate), textcoords="offset points", xytext=(6, 4), fontsize=8)
        ax[0].axhline(0.5, color="grey", lw=0.6, ls="--")
        ax[0].set(xlabel="mean MST-C of the method's heatmaps", ylabel="human win rate",
                  title=f"Methods: Kendall tau = {tau:+.2f}", ylim=(0, 1))
        ax[1].bar(h2.index, h2["rate"])
        for i, (rate, nn) in enumerate(zip(h2["rate"], h2["n"])):
            ax[1].text(i, rate + 0.02, f"n={nn}", ha="center", fontsize=8)
        ax[1].axhline(0.5, color="grey", lw=0.6, ls="--")
        ax[1].set(xlabel="|dMSTC| bin", ylabel="share choosing higher-MST-C", title="Agreement with MST-C", ylim=(0, 1))
        fig.suptitle(f"MST-C pilot (n = {len(ids)} people, {n} trials)")
        fig.tight_layout()
        fig.savefig(args.out / "pilot_results.png", dpi=150)
    except ImportError:
        lines.append("\n(matplotlib not installed, skipped the figure)")

    report = "\n".join(lines)
    (args.out / "summary.txt").write_text(report + "\n")
    print(report)
    print(f"\nwrote {args.out}  (participant-level data: do not commit)")


if __name__ == "__main__":
    main()
