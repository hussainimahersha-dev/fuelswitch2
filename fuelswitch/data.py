"""Load the real files and prepare one row per generator-owning business."""
import pandas as pd

from . import config as C


def load_survey():
    return pd.read_csv(C.REAL / "peoplesun_enterprises_subset.csv")


def load_prices():
    return pd.read_csv(C.REAL / "nbs_petrol_prices.csv")


def load_kits(price_factor=1.0):
    kits = pd.read_csv(C.REAL / "solar_kits.csv").sort_values("kva").reset_index(drop=True)
    kits["price_ngn"] = kits["price_ngn"] * price_factor
    return kits


def survey_prices():
    """Average NBS petrol price per state over the survey-time months."""
    p = load_prices()
    p = p[p.period.between(*C.SURVEY_MONTHS)]
    return p.groupby("state").price.mean().to_dict()


def solar_yields():
    y = pd.read_csv(C.REAL / "solar_yield.csv").set_index("city").kwh_per_kwp_day
    return {state: float(y[city]) for state, city in C.STATE_CITY.items()}


def business_type(row):
    names = [n for i, n in C.ENTERPRISE_TYPES.items() if row.get(f"q201__{i}", 0) == 1]
    return ", ".join(names) if names else "Other"


def generator_owners(survey=None):
    s = load_survey() if survey is None else survey
    g = s[(s.q305_2 == 1) & (s.q305_6 > 0)].copy()
    prices, yields = survey_prices(), solar_yields()
    key = g.state.map(lambda x: C.STATE_PRICE_KEY.get(x, x.lower()))
    g["survey_price"] = key.map(prices)
    g["solar_yield"] = g.state.map(yields)
    g["spend_2021"] = g.q305_6.astype(float)
    g["litres_2021"] = g.spend_2021 / g.survey_price
    g["machinery"] = g.q404 == 1
    g["business"] = g.apply(business_type, axis=1)
    return g.reset_index(drop=True)
