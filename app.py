"""FuelSwitch: run with  streamlit run app.py"""
import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from fuelswitch import config as C
from fuelswitch.fairness import GENDER, outreach_list
from fuelswitch.data import generator_owners, load_kits
from fuelswitch.engine import assess, needed_litres

BLUE, ORANGE, GREY = "#257de0", "#f47230", "#8a948f"

st.set_page_config(page_title="FuelSwitch", page_icon="⚡", layout="wide")
st.markdown("<style>[data-testid='stMetricValue']{font-size:1.65rem}</style>", unsafe_allow_html=True)


@st.cache_data
def load():
    if not (C.PROCESSED / "metrics.json").exists():
        st.error("Run `python scripts/run_pipeline.py` first.")
        st.stop()
    read = lambda name: pd.read_csv(C.PROCESSED / name)
    return (generator_owners(), read("assessments.csv"), read("follow_up_simulated.csv"),
            read("affordability.csv"), read("alert_rules.csv"), read("stress_tests.csv"),
            read("unit_economics.csv"),
            json.loads((C.PROCESSED / "metrics.json").read_text()))


owners, assessed, follow, afford, rules, stress, economics, M = load()


def naira(x):
    return f"₦{x:,.0f}"


def layout(fig, height=330, **kw):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10),
                      legend=dict(orientation="h", y=1.12, x=0), **kw)
    return fig


st.sidebar.title("⚡ FuelSwitch")
st.sidebar.caption("Lend for solar when fuel savings can repay. Then check that the savings happen.")
page = st.sidebar.radio("Page", ["1 · Assess a business", "2 · Check the savings",
                                 "3 · Portfolio", "4 · Evidence and limits"])
st.sidebar.markdown("---")
st.sidebar.caption("**Real:** PeopleSuN enterprise survey 2021, NBS petrol prices, published solar "
                   "output and kit prices.\n\n**Scenario:** current fuel use.\n\n"
                   "**Simulated:** every month after installation.")

