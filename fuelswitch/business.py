"""Lender unit economics per average loan. Illustrative: no overheads, no tax."""
from .engine import repayment

FUNDING_RATE = 0.20
LOSS_GIVEN_DEFAULT = 0.50
SETUP_COST = 10_000


def interest(principal, months, rate):
    return repayment(principal, months, rate) * months - principal


def net_per_loan(principal, months, monitoring, default, rate=0.30):
    """Interest earned less funding cost (on the same balances), losses, setup and monitoring."""
    earned = interest(principal, months, rate)
    funding = earned * FUNDING_RATE / rate
    return earned - funding - default * LOSS_GIVEN_DEFAULT * principal - SETUP_COST - monitoring * months


def break_even_monitoring(principal, months, default):
    return net_per_loan(principal, months, 0, default) / months
