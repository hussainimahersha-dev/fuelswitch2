"""All assumptions in one place. Change a number here and rerun scripts/run_pipeline.py."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REAL = ROOT / "data" / "real"
PROCESSED = ROOT / "data" / "processed"
MODELS = ROOT / "models"

PETROL_TODAY = 1295.0          # naira per litre, MRS pump price, Lagos and Abuja, Legit.ng, 25 November 2026
SURVEY_MONTHS = ("2021-08", "2021-12")  # NBS months used to turn 2021 naira spend into litres
LITRES_PER_KWH = 0.75          # petrol burnt by a small generator per kWh delivered (assumption)
CO2_KG_PER_LITRE = 2.31        # measuringemissionsguide.environment.govt.nz/3_fuels.html
OPERATING_DAYS = 26            # trading days a month (assumption)
PERFORMANCE = 0.90             # delivered solar output / modelled output (assumption)
SOLAR_CAP = 0.90               # share of generator fuel solar is allowed to replace (assumption)

ANNUAL_RATE = 0.30             # lending rate (assumption; policy rate was 23% on 24 November 2026)
DEPOSIT = 0.20                 # customer deposit (assumption)
SAFETY_MARGIN = 1.20           # fuel saved must be at least 1.2 x the monthly repayment
TENORS = [12, 18, 24, 36]      # months

BASE_FUEL_SHARE = 0.50         # current fuel use as a share of 2021 use (scenario)
FUEL_SCENARIOS = [1.00, 0.75, 0.50, 0.25]
KIT_PRICE_LOW, KIT_PRICE_HIGH = 0.85, 1.15   # the spread of the published micro-kit estimate
MACHINERY_MIN_KVA = 3.5        # mills, welders and grinders need at least this inverter (assumption)

SEED = 20261129

STATE_CITY = {  # nearest city with a published solar figure
    "Kano": "Kano", "Katsina": "Kano", "Zamfara": "Kano", "Kaduna": "Kaduna",
    "Federal Capital Territory": "Abuja", "Nassarawa": "Abuja", "Niger": "Abuja", "Kogi": "Abuja",
    "Edo": "Enugu", "Delta": "Port Harcourt", "Rivers": "Port Harcourt", "Akwa Ibom": "Port Harcourt",
}
STATE_PRICE_KEY = {
    "Federal Capital Territory": "fct", "Akwa Ibom": "akwa-ibom", "Nassarawa": "nasarawa",
}
ENTERPRISE_TYPES = {
    1: "Groceries", 2: "Fruit and vegetables", 3: "Restaurant", 4: "Bar", 5: "Other food",
    6: "Clothes retail", 7: "Electronics retail", 8: "Medical retail", 9: "Farm supplies retail",
    10: "Other retail", 11: "Beauty and hair", 12: "Tailoring", 13: "Carpentry", 14: "Metalwork",
    15: "Cycle repair", 16: "Car and motorbike repair", 17: "Other trade", 18: "Cybercafe",
    19: "Cinema or betting", 20: "Phone and electronics repair", 21: "Photo studio",
    22: "Other digital", 23: "Mill, thresher or grater", 24: "Cold storage",
    25: "Other agriculture", 96: "Other",
}