# ------------------------------------------------------------------ 1. assess
if page.startswith("1"):
    st.title("Can the fuel saved repay a solar loan?")
    st.write("Pick a real surveyed business, then confirm what it burns **today**.")

    labels = {r.entid: f"{r.state} · {r.business} · {naira(r.spend_2021)}/month in 2021 · #{r.Index + 1}"
              for r in owners.itertuples()}
    example = owners[(owners.state == "Kogi") & (owners.spend_2021 == 10000)
                     & (owners.business == "Tailoring")]
    default = int(example.index[0]) if len(example) else 0
    left, right = st.columns([1, 2], gap="large")
    with left:
        states = ["All states"] + sorted(owners.state.unique())
        state = st.selectbox("State", states)
        pool = owners if state == "All states" else owners[owners.state == state]
        ids = list(pool.entid)
        start = ids.index(owners.entid[default]) if owners.entid[default] in ids else 0
        entid = st.selectbox("Surveyed business", ids, index=start, format_func=labels.get)
        row = owners[owners.entid == entid].iloc[0]
        share_now = st.slider("Fuel use today, as % of 2021", 10, 120,
                              int(C.BASE_FUEL_SHARE * 100), 5,
                              help="Scenario. A loan officer must replace this with receipts or a log.")
        litres = st.number_input("Litres a month today", 0.0, 2000.0,
                                 float(row.litres_2021 * share_now / 100), 1.0, format="%.1f",
                                 key=f"litres-{entid}-{share_now}")
        machinery = st.checkbox("Runs mills, welders or other heavy machines",
                                bool(row.machinery), key=f"machine-{entid}")
        with st.expander("Prices and loan terms"):
            price = st.number_input("Petrol today (₦ a litre)", 500, 3000, int(C.PETROL_TODAY), 5)
            rate = st.slider("Interest rate a year (%)", 10, 60, int(C.ANNUAL_RATE * 100)) / 100
            deposit = st.slider("Deposit (%)", 0, 50, int(C.DEPOSIT * 100), 5) / 100
            kit_factor = st.slider("Kit price change (%)", -30, 150, 0, 5)
    kits = load_kits(1 + kit_factor / 100)
    res = assess(litres, row.solar_yield, kits, machinery, price=price, annual_rate=rate,
                 deposit=deposit)

    with right:
        if res["decision"] == "Pre-qualified":
            st.success(f"**Pre-qualified.** {res['reason']}")
        else:
            st.warning(f"**Not yet.** {res['reason']}")
        if res["kit"]:
            a, b, c, d = st.columns([1.35, 1.1, 1.15, 0.8])
            a.metric("Kit", f"{res['kit']} {res['kva']:g} kVA")
            b.metric("Loan", naira(res["loan"]))
            c.metric("Repay over", f"{res['months']} months")
            d.metric("Cover", f"{res['cover']:.2f}×")
            fig = go.Figure(go.Bar(
                x=["Fuel saved a month", "Repayment a month", f"Needed to pass ({C.SAFETY_MARGIN}×)"],
                y=[res["saving"], res["repayment"], res["repayment"] * C.SAFETY_MARGIN],
                marker_color=[BLUE, ORANGE, GREY],
                text=[naira(res["saving"]), naira(res["repayment"]),
                      naira(res["repayment"] * C.SAFETY_MARGIN)], textposition="outside"))
            fig.update_yaxes(title="₦ a month",
                             range=[0, 1.2 * max(res["saving"], res["repayment"] * C.SAFETY_MARGIN)])
            st.plotly_chart(layout(fig), width="stretch")
            if res["decision"] != "Pre-qualified":
                need = needed_litres(res["loan"], res["months"], price, rate)
                st.write(f"It would pass with about **{need:,.0f} litres a month** of fuel use "
                         f"(now {litres:,.0f}), or a cheaper kit.")
        score = assessed.loc[assessed.entid == entid, "screen_score"].iloc[0]
        st.info(f"**Screening score {score:.0%}.** Estimated chance of passing at the base scenario, "
                "made *without* fuel spend. Use it only to choose whom to visit first.")
        st.markdown("**Before any approval, the officer checks:** current fuel use (receipts or a "
                    "two-week log), business cash flow and other debts, peak load of the appliances, "
                    "the installer's quote, and consent to meter data.")

