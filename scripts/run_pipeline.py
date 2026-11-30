"""Rebuild every number used by the app, slides and documents:  python scripts/run_pipeline.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import joblib
import numpy as np
import pandas as pd

from fuelswitch import business, config as C, fairness, models, verify
from fuelswitch.data import generator_owners, load_survey
from fuelswitch.portfolio import affordability_table, assess_all, headline_facts, share


def main():
    C.PROCESSED.mkdir(parents=True, exist_ok=True)
    C.MODELS.mkdir(exist_ok=True)
    survey = load_survey()
    owners = generator_owners(survey)
    base = assess_all(owners)
    passed = base.decision == "Pre-qualified"
    model, oof, screen = models.train(owners, passed)
    base["screen_score"] = oof
    base.to_csv(C.PROCESSED / "assessments.csv", index=False)
    joblib.dump(model, C.MODELS / "screen.joblib")

    table = affordability_table(owners)
    table.to_csv(C.PROCESSED / "affordability.csv", index=False)
    loans = base[passed].copy()
    sim = verify.check(verify.simulate(loans))
    sim.to_csv(C.PROCESSED / "follow_up_simulated.csv", index=False)
    rules = verify.evaluate(sim)
    rules.to_csv(C.PROCESSED / "alert_rules.csv", index=False)
    stress = verify.stress(loans)
    stress.to_csv(C.PROCESSED / "stress_tests.csv", index=False)

    expected = float(loans.litres_saved.sum() * 12)
    delivered = float(sim.true_litres_saved.sum())
    amount, months = float(loans.loan.mean()), int(round(loans.months.mean()))
    economics = [{"monitoring": m, "default": d,
                  "net": business.net_per_loan(amount, months, m, d)}
                 for m in (500, 1000, 2000, 5000) for d in (0.08, 0.15)]
    pd.DataFrame(economics).to_csv(C.PROCESSED / "unit_economics.csv", index=False)

    def pass_share(**kw):
        a = assess_all(owners, **kw)
        return share(a, a.decision == "Pre-qualified")

    machine = base.machinery
    # Sensitivity: another seller quotes N2.05m to N3.95m for 1.5-2.5 kVA with a 5 kWh battery.
    from fuelswitch.data import load_kits
    dear = load_kits()
    dear.loc[dear.kit == "Micro", ["price_ngn"]] = 2_050_000
    metrics = {
        "facts": headline_facts(survey),
        "owners": int(len(base)),
        "pre_qualified": int(passed.sum()),
        "pre_qualified_weighted": share(base, passed),
        "kits": {k: int(v) for k, v in loans.kit.value_counts().items()},
        "pass_machinery": share(base[machine], passed[machine]),
        "pass_other": share(base[~machine], passed[~machine]),
        "litres_machinery": float(np.average(base[machine].litres_2021, weights=base[machine].natweight)),
        "litres_other": float(np.average(base[~machine].litres_2021, weights=base[~machine].natweight)),
        "pass_low_kit_price": pass_share(price_factor=C.KIT_PRICE_LOW),
        "pass_high_kit_price": pass_share(price_factor=C.KIT_PRICE_HIGH),
        "pass_dear_small_kit": pass_share(kits=dear),
        "survey_price_mean": float(owners.survey_price.mean()),
        "screen": screen,
        "fairness": {"score_only": fairness.audit(base, False), "balanced": fairness.audit(base, True)},
        "impact": {
            "expected_litres": expected, "delivered_litres": delivered,
            "expected_tco2": expected * C.CO2_KG_PER_LITRE / 1000,
            "delivered_tco2": delivered * C.CO2_KG_PER_LITRE / 1000,
            "expected_naira": expected * C.PETROL_TODAY, "delivered_naira": delivered * C.PETROL_TODAY,
            "total_lending": float(loans.loan.sum()), "average_loan": amount, "average_months": months,
        },
        "break_even_monitoring_8pct": business.break_even_monitoring(amount, months, 0.08),
    }
    (C.PROCESSED / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))
    print((table.set_index("fuel_share") * 100).round(0))
    print(rules.round(3).to_string(index=False))
    print(stress.round(3).to_string(index=False))
    print(pd.DataFrame(economics).round(0).to_string(index=False))


if __name__ == "__main__":
    main()
