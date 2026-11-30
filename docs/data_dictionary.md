# Data dictionary

## data/real/peoplesun_enterprises_subset.csv
Trimmed from the anonymised PeopleSuN enterprise survey (CC BY 4.0).

| Column | Meaning |
|---|---|
| entid, state, zone, urca_cat | Record id, state, zone, distance-to-city class |
| natweight | Survey weight |
| q201__1..96 | Type of enterprise (1 = applies) |
| q203 | Year opened |
| q210, q211, q212 | Asset value (N), full-time employees, monthly salaries (N) |
| q213_1 | Owner gender (0 male, 1 female). Used only for the fairness audit |
| q214, q217 | Bank account; mobile money account |
| q216__13 | Says it cannot get a loan |
| q301__1, q301__5, q302 | Grid used; generator used; main power source |
| q305_1..q305_4 | Generator hours a day; own (1) or borrow; number; total kVA |
| q305_6, q305_7 | Monthly generator cost (N); agreement that it is affordable (1 not at all .. 4 a great deal) |
| q307_3 | Grid hours a day |
| q404, q406 | Uses high-power machinery; ever borrowed for equipment |
| q604_1, q604_2 | Supply reliable / affordable enough to grow |

## data/real (other files)
- `nbs_petrol_prices.csv`: period, state, price (N per litre), report_period, source.
- `solar_yield.csv`: city, kWh per kWp per day.
- `solar_kits.csv`: kit, kVA, battery kWh, panel kWp, price, basis, source.

## data/processed
- `assessments.csv`: one row per generator owner with litres, kit, loan, months, repayment, saving, cover,
  decision, reason, screen_score.
- `follow_up_simulated.csv`: one row per loan and month. **Simulated.**
- `affordability.csv`, `alert_rules.csv`, `stress_tests.csv`, `unit_economics.csv`, `metrics.json`: summaries.
