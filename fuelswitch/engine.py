"""The lending rule. Transparent arithmetic: no model decides who gets a loan."""
from . import config as C


def repayment(principal, months, annual_rate=C.ANNUAL_RATE):
    r = annual_rate / 12
    return principal / months if r == 0 else principal * r / (1 - (1 + r) ** -months)


def kit_capacity_litres(panel_kwp, solar_yield):
    """Generator litres a month that a kit's solar output can replace."""
    kwh = panel_kwp * solar_yield * C.PERFORMANCE * C.OPERATING_DAYS
    return kwh * C.LITRES_PER_KWH


def pick_kit(litres, solar_yield, machinery, kits):
    """Smallest kit that carries the load (and is big enough for machinery)."""
    for kit in kits.itertuples():
        if machinery and kit.kva < C.MACHINERY_MIN_KVA:
            continue
        if kit_capacity_litres(kit.panel_kwp, solar_yield) >= C.SOLAR_CAP * litres:
            return kit
    return None


def assess(litres, solar_yield, kits, machinery=False, price=C.PETROL_TODAY,
           annual_rate=C.ANNUAL_RATE, deposit=C.DEPOSIT, margin=C.SAFETY_MARGIN,
           max_months=max(C.TENORS)):
    """Decide one application. `litres` is current generator fuel use per month."""
    out = {"decision": "Not yet", "kit": None, "kva": None, "price_ngn": None, "loan": None,
           "months": None, "repayment": None, "litres": litres, "litres_saved": 0.0,
           "saving": 0.0, "cover": 0.0, "reason": ""}
    if litres <= 0:
        out["reason"] = "No generator fuel use to replace."
        return out
    kit = pick_kit(litres, solar_yield, machinery, kits)
    if kit is None:
        out["reason"] = "The load is larger than the biggest kit can carry."
        return out
    saved = C.SOLAR_CAP * litres
    saving = saved * price
    loan = kit.price_ngn * (1 - deposit)
    out.update(kit=kit.kit, kva=kit.kva, price_ngn=kit.price_ngn, loan=loan,
               litres_saved=saved, saving=saving)
    tenors = [t for t in C.TENORS if t <= max_months]
    for months in tenors:  # shortest repayment period that passes
        pay = repayment(loan, months, annual_rate)
        if saving >= margin * pay:
            out.update(decision="Pre-qualified", months=months, repayment=pay, cover=saving / pay,
                       reason=f"Fuel saved is {saving / pay:.2f} times the repayment "
                              f"(rule: at least {margin:.2f}).")
            return out
    months = tenors[-1]
    pay = repayment(loan, months, annual_rate)
    out.update(months=months, repayment=pay, cover=saving / pay,
               reason=f"Even over {months} months, fuel saved is only {saving / pay:.2f} times "
                      f"the repayment (rule: at least {margin:.2f}).")
    return out


def needed_litres(loan, months, price=C.PETROL_TODAY, annual_rate=C.ANNUAL_RATE,
                  margin=C.SAFETY_MARGIN):
    """Monthly fuel use at which the loan would just pass."""
    return margin * repayment(loan, months, annual_rate) / (C.SOLAR_CAP * price)
