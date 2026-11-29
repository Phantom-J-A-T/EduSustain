"""Illustrative budget allocation under a per-country cap (water-filling / capped proportional allocation).

Each eligible country gets a need weight:
    score-only:        w_i = score_i
    need x scale:      w_i = score_i * out_of_school_children_i      (reach-adjusted)
Budget is split proportionally to w_i, but no country may receive more than `cap_share` of the total;
any excess is redistributed among the uncapped countries until the budget is exhausted.

This is a decision-support illustration, not a costed plan: it says nothing about absorption capacity,
unit costs or existing donor flows.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def allocate(df: pd.DataFrame, budget: float, top_n: int, method: str, cap_share: float) -> pd.DataFrame:
    d = df.dropna(subset=["score"]).nlargest(top_n, "score").copy()
    if method == "need_x_scale":
        d = d.dropna(subset=["oos_count"])
        d["weight"] = d["score"] * d["oos_count"]
    else:
        d["weight"] = d["score"]
    d = d[d["weight"] > 0]
    if d.empty:
        return d

    cap = max(cap_share, 1 / len(d)) * budget   # cap can't be below an equal split, or budget can't be spent
    alloc = pd.Series(0.0, index=d.index)
    remaining, active = budget, set(d.index)
    while remaining > 1e-9 and active:
        w = d.loc[list(active), "weight"]
        proposal = w / w.sum() * remaining
        room = cap - alloc[proposal.index]
        give = np.minimum(proposal, room)
        alloc[give.index] += give
        remaining -= give.sum()
        active = {i for i in active if cap - alloc[i] > 1e-9}
        if (proposal <= room).all():
            break

    d["allocation_musd"] = alloc.round(2)
    d["share_pct"] = (alloc / budget * 100).round(1)
    d["capped"] = alloc >= cap - 1e-6
    return d.sort_values("allocation_musd", ascending=False)