# ------------------------------------------------------------------ 2. verify
elif page.startswith("2"):
    st.title("Did the fuel saving really happen?")
    st.caption("SIMULATED follow-up of pre-qualified surveyed businesses. No loan has been made.")
    cases = follow.groupby("entid").agg(state=("state", "first"), business=("business", "first"),
                                        scenario=("scenario", "first"),
                                        repayment=("repayment", "first"))
    hidden = cases[cases.scenario == "Fault hidden by cash buying"].sort_values(
        "repayment", ascending=False)
    # Default case: a hidden fault that begins mid-year, so the change is visible.
    first_alert = follow[follow.status.isin(["Shortfall", "Investigate"])].groupby("entid").month.min()
    good = [i for i in hidden.index if 4 <= first_alert.get(i, 0) <= 6
            and follow[(follow.entid == i)].meter_kwh.notna().all()]
    default_id = good[0] if good else hidden.index[0]
    ids = list(cases.index)
    number = {e: n + 1 for n, e in enumerate(ids)}
    entid = st.selectbox(
        "Loan", ids, index=ids.index(default_id),
        format_func=lambda e: f"Loan {number[e]} · {cases.state[e]} · {cases.business[e]} · "
                              f"repays {naira(cases.repayment[e])}")
    d = follow[follow.entid == entid]
    month = st.slider("Month after installation", 1, 12, 6)
    now = d[d.month == month].iloc[0]
    seen = d[d.month <= month]
    status = now.status
    box = {"On track": st.success, "Watch": st.info}.get(status, st.error)
    box(f"**Month {month}: {status}.** {now.action}")
    a, b, c = st.columns(3)
    a.metric("Repayment", naira(now.repayment))
    b.metric("Saving, meter", "Meter silent" if pd.isna(now.meter_saving_3m)
             else naira(now.meter_saving_3m))
    c.metric("Saving, fuel records", naira(now.spend_saving_3m))
    if bool(now.evidence_conflict):
        st.warning("The meter and the fuel records disagree. The meter decides; ask about cash purchases.")
    reveal = st.toggle("Reveal what really happened (only possible in a simulation)")
    fig = go.Figure()
    fig.add_scatter(x=seen.month, y=seen.meter_saving_3m, name="Meter (3-month average)",
                    line=dict(color=BLUE, width=3))
    fig.add_scatter(x=seen.month, y=seen.spend_saving_3m, name="Fuel records (3-month average)",
                    line=dict(color=ORANGE, width=3))
    fig.add_scatter(x=d.month, y=d.repayment, name="Repayment",
                    line=dict(color="#222", dash="dash"))
    if reveal:
        fig.add_scatter(x=seen.month, y=seen.true_saving_3m, name="True saving",
                        line=dict(color=GREY, width=2, dash="dot"))
    fig.update_xaxes(title="Month", range=[0.8, 12.2], dtick=1)
    fig.update_yaxes(title="₦ a month", rangemode="tozero")
    st.plotly_chart(layout(fig, 400), width="stretch")
    if reveal:
        st.write(f"Simulated story for this loan: **{now.scenario}**.")

# ------------------------------------------------------------------ 3. portfolio
elif page.startswith("3"):
    st.title("Portfolio: who needs attention, and what changed")
    I = M["impact"]
    a, b, c, d = st.columns(4)
    a.metric("Pre-qualified", f"{M['pre_qualified']} of {M['owners']}")
    b.metric("Lending", f"₦{I['total_lending'] / 1e6:,.0f}m")
    c.metric("Petrol saved, year 1", f"{I['delivered_litres'] / 1000:,.0f}k L",
             f"expected {I['expected_litres'] / 1000:,.0f}k L", delta_color="off", delta_arrow="off")
    d.metric("CO₂ avoided, year 1", f"{I['delivered_tco2']:,.0f} t",
             f"expected {I['expected_tco2']:,.0f} t", delta_color="off", delta_arrow="off")
    st.caption("Expected comes from the lending rule on real survey data. Delivered is SIMULATED, "
               "with faults left unrepaired.")
    monthly = follow.groupby("month")[["expected_litres", "true_litres_saved"]].sum().reset_index()
    fig = go.Figure()
    fig.add_bar(x=monthly.month, y=monthly.expected_litres, name="Expected", marker_color="#bcd7f5")
    fig.add_bar(x=monthly.month, y=monthly.true_litres_saved, name="Delivered (simulated)",
                marker_color=BLUE)
    fig.update_xaxes(title="Month", dtick=1)
    fig.update_yaxes(title="Litres of petrol saved")
    st.plotly_chart(layout(fig, barmode="group"), width="stretch")

    st.subheader("Action queue")
    month = st.slider("Month", 3, 12, 6)
    queue = follow[(follow.month == month) & (follow.status != "On track")].copy()
    order = {"Shortfall": 0, "Investigate": 1, "Low confidence": 2, "Watch": 3}
    queue = queue.assign(rank=queue.status.map(order)).sort_values(["rank", "repayment"],
                                                                   ascending=[True, False])
    counts = follow[follow.month == month].status.value_counts()
    cols = st.columns(5)
    for col, name in zip(cols, ["On track", "Watch", "Low confidence", "Investigate", "Shortfall"]):
        col.metric(name, int(counts.get(name, 0)))
    table = queue[["status", "state", "business", "kit", "repayment", "meter_saving_3m",
                   "spend_saving_3m", "action"]].rename(columns={
        "status": "Status", "state": "State", "business": "Business", "kit": "Kit",
        "repayment": "Repayment ₦", "meter_saving_3m": "Meter saving ₦",
        "spend_saving_3m": "Records saving ₦", "action": "Next step"}).round(0)
    st.dataframe(table, hide_index=True, width="stretch", height=300)
    st.download_button("Download action queue (CSV)", table.to_csv(index=False),
                       f"action_queue_month_{month}.csv", "text/csv")

    st.subheader("Whom to visit first")
    st.caption("The top third of surveyed generator owners by screening score. Fuel spend is not used.")
    balanced = st.toggle("Visit the same share of women- and men-owned businesses", value=True)
    check = M["fairness"]["balanced" if balanced else "score_only"]
    a, b, c = st.columns(3)
    a.metric("On the list who pass", f"{check['list_pass_rate']:.0%}")
    b.metric("Women who pass, reached", f"{check['Women']['passers_reached']:.0%}")
    c.metric("Men who pass, reached", f"{check['Men']['passers_reached']:.0%}")
    top = outreach_list(assessed, balanced=balanced)
    shown = top.assign(owner=top.q213_1.map(GENDER), score=(top.screen_score * 100).round(0))
    shown = shown[["state", "business", "owner", "score"]].rename(columns={
        "state": "State", "business": "Business", "owner": "Owner", "score": "Score %"})
    st.dataframe(shown, hide_index=True, width="stretch", height=260)
    st.download_button("Download visit list (CSV)", shown.to_csv(index=False), "visit_list.csv",
                       "text/csv")

