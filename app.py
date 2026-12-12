from datetime import date

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Electricity Bill Predictor",
    page_icon="⚡",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(145deg, #f3f8f5 0%, #f5f7fb 52%, #ffffff 100%);
    }
    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
    }
    h1 {
        color: #174c3c;
        font-weight: 800;
        letter-spacing: -0.03em;
    }
    div[data-testid="stMetric"] {
        background: rgba(255, 255, 255, 0.9);
        border: 1px solid #e3ebe6;
        border-radius: 16px;
        padding: 18px 20px;
        box-shadow: 0 5px 18px rgba(27, 61, 46, 0.06);
    }
    div[data-testid="stButton"] > button,
    div[data-testid="stDownloadButton"] > button {
        border-radius: 10px;
        font-weight: 650;
    }
    section[data-testid="stSidebar"] {
        background-color: #f0f6f2;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("⚡ Electricity Bill Predictor")
st.write("Estimate your monthly electricity bill and compare your usage.")

if "bill_history" not in st.session_state:
    st.session_state.bill_history = {}

st.sidebar.header("Tariff settings")
pricing_mode = st.sidebar.radio(
    "Pricing method",
    ["Flat rate", "Slab rate"],
    help="Choose the pricing method used by your electricity provider.",
)

if pricing_mode == "Flat rate":
    rate = st.sidebar.number_input(
        "Rate per unit (₹/kWh)",
        min_value=0.0,
        value=8.0,
        step=0.5,
    )
else:
    st.sidebar.caption("Set the usage limits and rates for your tariff.")
    first_limit = st.sidebar.number_input(
        "First slab limit (units)",
        min_value=1,
        max_value=9999,
        value=100,
        step=10,
    )
    second_limit = st.sidebar.number_input(
        "Second slab limit (units)",
        min_value=int(first_limit) + 1,
        max_value=10000,
        value=max(200, int(first_limit) + 1),
        step=10,
    )
    first_rate = st.sidebar.number_input(
        "Rate for first slab (₹/kWh)",
        min_value=0.0,
        value=5.0,
        step=0.5,
    )
    second_rate = st.sidebar.number_input(
        "Rate for second slab (₹/kWh)",
        min_value=0.0,
        value=7.0,
        step=0.5,
    )
    third_rate = st.sidebar.number_input(
        "Rate above second slab (₹/kWh)",
        min_value=0.0,
        value=10.0,
        step=0.5,
    )

with st.expander("Estimate usage from appliances"):
    appliance_defaults = pd.DataFrame(
        [
            {"Appliance": "LED lights", "Power (W)": 10, "Quantity": 5, "Hours/day": 5.0, "Days/month": 30},
            {"Appliance": "Fans", "Power (W)": 75, "Quantity": 2, "Hours/day": 8.0, "Days/month": 30},
            {"Appliance": "Television", "Power (W)": 100, "Quantity": 1, "Hours/day": 4.0, "Days/month": 30},
        ]
    )
    appliances = st.data_editor(
        appliance_defaults,
        hide_index=True,
        use_container_width=True,
        num_rows="dynamic",
        column_config={
            "Power (W)": st.column_config.NumberColumn(min_value=0, max_value=100000, step=1),
            "Quantity": st.column_config.NumberColumn(min_value=0, max_value=100, step=1),
            "Hours/day": st.column_config.NumberColumn(min_value=0.0, max_value=24.0, step=0.5),
            "Days/month": st.column_config.NumberColumn(min_value=0, max_value=31, step=1),
        },
    )
    appliance_values = appliances.copy()
    for column in ["Power (W)", "Quantity", "Hours/day", "Days/month"]:
        appliance_values[column] = (
            pd.to_numeric(appliance_values[column], errors="coerce").fillna(0).clip(lower=0)
        )
    appliance_units = (
        appliance_values["Power (W)"]
        * appliance_values["Quantity"]
        * appliance_values["Hours/day"]
        * appliance_values["Days/month"]
    ).sum() / 1000
    st.caption(
        f"Estimated appliance use: **{appliance_units:,.1f} kWh/month**. "
        "Edit the rows or add appliances. This is an estimate; check your meter for actual usage."
    )

st.subheader("Monthly usage and charges")
usage_col, charges_col, month_col = st.columns(3)

with usage_col:
    units = st.number_input(
        "Electricity consumed (units / kWh)",
        min_value=0,
        max_value=10000,
        value=100,
        step=1,
    )

with charges_col:
    fixed_charge = st.number_input(
        "Fixed monthly charge (₹)",
        min_value=0.0,
        value=100.0,
        step=10.0,
    )

with month_col:
    billing_month = st.date_input(
        "Billing month",
        value=date.today().replace(day=1),
        help="Choose the month for this estimate and its history entry.",
    )

tax_rate = st.number_input(
    "Additional tax or surcharge (%)",
    min_value=0.0,
    max_value=100.0,
    value=0.0,
    step=0.5,
    help="Optional estimate applied to energy and fixed charges.",
)

compare_usage = st.checkbox("Compare with last month's usage")
previous_units = None
if compare_usage:
    previous_units = st.number_input(
        "Last month's consumption (units / kWh)",
        min_value=0,
        max_value=10000,
        value=100,
        step=1,
    )

def calculate_energy_charge(consumption):
    if pricing_mode == "Flat rate":
        return consumption * rate

    first_slab_units = min(consumption, first_limit)
    second_slab_units = min(max(consumption - first_limit, 0), second_limit - first_limit)
    third_slab_units = max(consumption - second_limit, 0)
    return (
        first_slab_units * first_rate
        + second_slab_units * second_rate
        + third_slab_units * third_rate
    )

energy_charge = calculate_energy_charge(units)
taxable_amount = energy_charge + fixed_charge
tax_amount = taxable_amount * tax_rate / 100
total_bill = taxable_amount + tax_amount
appliance_energy_charge = calculate_energy_charge(appliance_units)
appliance_total_bill = (
    appliance_energy_charge + fixed_charge + (appliance_energy_charge + fixed_charge) * tax_rate / 100
)

st.divider()
st.subheader("Estimated bill")
bill_col, energy_col, tax_col = st.columns(3)
bill_col.metric("Estimated total", f"₹{total_bill:,.2f}")
energy_col.metric("Energy charges", f"₹{energy_charge:,.2f}")
tax_col.metric("Tax / surcharge", f"₹{tax_amount:,.2f}")

breakdown = pd.DataFrame(
    {
        "Bill component": ["Energy charges", "Fixed charges", "Tax / surcharge"],
        "Amount (₹)": [energy_charge, fixed_charge, tax_amount],
    }
)
st.dataframe(breakdown, hide_index=True, use_container_width=True)

chart_col, compare_col, appliance_col = st.columns(3)
with chart_col:
    st.subheader("Bill breakdown")
    fig, ax = plt.subplots()
    ax.bar(breakdown["Bill component"], breakdown["Amount (₹)"], color="#2b8a3e")
    ax.set_ylabel("Amount (₹)")
    ax.tick_params(axis="x", rotation=15)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

with compare_col:
    if previous_units is not None:
        st.subheader("Usage comparison")
        change = units - previous_units
        if previous_units > 0:
            percentage_change = change / previous_units * 100
            st.metric(
                "Change in usage",
                f"{change:+,} units",
                f"{percentage_change:+.1f}% vs last month",
                delta_color="inverse",
            )
        elif units > 0:
            st.metric("Change in usage", f"{change:+,} units")
            st.info("Last month's usage was zero, so a percentage change cannot be calculated.")
        else:
            st.metric("Change in usage", "0 units")

        if change > 0:
            st.warning("Your usage increased. Check for appliances running longer than usual.")
        elif change < 0:
            st.success("Your usage decreased compared with last month.")
        else:
            st.info("Your usage is unchanged from last month.")

with appliance_col:
    st.subheader("Appliance estimate")
    st.metric("Estimated usage", f"{appliance_units:,.1f} kWh")
    st.metric("Estimated bill at that usage", f"₹{appliance_total_bill:,.2f}")
    st.caption("Based on the appliance entries and tariff settings above.")

st.subheader("💡 Ways to save electricity")
if units > 300:
    st.warning("Your monthly usage is above 300 units. Review high-consumption appliances.")
else:
    st.info("Track your usage regularly to spot changes early.")
st.write(
    "- Switch off unused lights and fans.\n"
    "- Use energy-efficient LED bulbs.\n"
    "- Avoid leaving appliances on standby.\n"
    "- Run high-power appliances during off-peak hours if your provider offers them."
)

st.subheader("🎯 Savings goal")
savings_target = st.slider(
    "Planned reduction in monthly usage",
    min_value=5,
    max_value=50,
    value=10,
    step=5,
    format="%d%%",
)
projected_units = units * (1 - savings_target / 100)
projected_energy = calculate_energy_charge(projected_units)
projected_subtotal = projected_energy + fixed_charge
projected_bill = projected_subtotal + projected_subtotal * tax_rate / 100
savings_col, projection_col = st.columns(2)
savings_col.metric(
    "Potential monthly savings",
    f"₹{max(total_bill - projected_bill, 0):,.2f}",
    f"{savings_target}% less usage",
)
projection_col.metric("Projected bill at goal", f"₹{projected_bill:,.2f}")
st.caption("Projection assumes fixed charges stay the same and uses your selected tariff.")

st.subheader("📈 Monthly history")
history_month_key = billing_month.strftime("%Y-%m")
if st.button("Save this month's estimate", type="primary"):
    st.session_state.bill_history[history_month_key] = {
        "Month": billing_month.strftime("%b %Y"),
        "Month key": history_month_key,
        "Usage (kWh)": float(units),
        "Estimated bill (₹)": round(total_bill, 2),
    }
    st.success(f"Saved the estimate for {billing_month.strftime('%B %Y')}.")

if st.session_state.bill_history:
    history = pd.DataFrame(st.session_state.bill_history.values()).sort_values("Month key")
    usage_history_col, bill_history_col = st.columns(2)
    with usage_history_col:
        st.caption("Monthly electricity usage")
        st.line_chart(history.set_index("Month")["Usage (kWh)"], use_container_width=True)
    with bill_history_col:
        st.caption("Estimated monthly bill")
        st.line_chart(history.set_index("Month")["Estimated bill (₹)"], use_container_width=True)
    st.caption("History is saved for this app session. Saving the same month again updates its entry.")
else:
    st.info("Save an estimate to start building your monthly usage and bill history.")

report = pd.DataFrame(
    [
        ("Pricing method", pricing_mode),
        ("Units consumed (kWh)", units),
        ("Energy charges (₹)", round(energy_charge, 2)),
        ("Fixed charges (₹)", round(fixed_charge, 2)),
        ("Tax / surcharge rate (%)", tax_rate),
        ("Tax / surcharge (₹)", round(tax_amount, 2)),
        ("Estimated total (₹)", round(total_bill, 2)),
    ],
    columns=["Item", "Value"],
)
if previous_units is not None:
    report.loc[len(report)] = ("Last month's units (kWh)", previous_units)

st.download_button(
    "Download bill summary (CSV)",
    data=report.to_csv(index=False).encode("utf-8"),
    file_name="electricity_bill_summary.csv",
    mime="text/csv",
)

st.divider()
st.caption(
    "This is an illustrative estimate. Actual tariffs, slab rules, and tax calculations "
    "vary by location and electricity provider."
)
