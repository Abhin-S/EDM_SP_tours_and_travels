from pathlib import Path

import pandas as pd
from sqlalchemy import text


CACHE_DIR = Path(__file__).resolve().parent / "data_cache"

TABLES = {
    "customers": ["SPTours_Customers_Table"],
    "travel_plans": ["SPTours_Travel_Plans_Table"],
    "hotel_bookings": ["SPTours_Hotel_Bookings_Table"],
    "transport_bookings": ["SPTours_Transport_Bookings_Table"],
    "payments": ["SPTours_Payments_Table"],
    "guides": ["SPTours_Guides_Table"],
    "feedback": ["SPTours_Customer_Feedback"],
    # Supports either table naming used in your assignment/workspace.
    "tour_activities": ["SP_tours_Tour_Activities_Table", "SPTours_Attractions_Table"],
}

DATE_COLUMNS = {
    "travel_plans": ["start_date", "end_date"],
    "hotel_bookings": ["check_in_date", "check_out_date"],
    "transport_bookings": ["departure_date", "return_date"],
    "payments": ["payment_date"],
    "tour_activities": ["date"],
}


def _cache_file(table_key):
    return CACHE_DIR / f"{table_key}.json"


def _read_first_available_table(engine, candidates):
    last_error = None
    for table_name in candidates:
        try:
            return pd.read_sql(text(f"SELECT * FROM {table_name}"), engine)
        except Exception as err:
            last_error = err
            continue
    if last_error:
        raise last_error
    return pd.DataFrame()


def cache_available():
    required = ["travel_plans", "hotel_bookings", "payments", "feedback", "customers"]
    return all(_cache_file(name).exists() for name in required)


def export_data_to_json(engine):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    for key, table_candidates in TABLES.items():
        try:
            df = _read_first_available_table(engine, table_candidates)
        except Exception:
            # Keep transport bookings optional because table may be dropped for Q5.
            if key == "transport_bookings":
                df = pd.DataFrame(columns=["travel_plan_id", "transport_type"])
            # Keep activities optional because some setups use attractions instead.
            elif key == "tour_activities":
                df = pd.DataFrame(columns=["travel_plan_id", "description", "date", "cost"])
            else:
                raise

        for col in DATE_COLUMNS.get(key, []):
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors="coerce")

        df.to_json(_cache_file(key), orient="records", date_format="iso", indent=2)


def load_cached_data():
    data = {}
    for key in TABLES:
        path = _cache_file(key)
        if path.exists():
            df = pd.read_json(path)
        else:
            df = pd.DataFrame()

        for col in DATE_COLUMNS.get(key, []):
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors="coerce")

        data[key] = df
    return data


def get_filter_options(data):
    tp = data["travel_plans"]
    hb = data["hotel_bookings"]
    pay = data["payments"]

    min_date = tp["start_date"].min().date() if "start_date" in tp.columns and not tp.empty else None
    max_date = tp["start_date"].max().date() if "start_date" in tp.columns and not tp.empty else None

    return {
        "destinations": sorted(tp["destination"].dropna().unique().tolist()) if "destination" in tp.columns else [],
        "hotels": sorted(hb["hotel_name"].dropna().unique().tolist()) if "hotel_name" in hb.columns else [],
        "payment_methods": sorted(pay["payment_method"].dropna().unique().tolist()) if "payment_method" in pay.columns else [],
        "min_date": min_date,
        "max_date": max_date,
    }


