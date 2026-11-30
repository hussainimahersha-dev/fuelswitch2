# FuelSwitch Proof

**Lend for solar when fuel savings can repay. Then check that the savings happen.**

10Alytics Global Hackathon 2026 · Finance track · SDG 12

## The problem
Survey of 1,122 Nigerian enterprises (PeopleSuN, 2021; grid-connected rural and peri-urban areas of
12 states; survey-weighted):

- 61% use a generator.
- 72% of generator owners find its cost not at all, or not very, affordable.
- 5% have ever borrowed to buy equipment; 27% say they cannot get a loan.

A lender financing solar needs two answers: will the fuel saved repay the loan, and did the saving happen?

## The solution
1. **Screen**: a model orders outreach without asking about fuel spend.
2. **Assess**: size the smallest solar kit that carries the load.
3. **Decide**: *Pre-qualified* if fuel saved is at least 1.2 times the repayment, else *Not yet*, with the reason.
4. **Prove**: compare the inverter meter (first) and fuel records with the repayment each month.
5. **Act**: queue the loans that need a visit, and report expected against delivered savings.

An officer checks cash flow and current fuel use before any approval. Nothing is approved automatically.

## Results
| Finding (616 surveyed generator owners) | Value |
|---|---|
| Pre-qualify, base case (half of 2021 fuel use, up to 36 months) | 312; 49% weighted |
| Need only the 1.5 kVA kit | 289 of 312 |
| Pass at 100% / 75% / 50% / 25% of 2021 fuel use | 74% / 63% / 49% / 17% |
| Pass with kit prices 15% lower / 15% higher | 57% / 40% |
| Pass if the small kit cost N2.05m | 8% |
| Heavy-machine users / others who pass | 10% / 52% |
| Screening model: cross-validated AUC; pass rate in top third vs all | 0.72; 72% vs 51% |

| Follow-up check (**simulated**) | Shortfalls caught | Alerts right | Cash-hidden faults caught |
|---|---|---|---|
| Fuel records only | 52.3% | 99.8% | 0% |
| Meter first (adopted) | 93.4% | 99.1% | 86.5% |
| Alert on either source | 93.5% | 99.1% | 86.5% |

If all 312 borrowed (N261m lent), expected first-year savings are 191k litres, 441 t CO2 and N247m of
petrol. The simulation, with faults left unrepaired, delivers 157k litres, 363 t and N204m (82%).

**Fairness.** Women-owned businesses pass less often (40% against 54%). Ranking by score alone would reach
38% of qualifying women and 51% of qualifying men, although gender is not a model input. Visiting the same
share of each group reaches 46% of both, and 70% of the list still passes (score alone: 72%).

## What is real, assumed and simulated
| Input | Source | Status |
|---|---|---|
| Businesses: generator use and spend, access to finance | [PeopleSuN enterprise survey, anonymised](https://zenodo.org/records/16402843), CC BY 4.0. Original: Pelz et al. 2023, *Scientific Data* 10:273, [doi:10.7910/DVN/GTNEJD](https://doi.org/10.7910/DVN/GTNEJD) | Real, 2021 |
| Petrol prices by state | National Bureau of Statistics, via [Lupogregg/nigeria-fuel-prices](https://github.com/Lupogregg/nigeria-fuel-prices) (commit a50c206) | Real |
| Today's petrol price, N1,295 per litre | [Legit.ng, 25 November 2026](https://www.legit.ng/business-economy/energy/1743220-mrs-slashes-petrol-price-by-n70-lagos-abuja-dangote-refinerys-n99-cut/) (MRS pumps, Lagos and Abuja; other Abuja sellers charge up to N1,380) | Real |
| Solar output by city | [Global Solar Atlas figures quoted by Zeus Africa](https://zeus.africa/nigeria/) | Real, modelled |
| Kit prices | [solarinverter.ng, November 2026](https://solarinverter.ng/complete-solar-system-prices-in-nigeria-november-2026-1-5kva-to-20kva/); sensitivity from [SolarBuilders.ng](https://solarbuildersng.com/blog/solar-cost-nigeria-2026) | Seller prices; the 1.5 kVA price is a planning estimate |
| CO2, 2.31 kg per litre | [Measuring Emissions guide](https://measuringemissionsguide.environment.govt.nz/3_fuels.html) | Published factor |
| Current fuel use | 25% to 100% of each business's 2021 use; base 50% | **Scenario** |
| Months after installation | `fuelswitch/verify.py` | **Simulated** |

Policy context: the Central Bank's policy rate was [set at 23% in September 2026](https://nairametrics.com/2026/09/22/cbn-resets-mpr-to-23/).

## Assumptions (all in `fuelswitch/config.py`)
30% interest a year · 20% deposit · 1.2 times cover · terms of 12, 18, 24 or 36 months (the shortest that
passes) · solar replaces at most 90% of fuel · 0.75 litres of petrol per kWh · 26 trading days a month ·
90% solar performance · machinery needs at least 3.5 kVA · 2021 litres = reported spend divided by the
state's average NBS price, August to December 2021 · each state uses the nearest city's solar figure.

Simulation: 55% of systems deliver, 15% develop a fault, 15% develop a fault hidden by cash fuel buying,
15% grow their sales; 85% have a meter, with 5% monthly dropouts and 5% error.

## Run it
Python 3.13.

```bash
pip install -r requirements.txt
python scripts/run_pipeline.py   # rebuilds data/processed and the model
streamlit run app.py
pip install pytest && pytest -q
```

## Deploy on Streamlit Community Cloud
1. Push this folder to a public GitHub repository, with `app.py` at the top level.
2. At [share.streamlit.io](https://share.streamlit.io) create an app: your repository, branch `main`, file `app.py`.
3. Under advanced settings choose Python 3.13, then deploy.

## Layout
```
app.py                  four-page Streamlit app
fuelswitch/             data, lending rule, screening model, fairness, follow-up checks, economics
scripts/                rebuild data and results
data/real/              trimmed real inputs      data/processed/  results
models/screen.joblib    screening model
docs/                   proposal, business analysis, impact assessment, data dictionary
tests/                  automated tests
```

## Limits
- The survey is from 2021 and covers 12 states, not all of Nigeria.
- Fuel use today is unknown. A [January 2026 survey of 204 small businesses](https://www.ze-gen.org/wp-content/uploads/2026/01/Ze-Gen_Understanding-Nigerias-Fossil-Fuel-Generator-Challenge.pdf)
  reports about 15 litres a month, which is close to our 25% scenario, where only 17% pass.
- The small-kit price is an estimate. At a higher quoted price very few pass.
- Peak load is not tested, and only full replacement is offered.
- There is no repayment data. The model predicts the lending rule's result, not default.
- Follow-up results come from faults we designed. They are not field evidence.
- Not built: bank-statement reading, consent records, live inverter links, fairness testing on repayment.
