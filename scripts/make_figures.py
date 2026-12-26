#!/usr/bin/env python3
"""Figures from summary.json only. Axes capped at 100%."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "paper" / "figs"
FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.size": 9, "axes.titlesize": 10})


def main():
    s = json.loads((ROOT / "summary.json").read_text())
    repos = ["k8s", "prod"]
    labels = ["k8s\n(community-operators)", "prod\n(community-operators-prod)"]

    # 1. Decomposition stacked bars (shares of eligible)
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    classes = [("AB", "A∩B"), ("A", "A only"), ("B", "B only"), ("clean", "clean")]
    colors = {"AB": "#b2182b", "A": "#ef8a62", "B": "#67a9cf", "clean": "#1a9850"}
    bottoms = [0.0, 0.0]
    for cls, lab in classes:
        vals = [s[r]["class_shares"][cls]["pct"] for r in repos]
        bars = ax.bar(labels, vals, bottom=bottoms, label=lab, color=colors[cls],
                      edgecolor="white")
        for i, (v, b) in enumerate(zip(vals, bottoms)):
            if v >= 9:
                ax.text(i, b + v / 2, f"{s[repos[i]]['classes'][cls]}\n{v:.1f}%",
                        ha="center", va="center", fontsize=8, color="white")
        bottoms = [b + v for b, v in zip(bottoms, vals)]
    ax.set_ylim(0, 100)
    ax.set_ylabel("share of eligible operators (%)")
    ax.set_title("Airgap-readiness decomposition (census, latest CSV per operator)")
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.14), frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "fig_decomposition.pdf")
    fig.savefig(FIG / "fig_decomposition.png", dpi=200)
    plt.close(fig)

    # 2. Headline with intervals + LOO range
    fig, ax = plt.subplots(figsize=(5.6, 3.2))
    y = range(len(repos))
    for i, r in enumerate(repos):
        h = s[r]["headline_airgap_not_ready"]["pct"]
        w = s[r]["wilson95_superpopulation"]
        b = s[r]["provider_cluster_bootstrap95"]
        loo = s[r]["leave_one_provider_out"]["range_pct"]
        ax.errorbar(h, i + 0.22, xerr=[[h - w["lo_pct"]], [w["hi_pct"] - h]],
                    fmt="o", color="#333333", capsize=3, label="Wilson 95% (superpop.)" if i == 0 else None)
        ax.errorbar(h, i, xerr=[[h - b["lo_pct"]], [b["hi_pct"] - h]],
                    fmt="s", color="#2166ac", capsize=3, label="provider-cluster bootstrap 95%" if i == 0 else None)
        ax.plot(loo, [i - 0.22, i - 0.22], color="#b2182b", lw=3, solid_capstyle="butt",
                label="leave-one-provider-out range" if i == 0 else None)
        ax.text(h, i + 0.45, f"{s[r]['headline_airgap_not_ready']['k']}/"
                f"{s[r]['headline_airgap_not_ready']['n']} = {h}%",
                ha="center", fontsize=8)
    ax.set_ylim(-0.75, 1.85)
    ax.set_yticks(list(y))
    ax.set_yticklabels(["k8s", "prod"])
    ax.set_xlim(0, 100)
    ax.set_xlabel("airgap_not_ready share of eligible (%)")
    ax.set_title("Headline rates, intervals and provider influence")
    ax.legend(loc="lower left", fontsize=7.5, frameon=False)
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "fig_intervals.pdf")
    fig.savefig(FIG / "fig_intervals.png", dpi=200)
    plt.close(fig)

    # 3. Activity subgroups
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    groups = [("active_2025_2026", "active\n2025–2026"),
              ("older_pre_2025", "older\npre-2025"),
              ("missing_or_unparseable", "createdAt\nmissing")]
    x = range(len(groups))
    width = 0.36
    for j, r in enumerate(repos):
        vals, ns = [], []
        for key, _ in groups:
            sub = s[r]["activity_subgroups_unweighted"][key]
            vals.append(sub["pct"] if sub["pct"] is not None else 0)
            ns.append(f"{sub['k']}/{sub['n']}")
        bars = ax.bar([i + (j - 0.5) * width for i in x], vals, width=width,
                      label=r, color=["#2166ac", "#b2182b"][j])
        for bar, v, lab in zip(bars, vals, ns):
            ax.text(bar.get_x() + bar.get_width() / 2, v + 1.5, lab,
                    ha="center", fontsize=7.5)
    ax.set_xticks(list(x))
    ax.set_xticklabels([g[1] for g in groups])
    ax.set_ylim(0, 100)
    ax.set_ylabel("airgap_not_ready (%)")
    ax.set_title("Not-ready share by createdAt subgroup (unweighted)")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2)
    fig.tight_layout()
    fig.savefig(FIG / "fig_activity.pdf")
    fig.savefig(FIG / "fig_activity.png", dpi=200)
    plt.close(fig)
    print("figures ->", FIG)


if __name__ == "__main__":
    main()