def _filtered_data(data, filters=None):
    filters = filters or {}

    tp = data["travel_plans"].copy()
    hb = data["hotel_bookings"].copy()
    pay = data["payments"].copy()
    fb = data["feedback"].copy()
    tb = data["transport_bookings"].copy()

    if "travel_plan_id" not in tp.columns:
        return {"tp": tp, "hb": hb, "pay": pay, "fb": fb, "tb": tb}

    if filters.get("destinations") and "destination" in tp.columns:
        tp = tp[tp["destination"].isin(filters["destinations"])]

    if filters.get("start_date") and "start_date" in tp.columns:
        tp = tp[tp["start_date"] >= pd.to_datetime(filters["start_date"])]

    if filters.get("end_date") and "start_date" in tp.columns:
        tp = tp[tp["start_date"] <= pd.to_datetime(filters["end_date"])]

    valid_ids = set(tp["travel_plan_id"].dropna().tolist())

    if filters.get("hotels") and "travel_plan_id" in hb.columns and "hotel_name" in hb.columns:
        hotel_ids = set(hb[hb["hotel_name"].isin(filters["hotels"])]["travel_plan_id"].dropna().tolist())
        valid_ids = valid_ids.intersection(hotel_ids)

    if filters.get("payment_methods") and "travel_plan_id" in pay.columns and "payment_method" in pay.columns:
        pay_ids = set(pay[pay["payment_method"].isin(filters["payment_methods"])]["travel_plan_id"].dropna().tolist())
        valid_ids = valid_ids.intersection(pay_ids)

    tp = tp[tp["travel_plan_id"].isin(valid_ids)]
    hb = hb[hb["travel_plan_id"].isin(valid_ids)] if "travel_plan_id" in hb.columns else hb
    pay = pay[pay["travel_plan_id"].isin(valid_ids)] if "travel_plan_id" in pay.columns else pay
    fb = fb[fb["travel_plan_id"].isin(valid_ids)] if "travel_plan_id" in fb.columns else fb
    tb = tb[tb["travel_plan_id"].isin(valid_ids)] if "travel_plan_id" in tb.columns else tb

    return {"tp": tp, "hb": hb, "pay": pay, "fb": fb, "tb": tb}


def get_kpis(data, filters=None):
    f = _filtered_data(data, filters)
    tp = f["tp"]
    pay = f["pay"]
    fb = f["fb"]

    total_bookings = int(tp["travel_plan_id"].nunique()) if "travel_plan_id" in tp.columns else 0
    total_revenue = float(pay["amount"].sum()) if "amount" in pay.columns and not pay.empty else 0.0
    avg_rating = float(fb["rating"].mean()) if "rating" in fb.columns and not fb.empty else 0.0
    unique_customers = int(tp["customer_id"].nunique()) if "customer_id" in tp.columns else 0
    completed_trips = 0
    if "status" in tp.columns and not tp.empty:
        completed_trips = int(tp[tp["status"].astype(str).str.lower() == "completed"]["travel_plan_id"].nunique())

    feedback_coverage = 0.0
    if "travel_plan_id" in fb.columns and total_bookings:
        feedback_coverage = float(fb["travel_plan_id"].nunique()) / total_bookings * 100.0

    revenue_per_booking = (total_revenue / total_bookings) if total_bookings else 0.0
    completion_rate = (completed_trips / total_bookings * 100.0) if total_bookings else 0.0

    return {
        "total_bookings": total_bookings,
        "total_revenue": round(total_revenue, 2),
        "avg_rating": round(avg_rating, 2),
        "unique_customers": unique_customers,
        "completed_trips": completed_trips,
        "completion_rate": round(completion_rate, 2),
        "feedback_coverage": round(feedback_coverage, 2),
        "revenue_per_booking": round(revenue_per_booking, 2),
    }


def get_bookings_by_destination(data, filters=None):
    tp = _filtered_data(data, filters)["tp"]
    if tp.empty or "destination" not in tp.columns:
        return pd.DataFrame(columns=["destination", "bookings"])
    return (
        tp.groupby("destination", as_index=False)["travel_plan_id"]
        .nunique()
        .rename(columns={"travel_plan_id": "bookings"})
        .sort_values("bookings", ascending=False)
    )


def get_monthly_bookings(data, filters=None):
    tp = _filtered_data(data, filters)["tp"]
    if tp.empty or "start_date" not in tp.columns:
        return pd.DataFrame(columns=["month", "bookings"])
    temp = tp.copy()
    temp["month"] = temp["start_date"].dt.strftime("%Y-%m")
    return (
        temp.groupby("month", as_index=False)["travel_plan_id"]
        .nunique()
        .rename(columns={"travel_plan_id": "bookings"})
        .sort_values("month")
    )


