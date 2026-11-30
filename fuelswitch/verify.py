"""Post-loan checking. The follow-up months are SIMULATED: no post-installation data exists."""
import numpy as np
import pandas as pd

from . import config as C

SCENARIOS = {"Delivering": 0.55, "System fault": 0.15,
             "Fault hidden by cash buying": 0.15, "Business growth": 0.15}
ELASTICITY = 0.5   # how fuel need moves with sales
ACTIONS = {
    "On track": "No action.",
    "Watch": "Savings cover the repayment with a thin cushion. Check again next month.",
    "Shortfall": "Send a technician. If the fault persists, discuss restructuring.",
    "Investigate": "Meter is silent and spending suggests a shortfall. Reconnect it and ask for receipts.",
    "Low confidence": "Spending looks fine but the meter is silent. Reconnect the inverter.",
}


def simulate(loans, months=12, noise=0.05, bias=1.0, seed=C.SEED):
    """One row per business per month for pre-qualified loans."""
    rng = np.random.default_rng(seed)
    rows = []
    names, probs = list(SCENARIOS), list(SCENARIOS.values())
    for b in loans.itertuples():
        scenario = rng.choice(names, p=probs)
        start = int(rng.integers(2, 8))
        level = rng.uniform(0.1, 0.6)
        growth = rng.uniform(0.3, 0.8)
        has_meter = rng.random() < 0.85
        price = C.PETROL_TODAY
        for m in range(1, months + 1):
            faulty = scenario in ("System fault", "Fault hidden by cash buying") and m >= start
            grown = scenario == "Business growth" and m >= start
            sales = (1 + (growth if grown else 0)) * rng.lognormal(0, 0.08)
            delivery = min(rng.normal(1.0, 0.06), 1.1) * (level if faulty else 1.0)
            solar = b.litres_saved * delivery
            need = b.litres * sales ** ELASTICITY
            bought = max(need - solar, 0)
            spend = bought * price * rng.normal(1, 0.08)
            if faulty and scenario == "Fault hidden by cash buying":
                spend *= (1 - 0.92) + 0.92 * 0.15      # most fuel bought in cash, little declared
            error = rng.normal(1, noise) * bias        # drawn every month to keep runs comparable
            connected = has_meter and rng.random() >= 0.05
            meter_kwh = max(solar / C.LITRES_PER_KWH * error, 0) if connected else np.nan
            rows.append({
                "entid": b.entid, "state": b.state, "business": b.business, "kit": b.kit,
                "month": m, "scenario": scenario, "baseline_litres": b.litres,
                "expected_litres": b.litres_saved, "true_litres_saved": solar,
                "sales_ratio": sales, "declared_spend": spend, "meter_kwh": meter_kwh,
                "repayment": b.repayment,
            })
    return pd.DataFrame(rows)


def check(sim):
    """Estimate monthly savings two ways and give each business a status."""
    d = sim.sort_values(["entid", "month"]).copy()
    price = C.PETROL_TODAY
    adjusted = d.baseline_litres * d.sales_ratio.clip(0.3, 3) ** ELASTICITY
    d["spend_saving"] = adjusted * price - d.declared_spend
    d["meter_saving"] = d.meter_kwh * C.LITRES_PER_KWH * price
    d["true_saving"] = d.true_litres_saved * price
    for col in ["spend_saving", "meter_saving", "true_saving"]:
        d[col + "_3m"] = d.groupby("entid")[col].transform(
            lambda s: s.rolling(3, min_periods=1).mean())
    d.loc[d.meter_kwh.isna(), "meter_saving_3m"] = np.nan   # silent this month
    no_meter = d.meter_saving_3m.isna()
    spend_ok = d.spend_saving_3m >= d.repayment
    d["status"] = np.select(
        [no_meter & spend_ok, no_meter & ~spend_ok,
         d.meter_saving_3m >= d.repayment * C.SAFETY_MARGIN, d.meter_saving_3m >= d.repayment],
        ["Low confidence", "Investigate", "On track", "Watch"], default="Shortfall")
    d["evidence_conflict"] = ~no_meter & (spend_ok != (d.meter_saving_3m >= d.repayment))
    d["true_shortfall"] = d.true_saving_3m < d.repayment
    d["action"] = d.status.map(ACTIONS)
    return d


def evaluate(d):
    """Compare three alert rules against the simulated truth, from month 3 onwards."""
    e = d[d.month >= 3]
    spend_alert = e.spend_saving_3m < e.repayment
    meter_first = e.status.isin(["Shortfall", "Investigate"])
    rules = {"Spend only": spend_alert, "Meter first": meter_first,
             "Either source": meter_first | spend_alert}
    hidden = e.true_shortfall & (e.scenario == "Fault hidden by cash buying")
    out = []
    for name, alert in rules.items():
        out.append({
            "rule": name,
            "shortfalls_caught": float(alert[e.true_shortfall].mean()),
            "alerts_right": float(e.true_shortfall[alert].mean()),
            "cash_hidden_caught": float(alert[hidden].mean()),
            "business_months": int(len(e)),
            "true_shortfalls": int(e.true_shortfall.sum()),
        })
    return pd.DataFrame(out)


def stress(loans):
    rows = []
    for label, noise, bias in [("Normal meter (5% error)", 0.05, 1.0), ("15% random error", 0.15, 1.0),
                               ("30% random error", 0.30, 1.0), ("Reads 15% high", 0.05, 1.15),
                               ("Reads 15% low", 0.05, 0.85)]:
        r = evaluate(check(simulate(loans, noise=noise, bias=bias)))
        rows.append({"meter": label, **r[r.rule == "Meter first"].iloc[0].drop("rule").to_dict()})
    return pd.DataFrame(rows)