# ------------------------------------------------------------------ 4. evidence
else:
    st.title("Evidence and limits")
    F = M["facts"]
    st.subheader("The problem, from the survey")
    a, b, c, d = st.columns(4)
    a.metric("Use a generator", f"{F['use_generator']:.0%}")
    b.metric("Cost unaffordable", f"{F['owners_cost_unaffordable']:.0%}",
             "of generator owners", delta_color="off", delta_arrow="off")
    c.metric("Borrowed for kit", f"{F['ever_borrowed_equipment']:.0%}")
    d.metric("Cannot get a loan", f"{F['say_cannot_get_loan']:.0%}")
    st.caption(f"{F['businesses']:,} enterprises in grid-connected rural and peri-urban areas of "
               "12 states, 2021, survey-weighted.")

    st.subheader("Who passes depends on fuel use today and loan length")
    fig = go.Figure()
    colours = ["#0b3f75", BLUE, "#7fb2ee", ORANGE]
    for (_, r), colour in zip(afford.iterrows(), colours):
        vals = [r[f"within_{t}"] * 100 for t in C.TENORS]
        fig.add_bar(x=[f"≤{t} months" for t in C.TENORS], y=vals, marker_color=colour,
                    name=f"{r.fuel_share:.0%} of 2021 fuel use",
                    text=[f"{v:.0f}%" for v in vals], textposition="outside")
    fig.update_yaxes(title="% of generator owners", range=[0, 90])
    st.plotly_chart(layout(fig, 360, barmode="group"), width="stretch")
    st.write(
        f"At the base case, kit prices 15% lower give **{M['pass_low_kit_price']:.0%}** and 15% higher "
        f"**{M['pass_high_kit_price']:.0%}**. If the smallest kit cost ₦2.05m (another seller's price "
        f"for a 1.5–2.5 kVA system with a bigger battery), only **{M['pass_dear_small_kit']:.0%}** "
        f"would pass. Heavy-machine users pass at {M['pass_machinery']:.0%}, others at "
        f"{M['pass_other']:.0%}.")

    st.subheader("How well do the checks work? (simulated)")
    show = rules.assign(**{k: (rules[k] * 100).round(1) for k in
                           ["shortfalls_caught", "alerts_right", "cash_hidden_caught"]})
    show = show[["rule", "shortfalls_caught", "alerts_right", "cash_hidden_caught"]]
    show.columns = ["Alert rule", "Shortfalls caught %", "Alerts that were right %",
                    "Cash-hidden faults caught %"]
    st.dataframe(show, hide_index=True, width="stretch")
    s = stress[["meter", "shortfalls_caught", "alerts_right"]].copy()
    s[["shortfalls_caught", "alerts_right"]] = (s[["shortfalls_caught", "alerts_right"]] * 100).round(0)
    s.columns = ["Meter quality (meter-first rule)", "Shortfalls caught %", "Alerts that were right %"]
    st.dataframe(s, hide_index=True, width="stretch")

    st.subheader("Lender economics per average loan")
    e = economics.pivot(index="monitoring", columns="default", values="net").round(-2)
    e.index = [naira(i) for i in e.index]
    e.index.name = "Monitoring cost a month"
    e.columns = [f"{c:.0%} default" for c in e.columns]
    st.dataframe(e.style.format("₦{:,.0f}"), width="stretch")
    st.caption(f"Break-even monitoring cost at 8% default: about "
               f"{naira(M['break_even_monitoring_8pct'])} a month. No overheads or tax.")
    st.write(f"Screening model: cross-validated AUC **{M['screen']['auc']:.2f}**; the top third of "
             f"scores pass {M['screen']['top_third_pass_rate']:.0%} of the time against "
             f"{M['screen']['all_pass_rate']:.0%} overall. It predicts our rule, not repayment.")

    st.subheader("Fairness check on who gets visited")
    plain, even = M["fairness"]["score_only"], M["fairness"]["balanced"]
    st.write(
        f"Women-owned businesses pass less often ({plain['Women']['pass_rate']:.0%} against "
        f"{plain['Men']['pass_rate']:.0%}). Ranking by score alone would reach only "
        f"**{plain['Women']['passers_reached']:.0%}** of the women who pass, against "
        f"{plain['Men']['passers_reached']:.0%} of the men, although gender is not an input. "
        f"Taking the same share from each group gives {even['Women']['passers_reached']:.0%} and "
        f"{even['Men']['passers_reached']:.0%}, while {even['list_pass_rate']:.0%} of the list still "
        f"passes (score alone: {plain['list_pass_rate']:.0%}). The loan rule is the same for everyone.")

    st.subheader("What this prototype cannot claim")
    st.markdown(
        "- The survey is from 2021 and covers 12 states; it is not all of Nigeria.\n"
        "- Fuel use today is a scenario. Higher prices have probably cut it.\n"
        "- No repayment, sales or post-installation data exists. Follow-up months are simulated.\n"
        "- Kit prices are published seller figures, not firm quotes. Peak load is not tested.\n"
        "- Only full replacement is offered: a heavy user is not yet offered a smaller, partial kit.\n"
        "- Not built: bank-statement reading, consent records, live inverter links, fairness testing on repayment.")
    st.subheader("Sources")
    st.markdown(
        "- [PeopleSuN enterprise survey, anonymised](https://zenodo.org/records/16402843), CC BY 4.0; "
        "original: Pelz et al. 2023, *Scientific Data* 10:273\n"
        "- [NBS petrol prices by state](https://github.com/Lupogregg/nigeria-fuel-prices)\n"
        "- [Solar output by city](https://zeus.africa/nigeria/) (Global Solar Atlas, modelled)\n"
        "- [Kit prices, November 2026](https://solarinverter.ng/complete-solar-system-prices-in-nigeria-november-2026-1-5kva-to-20kva/) "
        "and [another seller's ranges](https://solarbuildersng.com/blog/solar-cost-nigeria-2026)\n"
        "- [CO₂ per litre of petrol](https://measuringemissionsguide.environment.govt.nz/3_fuels.html)")