def get_transport_distribution(data, filters=None):
    tb = _filtered_data(data, filters)["tb"]
    if tb.empty or "transport_type" not in tb.columns:
        return pd.DataFrame(columns=["transport_type", "count"])
    return (
        tb.groupby("transport_type", as_index=False)
        .size()
        .rename(columns={"size": "count"})
        .sort_values("count", ascending=False)
    )


def get_revenue_by_payment_method(data, filters=None):
    pay = _filtered_data(data, filters)["pay"]
    if pay.empty or "payment_method" not in pay.columns:
        return pd.DataFrame(columns=["payment_method", "revenue"])
    return (
        pay.groupby("payment_method", as_index=False)["amount"]
        .sum()
        .rename(columns={"amount": "revenue"})
        .sort_values("revenue", ascending=False)
    )


def get_destination_hotel_performance(data, filters=None):
    f = _filtered_data(data, filters)
    tp = f["tp"]
    hb = f["hb"]
    pay = f["pay"]
    fb = f["fb"]

    if tp.empty or hb.empty:
        return pd.DataFrame(columns=["destination", "hotel_name", "avg_rating", "feedback_count", "avg_payment", "trips"])

    plan_rating = fb.groupby("travel_plan_id")["rating"].mean().rename("plan_rating") if not fb.empty else pd.Series(dtype=float)
    feedback_count = fb.groupby("travel_plan_id").size().rename("plan_feedback_count") if not fb.empty else pd.Series(dtype=float)
    plan_payment = pay.groupby("travel_plan_id")["amount"].mean().rename("plan_payment") if not pay.empty else pd.Series(dtype=float)

    base = tp[["travel_plan_id", "destination"]].merge(
        hb[["travel_plan_id", "hotel_name"]], on="travel_plan_id", how="left"
    )
    base = base.join(plan_rating, on="travel_plan_id")
    base = base.join(feedback_count, on="travel_plan_id")
    base = base.join(plan_payment, on="travel_plan_id")

    result = (
        base.groupby(["destination", "hotel_name"], dropna=False, as_index=False)
        .agg(
            avg_rating=("plan_rating", "mean"),
            feedback_count=("plan_feedback_count", "sum"),
            avg_payment=("plan_payment", "mean"),
            trips=("travel_plan_id", "nunique"),
        )
        .fillna({"feedback_count": 0})
    )
    result["avg_rating"] = result["avg_rating"].round(2)
    result["avg_payment"] = result["avg_payment"].round(2)
    result["feedback_count"] = result["feedback_count"].astype(int)
    return result.sort_values(["avg_rating", "avg_payment"], ascending=[False, False])


def get_status_by_destination(data, filters=None):
    tp = _filtered_data(data, filters)["tp"]
    if tp.empty or "status" not in tp.columns:
        return pd.DataFrame(columns=["destination", "status", "count"])
    return (
        tp.groupby(["destination", "status"], as_index=False)
        .size()
        .rename(columns={"size": "count"})
    )


def get_rating_trend(data, filters=None):
    f = _filtered_data(data, filters)
    tp = f["tp"]
    fb = f["fb"]
    if tp.empty or fb.empty or "start_date" not in tp.columns:
        return pd.DataFrame(columns=["month", "avg_rating"])

    temp = tp[["travel_plan_id", "start_date"]].merge(
        fb[["travel_plan_id", "rating"]], on="travel_plan_id", how="left"
    )
    temp = temp.dropna(subset=["rating"])
    if temp.empty:
        return pd.DataFrame(columns=["month", "avg_rating"])

    temp["month"] = temp["start_date"].dt.strftime("%Y-%m")
    result = temp.groupby("month", as_index=False)["rating"].mean().rename(columns={"rating": "avg_rating"})
    result["avg_rating"] = result["avg_rating"].round(2)
    return result.sort_values("month")


def get_revenue_by_destination(data, filters=None):
    f = _filtered_data(data, filters)
    tp = f["tp"]
    pay = f["pay"]
    if tp.empty or pay.empty:
        return pd.DataFrame(columns=["destination", "revenue"])

    merged = tp[["travel_plan_id", "destination"]].merge(
        pay[["travel_plan_id", "amount"]], on="travel_plan_id", how="inner"
    )
    if merged.empty:
        return pd.DataFrame(columns=["destination", "revenue"])

    return (
        merged.groupby("destination", as_index=False)["amount"]
        .sum()
        .rename(columns={"amount": "revenue"})
        .sort_values("revenue", ascending=False)
    )


