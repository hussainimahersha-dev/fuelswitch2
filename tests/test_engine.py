import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pytest

from fuelswitch import config as C, fairness, models, verify
from fuelswitch.data import generator_owners, load_kits, load_survey
from fuelswitch.engine import assess, needed_litres, repayment
from fuelswitch.portfolio import affordability_table, assess_all, headline_facts

owners = generator_owners()
base = assess_all(owners)
loans = base[base.decision == "Pre-qualified"]


def test_repayment():
    assert repayment(1200, 12, 0) == 100
    assert repayment(676_000, 36) == pytest.approx(28_697, abs=2)


def test_survey_facts():
    f = headline_facts(load_survey())
    assert f["businesses"] == 1122
    assert round(f["use_generator"], 2) == 0.61
    assert round(f["owners_cost_unaffordable"], 2) == 0.72
    assert len(owners) == 616 and owners.survey_price.notna().all()


def test_pass_means_savings_cover_repayment():
    assert (loans.saving >= C.SAFETY_MARGIN * loans.repayment - 1e-6).all()
    assert (loans.litres_saved <= C.SOLAR_CAP * loans.litres + 1e-6).all()


def test_machinery_never_gets_small_kit():
    assert (loans[loans.machinery].kva >= C.MACHINERY_MIN_KVA).all()


def test_threshold_and_zero_fuel():
    kits = load_kits()
    need = needed_litres(676_000, 36)
    assert assess(need + 0.1, 4.13, kits)["decision"] == "Pre-qualified"
    assert assess(need - 0.1, 4.13, kits)["decision"] == "Not yet"
    assert assess(0, 4.13, kits)["decision"] == "Not yet"
    assert assess(100_000, 4.13, kits)["kit"] is None


def test_longer_terms_and_more_fuel_never_reduce_passes():
    t = affordability_table(owners)
    cols = [f"within_{m}" for m in C.TENORS]
    assert (t[cols].diff(axis=1).iloc[:, 1:] >= -1e-9).all().all()
    assert (t.sort_values("fuel_share")[cols].diff().iloc[1:] >= -1e-9).all().all()


def test_screen_uses_no_spend():
    names = " ".join(models.features(owners).columns)
    for banned in ["q305_6", "spend", "litres", "q213"]:
        assert banned not in names


def test_checks():
    sim = verify.check(verify.simulate(loans))
    assert len(sim) == 12 * len(loans)
    assert sim.meter_saving_3m[sim.meter_kwh.isna()].isna().all()
    assert not sim.status[sim.meter_kwh.isna()].isin(["On track", "Watch"]).any()
    r = verify.evaluate(sim).set_index("rule")
    assert r.shortfalls_caught["Meter first"] > r.shortfalls_caught["Spend only"]
    again = verify.check(verify.simulate(loans))
    assert np.allclose(sim.true_litres_saved, again.true_litres_saved)


def test_balanced_outreach_visits_equal_shares():
    frame = base.assign(screen_score=np.linspace(0, 1, len(base)))
    picked = fairness.outreach_list(frame)
    shares = [(picked.q213_1 == g).sum() / (frame.q213_1 == g).sum() for g in (0, 1)]
    assert shares[0] == pytest.approx(1 / 3, abs=0.01) and shares[1] == pytest.approx(1 / 3, abs=0.01)
