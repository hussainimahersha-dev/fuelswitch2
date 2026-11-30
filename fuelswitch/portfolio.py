"""Apply the lending rule to every surveyed generator owner, with scenarios."""
import numpy as np
import pandas as pd

from . import config as C
from .data import generator_owners, load_kits
from .engine import assess


def assess_all(owners=None, fuel_share=C.BASE_FUEL_SHARE, price_factor=1.0, kits=None, **kw):
    g = generator_owners() if owners is None else owners
    kits = load_kits(price_factor) if kits is None else kits
    rows = [assess(r.litres_2021 * fuel_share, r.solar_yield, kits, r.machinery, **kw)
            for r in g.itertuples()]
    return pd.concat([g.reset_index(drop=True), pd.DataFrame(rows)], axis=1)


def share(frame, mask):
    return float(np.average(mask.astype(float), weights=frame.natweight))


def affordability_table(owners=None):
    g = generator_owners() if owners is None else owners
    rows = []
    for fuel in C.FUEL_SCENARIOS:
        a = assess_all(g, fuel_share=fuel)
        row = {"fuel_share": fuel}
        for t in C.TENORS:
            row[f"within_{t}"] = share(a, (a.decision == "Pre-qualified") & (a.months <= t))
        rows.append(row)
    return pd.DataFrame(rows)


def headline_facts(survey):
    s = survey
    w = s.natweight
    owners = s[(s.q305_2 == 1) & s.q305_7.isin([1, 2, 3, 4])]
    return {
        "businesses": int(len(s)),
        "use_generator": float(np.average(s.q301__5 == 1, weights=w)),
        "owners_cost_unaffordable": float(
            np.average(owners.q305_7.isin([1, 2]), weights=owners.natweight)),
        "ever_borrowed_equipment": float(np.average(s.q406 == 1, weights=w)),
        "say_cannot_get_loan": float(np.average(s.q216__13 == 1, weights=w)),
    }