def get_top_customers_by_spend(data, filters=None, limit=5):
    f = _filtered_data(data, filters)
    tp = f["tp"]
    pay = f["pay"]
    cust = data["customers"].copy()
    if tp.empty or pay.empty or cust.empty:
        return pd.DataFrame(columns=["customer_id", "customer_name", "total_spend", "trips"])

    spend = tp[["travel_plan_id", "customer_id"]].merge(
        pay[["travel_plan_id", "amount"]], on="travel_plan_id", how="inner"
    )
    if spend.empty:
        return pd.DataFrame(columns=["customer_id", "customer_name", "total_spend", "trips"])

    summary = (
        spend.groupby("customer_id", as_index=False)
        .agg(total_spend=("amount", "sum"), trips=("travel_plan_id", "nunique"))
        .sort_values("total_spend", ascending=False)
    )

    if "first_name" in cust.columns and "last_name" in cust.columns:
        cust["customer_name"] = (cust["first_name"].astype(str) + " " + cust["last_name"].astype(str)).str.strip()
    else:
        cust["customer_name"] = cust.get("customer_id", "Unknown").astype(str)

    out = summary.merge(cust[["customer_id", "customer_name"]], on="customer_id", how="left")
    out["total_spend"] = out["total_spend"].round(2)
    return out[["customer_id", "customer_name", "total_spend", "trips"]].head(limit)


def get_payment_trend(data, filters=None):
    pay = _filtered_data(data, filters)["pay"]
    if pay.empty or "payment_date" not in pay.columns:
        return pd.DataFrame(columns=["month", "revenue"])
    temp = pay.copy()
    temp["month"] = pd.to_datetime(temp["payment_date"], errors="coerce").dt.strftime("%Y-%m")
    temp = temp.dropna(subset=["month"])
    if temp.empty:
        return pd.DataFrame(columns=["month", "revenue"])
    return (
        temp.groupby("month", as_index=False)["amount"]
        .sum()
        .rename(columns={"amount": "revenue"})
        .sort_values("month")
    )


def get_low_rated_hotels(data, filters=None, limit=10):
    perf = get_destination_hotel_performance(data, filters)
    if perf.empty:
        return pd.DataFrame(columns=["destination", "hotel_name", "avg_rating", "feedback_count", "trips"])

    eligible = perf[perf["feedback_count"] > 0].copy()
    if eligible.empty:
        return pd.DataFrame(columns=["destination", "hotel_name", "avg_rating", "feedback_count", "trips"])

    return eligible.sort_values(["avg_rating", "feedback_count"], ascending=[True, False]).head(limit)[
        ["destination", "hotel_name", "avg_rating", "feedback_count", "trips"]
    ]


def get_activity_cost_by_destination(data, filters=None):
    f = _filtered_data(data, filters)
    tp = f["tp"]
    act = data["tour_activities"].copy()
    if tp.empty or act.empty:
        return pd.DataFrame(columns=["destination", "activity_spend"])

    cost_col = None
    if "cost" in act.columns:
        cost_col = "cost"
    elif "entry_fee" in act.columns:
        cost_col = "entry_fee"

    if not cost_col or "travel_plan_id" not in act.columns:
        return pd.DataFrame(columns=["destination", "activity_spend"])

    merged = tp[["travel_plan_id", "destination"]].merge(
        act[["travel_plan_id", cost_col]], on="travel_plan_id", how="inner"
    )
    if merged.empty:
        return pd.DataFrame(columns=["destination", "activity_spend"])

    merged[cost_col] = pd.to_numeric(merged[cost_col], errors="coerce").fillna(0)
    return (
        merged.groupby("destination", as_index=False)[cost_col]
        .sum()
        .rename(columns={cost_col: "activity_spend"})
        .sort_values("activity_spend", ascending=False)
    )
