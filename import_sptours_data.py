import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError

# -----------------------------
# Edit credentials here
# -----------------------------
DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "Abhis@feb14",
    "database": "SPTours_Database",
}

# If True, script truncates all target tables before inserting new rows.
# Keep False if you want to append only.
TRUNCATE_BEFORE_INSERT = False

# Excel file name -> target MySQL table
FILE_TO_TABLE = {
    "SPTours_Customers.xlsx": "SPTours_Customers_Table",
    "SPTours_Travel_Plans.xlsx": "SPTours_Travel_Plans_Table",
    "SPTours_Hotel_Bookings.xlsx": "SPTours_Hotel_Bookings_Table",
    "SPTours_Transport_Bookings.xlsx": "SPTours_Transport_Bookings_Table",
    "SPTours_Payments.xlsx": "SPTours_Payments_Table",
    "SPTours_Guides.xlsx": "SPTours_Guides_Table",
    "SPTours_Attractions.xlsx": "SPTours_Attractions_Table",
    "SPTours_Customer_Feedback.xlsx": "SPTours_Customer_Feedback",
}

# Insert order follows FK dependencies.
INSERT_ORDER = [
    "SPTours_Customers_Table",
    "SPTours_Travel_Plans_Table",
    "SPTours_Hotel_Bookings_Table",
    "SPTours_Transport_Bookings_Table",
    "SPTours_Payments_Table",
    "SPTours_Guides_Table",
    "SPTours_Attractions_Table",
    "SPTours_Customer_Feedback",
]

DATE_COLUMNS = {
    "SPTours_Travel_Plans_Table": ["start_date", "end_date"],
    "SPTours_Hotel_Bookings_Table": ["check_in_date", "check_out_date"],
    "SPTours_Transport_Bookings_Table": ["departure_date", "return_date"],
    "SPTours_Payments_Table": ["payment_date"],
}

NUMERIC_COLUMNS = {
    "SPTours_Payments_Table": ["amount"],
    "SPTours_Attractions_Table": ["entry_fee"],
    "SPTours_Customer_Feedback": ["rating"],
    "SPTours_Guides_Table": ["rating"],
}


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = [str(c).strip().lower() for c in df.columns]
    return df


def normalize_values(df: pd.DataFrame, table: str) -> pd.DataFrame:
    df = df.dropna(how="all")

    for col in DATE_COLUMNS.get(table, []):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce").dt.date

    for col in NUMERIC_COLUMNS.get(table, []):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if table == "SPTours_Guides_Table" and "available" in df.columns:
        df["available"] = (
            df["available"]
            .astype(str)
            .str.strip()
            .str.title()
            .replace({"Nan": None, "": None})
        )

    # Convert pandas NaN/NaT to None for cleaner SQL inserts.
    return df.where(pd.notnull(df), None)


def get_engine() -> object:
    conn_url = URL.create(
        drivername="mysql+pymysql",
        username=DB_CONFIG["user"],
        password=DB_CONFIG["password"],
        host=DB_CONFIG["host"],
        port=DB_CONFIG["port"],
        database=DB_CONFIG["database"],
    )
    return create_engine(conn_url, future=True)


def truncate_tables(engine) -> None:
    reverse_order = list(reversed(INSERT_ORDER))
    with engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        for table in reverse_order:
            conn.execute(text(f"TRUNCATE TABLE {table}"))
            print(f"Truncated: {table}")
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))


def import_data() -> None:
    base_dir = Path(__file__).resolve().parent
    table_to_file = {table: file_name for file_name, table in FILE_TO_TABLE.items()}

    engine = get_engine()
    inspector = inspect(engine)

    if TRUNCATE_BEFORE_INSERT:
        truncate_tables(engine)

    for table in INSERT_ORDER:
        file_name = table_to_file.get(table)
        if not file_name:
            print(f"Skipped {table}: no source file mapping found")
            continue

        file_path = base_dir / file_name
        if not file_path.exists():
            print(f"Skipped {table}: missing file {file_path.name}")
            continue

        print(f"Reading {file_path.name} for {table}...")
        df = pd.read_excel(file_path, engine="openpyxl")
        df = normalize_columns(df)
        df = normalize_values(df, table)

        db_columns = [col["name"].lower() for col in inspector.get_columns(table)]
        insert_columns = [c for c in df.columns if c in db_columns]

        if not insert_columns:
            print(f"Skipped {table}: no matching columns with database")
            continue

        # Avoid conflicts when id columns are empty and auto-generated.
        auto_id_cols = {"customer_id", "travel_plan_id", "booking_id", "payment_id", "guide_id", "attraction_id", "feedback_id"}
        for id_col in auto_id_cols:
            if id_col in insert_columns and df[id_col].isna().all():
                insert_columns.remove(id_col)

        final_df = df[insert_columns]

        if final_df.empty:
            print(f"No rows to insert into {table}")
            continue

        final_df.to_sql(
            name=table,
            con=engine,
            if_exists="append",
            index=False,
            chunksize=500,
            method="multi",
        )
        print(f"Inserted {len(final_df)} row(s) into {table}")

    print("Import completed.")


if __name__ == "__main__":
    try:
        import_data()
    except SQLAlchemyError as err:
        print("Database error:", err)
    except Exception as err:
        print("Unexpected error:", err)
