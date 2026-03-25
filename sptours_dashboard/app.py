import streamlit as st
import plotly.express as px

from db import get_engine, test_connection
from queries import (
    get_activity_cost_by_destination,
    cache_available,
    export_data_to_json,
    get_bookings_by_destination,
    get_destination_hotel_performance,
    get_filter_options,
    get_kpis,
    get_low_rated_hotels,
    get_monthly_bookings,
    get_payment_trend,
    get_rating_trend,
    get_revenue_by_destination,
    get_revenue_by_payment_method,
    get_status_by_destination,
    get_top_customers_by_spend,
    get_transport_distribution,
    load_cached_data,
)


st.set_page_config(page_title="SP Tours Analytics", layout="wide")
px.defaults.template = "plotly_white"

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Manrope', sans-serif;
    }

    .stApp {
        background:
            radial-gradient(1200px 500px at 10% -10%, rgba(255, 140, 66, 0.25), transparent),
            radial-gradient(900px 400px at 90% -20%, rgba(26, 115, 232, 0.18), transparent),
            #f6f7f9;
    }

    section.main > div,
    section.main .block-container {
        color: #0f172a;
    }

    section.main p,
    section.main li,
    section.main label,
    section.main h1,
    section.main h2,
    section.main h3,
    section.main h4,
    section.main span {
        color: #0f172a;
    }

    .header-box {
        padding: 1.2rem 1.4rem;
        border-radius: 16px;
        background: linear-gradient(120deg, #0f172a, #1f2937 65%, #334155);
        border: 1px solid rgba(255,255,255,0.08);
        margin-bottom: 1rem;
    }

    .header-box h2,
    .header-box p {
        color: #f8fafc !important;
    }

    .metric-card {
        background: #ffffff;
        border: 1px solid #e5e7eb;
        border-left: 6px solid #f97316;
        border-radius: 12px;
        padding: 0.8rem;
    }

    [data-testid="stMetricLabel"] p {
        color: #475569 !important;
        font-weight: 600;
    }

    [data-testid="stMetricValue"] {
        color: #0f172a !important;
    }

    .stTabs [role="tab"] {
        color: #334155 !important;
        font-weight: 700;
    }

    .stTabs [role="tab"][aria-selected="true"] {
        color: #dc2626 !important;
    }

    [data-testid="stCaptionContainer"] {
        color: #475569 !important;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0b1220 0%, #111827 100%);
        border-right: 1px solid rgba(255, 255, 255, 0.08);
    }

    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label {
        color: #e2e8f0 !important;
    }

    [data-testid="stSidebar"] .stButton > button {
        background: #1e293b;
        color: #f8fafc;
        border: 1px solid rgba(148, 163, 184, 0.35);
    }

    [data-testid="stSidebar"] .stButton > button:hover {
        background: #334155;
        border-color: rgba(148, 163, 184, 0.6);
    }

    [data-testid="stSidebar"] [data-baseweb="select"] > div,
    [data-testid="stSidebar"] .stDateInput > div > div {
        background: #f8fafc;
        border-color: #cbd5e1;
    }

    [data-testid="stSidebar"] [data-baseweb="select"] span,
    [data-testid="stSidebar"] .stDateInput input {
        color: #0f172a !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="header-box">
        <h2 style="margin:0;">SP Tours Analytics Dashboard</h2>
        <p style="margin:6px 0 0 0; opacity:0.9;">
            Live insights from MySQL for bookings, revenue, customer ratings, and hotel performance.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.caption("Assignment Mapping: Q11 = Booking/Revenue Visualizations, Q12 = Ratings/Feedback Dashboard")


@st.cache_resource
def _engine():
    return get_engine()

with st.sidebar:
    st.header("Filters")
    refresh_cache = st.button("Refresh JSON Cache From Database")

if refresh_cache or not cache_available():
    try:
        engine = _engine()
        test_connection(engine)
        export_data_to_json(engine)
        st.success("JSON cache refreshed from database.")
    except Exception as err:
        st.error(f"Could not refresh cache from database: {err}")
        st.info("Set DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, and DB_NAME environment variables, then retry.")
        st.stop()

data = load_cached_data()
options = get_filter_options(data)

if not options["min_date"] or not options["max_date"]:
    st.error("Cached data is empty or missing date fields. Refresh cache after loading DB tables.")
    st.stop()

with st.sidebar:
    selected_destinations = st.multiselect("Destination", options["destinations"])
    selected_hotels = st.multiselect("Hotel", options["hotels"])
    selected_payment_methods = st.multiselect("Payment Method", options["payment_methods"])

    date_values = st.date_input(
        "Start Date Range",
        value=(options["min_date"], options["max_date"]),
        min_value=options["min_date"],
        max_value=options["max_date"],
    )

    start_date = None
    end_date = None
    if isinstance(date_values, tuple) and len(date_values) == 2:
        start_date, end_date = date_values

filters = {
    "destinations": selected_destinations,
    "hotels": selected_hotels,
    "payment_methods": selected_payment_methods,
    "start_date": start_date,
    "end_date": end_date,
}

kpis = get_kpis(data, filters)
bookings_df = get_bookings_by_destination(data, filters)
monthly_df = get_monthly_bookings(data, filters)
revenue_df = get_revenue_by_payment_method(data, filters)
revenue_destination_df = get_revenue_by_destination(data, filters)
transport_df = get_transport_distribution(data, filters)
payment_trend_df = get_payment_trend(data, filters)
performance_df = get_destination_hotel_performance(data, filters)
status_df = get_status_by_destination(data, filters)
rating_trend_df = get_rating_trend(data, filters)
low_rated_hotels_df = get_low_rated_hotels(data, filters)
top_customers_df = get_top_customers_by_spend(data, filters, limit=8)
activity_spend_df = get_activity_cost_by_destination(data, filters)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Bookings", int(kpis.get("total_bookings", 0) or 0))
col2.metric("Total Revenue", f"${float(kpis.get('total_revenue', 0) or 0):,.2f}")
col3.metric("Average Rating", float(kpis.get("avg_rating", 0) or 0))
col4.metric("Unique Customers", int(kpis.get("unique_customers", 0) or 0))

col5, col6, col7, col8 = st.columns(4)
col5.metric("Completion Rate", f"{float(kpis.get('completion_rate', 0) or 0):.2f}%")
col6.metric("Revenue / Booking", f"${float(kpis.get('revenue_per_booking', 0) or 0):,.2f}")
col7.metric("Completed Trips", int(kpis.get("completed_trips", 0) or 0))
col8.metric("Feedback Coverage", f"{float(kpis.get('feedback_coverage', 0) or 0):.2f}%")

tabs = st.tabs([
    "Executive Summary",
    "Q11 Booking and Revenue",
    "Q12 Ratings and Feedback",
    "Operations",
])

with tabs[0]:
    st.subheader("Executive Summary")
    summary_col1, summary_col2 = st.columns(2)

    with summary_col1:
        if not revenue_destination_df.empty:
            fig = px.treemap(
                revenue_destination_df,
                path=["destination"],
                values="revenue",
                title="Revenue Share by Destination",
                color="revenue",
                color_continuous_scale="Blues",
            )
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("No revenue-by-destination data available.")

    with summary_col2:
        if not top_customers_df.empty:
            fig = px.bar(
                top_customers_df,
                x="customer_name",
                y="total_spend",
                title="Top Customers by Spend",
                color="total_spend",
                color_continuous_scale="Tealgrn",
            )
            fig.update_layout(xaxis_title="Customer", yaxis_title="Total Spend")
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("No top-customer spend data available.")

    insights = []
    if not revenue_destination_df.empty:
        top_dest = revenue_destination_df.iloc[0]
        insights.append(f"Top revenue destination is {top_dest['destination']} (${float(top_dest['revenue']):,.2f}).")
    if not top_customers_df.empty:
        top_cust = top_customers_df.iloc[0]
        insights.append(f"Highest-spend customer is {top_cust['customer_name']} (${float(top_cust['total_spend']):,.2f}).")
    if not low_rated_hotels_df.empty:
        low_hotel = low_rated_hotels_df.iloc[0]
        insights.append(
            f"Lowest-rated hotel is {low_hotel['hotel_name']} in {low_hotel['destination']} (rating {float(low_hotel['avg_rating']):.2f})."
        )

    if insights:
        st.markdown("### Key Insights")
        for item in insights:
            st.write(f"- {item}")

with tabs[1]:
    st.subheader("Q11. Booking and Revenue Intelligence")
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        fig = px.bar(
            bookings_df,
            x="destination",
            y="bookings",
            title="Q11: Bookings per Destination",
            color="bookings",
            color_continuous_scale="sunset",
        )
        fig.update_layout(xaxis_title="Destination", yaxis_title="Bookings")
        st.plotly_chart(fig, width="stretch")

    with chart_col2:
        fig = px.line(
            monthly_df,
            x="month",
            y="bookings",
            title="Q11: Monthly Booking Trend",
            markers=True,
        )
        fig.update_layout(xaxis_title="Month", yaxis_title="Bookings")
        st.plotly_chart(fig, width="stretch")

    chart_col3, chart_col4 = st.columns(2)
    with chart_col3:
        if not transport_df.empty:
            fig = px.pie(
                transport_df,
                names="transport_type",
                values="count",
                hole=0.45,
                title="Q11: Transport Type Mix",
                color_discrete_sequence=px.colors.qualitative.Bold,
            )
            st.plotly_chart(fig, width="stretch")
        else:
            st.warning("No transport data in JSON cache. Skipping transport distribution chart.")

    with chart_col4:
        fig = px.bar(
            revenue_df,
            x="payment_method",
            y="revenue",
            title="Q11: Revenue by Payment Method",
            color="payment_method",
            color_discrete_sequence=px.colors.qualitative.Safe,
        )
        fig.update_layout(xaxis_title="Payment Method", yaxis_title="Revenue")
        st.plotly_chart(fig, width="stretch")

    if not payment_trend_df.empty:
        fig = px.area(
            payment_trend_df,
            x="month",
            y="revenue",
            title="Q11: Monthly Revenue Trend",
        )
        fig.update_layout(xaxis_title="Month", yaxis_title="Revenue")
        st.plotly_chart(fig, width="stretch")

with tabs[2]:
    st.subheader("Q12. Customer Ratings and Feedback Dashboard")
    perf_col1, perf_col2 = st.columns(2)

    with perf_col1:
        fig = px.scatter(
            performance_df,
            x="avg_payment",
            y="avg_rating",
            size="trips",
            color="destination",
            hover_data=["hotel_name", "feedback_count"],
            title="Q12: Avg Spend vs Avg Rating by Destination/Hotel",
        )
        fig.update_layout(xaxis_title="Average Payment", yaxis_title="Average Rating")
        st.plotly_chart(fig, width="stretch")

    with perf_col2:
        if not low_rated_hotels_df.empty:
            fig = px.bar(
                low_rated_hotels_df,
                x="hotel_name",
                y="avg_rating",
                color="destination",
                title="Q12: Lowest Rated Hotels (Needs Attention)",
            )
            fig.update_layout(xaxis_title="Hotel", yaxis_title="Average Rating")
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("No rated hotels found for this filter selection.")

    fig = px.line(
        rating_trend_df,
        x="month",
        y="avg_rating",
        title="Q12: Monthly Average Feedback Rating",
        markers=True,
    )
    fig.update_layout(xaxis_title="Month", yaxis_title="Average Rating")
    st.plotly_chart(fig, width="stretch")

    st.subheader("Q12. Destination-Hotel Performance Table")
    st.dataframe(performance_df, width="stretch")

with tabs[3]:
    st.subheader("Operations")
    ops_col1, ops_col2 = st.columns(2)

    with ops_col1:
        fig = px.bar(
            status_df,
            x="destination",
            y="count",
            color="status",
            barmode="group",
            title="Q12: Planned vs Completed Trips by Destination",
        )
        fig.update_layout(xaxis_title="Destination", yaxis_title="Trips")
        st.plotly_chart(fig, width="stretch")

    with ops_col2:
        if not activity_spend_df.empty:
            fig = px.funnel(
                activity_spend_df,
                x="activity_spend",
                y="destination",
                title="Activity/Attraction Spend by Destination",
            )
            fig.update_layout(xaxis_title="Activity Spend", yaxis_title="Destination")
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("No activity/attraction spend data found.")

    if not top_customers_df.empty:
        st.subheader("Top Customers (Operational Focus)")
        st.dataframe(top_customers_df, width="stretch")
