"""A first fairness check on outreach. Gender is used to AUDIT the list, never to score anyone."""
import numpy as np

GENDER = {0: "Men", 1: "Women"}


def outreach_list(frame, share=1 / 3, balanced=True):
    """Businesses to visit first. Balanced: the same share of women- and men-owned businesses."""
    ranked = frame.sort_values("screen_score", ascending=False, kind="stable")
    if not balanced:
        return ranked.head(int(len(ranked) * share))
    parts = ranked.q213_1.map(GENDER).fillna("Other")
    rank_in_group = ranked.groupby(parts).cumcount() + 1
    size = parts.map(parts.value_counts())
    return ranked[rank_in_group <= np.floor(size * share + 0.5)]


def audit(frame, balanced):
    chosen = set(outreach_list(frame, balanced=balanced).entid)
    picked = frame.entid.isin(chosen)
    passed = frame.decision == "Pre-qualified"
    out = {"list_size": int(picked.sum()), "list_pass_rate": float(passed[picked].mean())}
    for code, name in GENDER.items():
        group = frame.q213_1 == code
        out[name] = {
            "businesses": int(group.sum()),
            "pass_rate": float(np.average(passed[group], weights=frame.natweight[group])),
            "visited": float(picked[group].mean()),
            "passers_reached": float(picked[group & passed].mean()),
        }
    return out
