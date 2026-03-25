# Enterprise Data Management - Assignment 1 Solutions

## Problem Statement Coverage
This document answers all questions from the assignment PDF in a systematic format.

## Assumptions and Notes
1. Database name used: SPTours_Database.
2. In your current implementation, the table SPTours_Attractions_Table appears to be used in place of SP_tours_Tour_Activities_Table from the PDF.
3. Question 6 requires SPTours_Transport_Bookings_Table to exist. If Question 5 is executed first (DROP table), recreate Transport Bookings before running Question 6.

---

## SECTION-1 SQL Solutions

### Q1. Create all eight table structures and import data from Excel
Use the following SQL for table creation.

```sql
CREATE DATABASE IF NOT EXISTS SPTours_Database;
USE SPTours_Database;

CREATE TABLE SPTours_Customers_Table (
    customer_id   INT          NOT NULL AUTO_INCREMENT,
    first_name    VARCHAR(50)  NOT NULL,
    last_name     VARCHAR(50)  NOT NULL,
    email         VARCHAR(100) NOT NULL UNIQUE,
    phone_number  VARCHAR(15),
    address       VARCHAR(255),
    PRIMARY KEY (customer_id)
);

CREATE TABLE SPTours_Travel_Plans_Table (
    travel_plan_id INT          NOT NULL AUTO_INCREMENT,
    customer_id    INT          NOT NULL,
    destination    VARCHAR(100) NOT NULL,
    start_date     DATE         NOT NULL,
    end_date       DATE         NOT NULL,
    status         VARCHAR(20)  DEFAULT 'Planned',
    PRIMARY KEY (travel_plan_id),
    CONSTRAINT fk_travelplan_customer
        FOREIGN KEY (customer_id)
        REFERENCES SPTours_Customers_Table (customer_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE TABLE SPTours_Hotel_Bookings_Table (
    booking_id     INT          NOT NULL AUTO_INCREMENT,
    hotel_name     VARCHAR(100) NOT NULL,
    travel_plan_id INT          NOT NULL,
    check_in_date  DATE         NOT NULL,
    check_out_date DATE         NOT NULL,
    room_type      VARCHAR(50),
    PRIMARY KEY (booking_id),
    CONSTRAINT fk_hotelbooking_travelplan
        FOREIGN KEY (travel_plan_id)
        REFERENCES SPTours_Travel_Plans_Table (travel_plan_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE TABLE SPTours_Transport_Bookings_Table (
    booking_id      INT          NOT NULL AUTO_INCREMENT,
    travel_plan_id  INT          NOT NULL,
    transport_type  VARCHAR(50)  NOT NULL,
    departure_date  DATE         NOT NULL,
    return_date     DATE,
    details         VARCHAR(255),
    PRIMARY KEY (booking_id),
    CONSTRAINT fk_transportbooking_travelplan
        FOREIGN KEY (travel_plan_id)
        REFERENCES SPTours_Travel_Plans_Table (travel_plan_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE TABLE SPTours_Payments_Table (
    payment_id     INT             NOT NULL AUTO_INCREMENT,
    travel_plan_id INT             NOT NULL,
    amount         DECIMAL(10, 2)  NOT NULL,
    payment_date   DATE            NOT NULL,
    payment_method VARCHAR(50),
    PRIMARY KEY (payment_id),
    CONSTRAINT fk_payment_travelplan
        FOREIGN KEY (travel_plan_id)
        REFERENCES SPTours_Travel_Plans_Table (travel_plan_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE TABLE SPTours_Guides_Table (
    guide_id     INT          NOT NULL AUTO_INCREMENT,
    first_name   VARCHAR(50)  NOT NULL,
    last_name    VARCHAR(50)  NOT NULL,
    languages    VARCHAR(100),
    available    ENUM('Yes', 'No') DEFAULT 'Yes',
    rating       FLOAT        DEFAULT 0.0,
    PRIMARY KEY (guide_id)
);

/* PDF mentions SP_tours_Tour_Activities_Table.
   If your implementation uses SPTours_Attractions_Table, use that instead. */
CREATE TABLE SP_tours_Tour_Activities_Table (
    activity_id     INT            NOT NULL AUTO_INCREMENT,
    travel_plan_id  INT            NOT NULL,
    description     VARCHAR(255),
    date            DATE,
    cost            DECIMAL(10,2)  DEFAULT 0.00,
    PRIMARY KEY (activity_id),
    CONSTRAINT fk_activity_travelplan
        FOREIGN KEY (travel_plan_id)
        REFERENCES SPTours_Travel_Plans_Table (travel_plan_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE TABLE SPTours_Customer_Feedback (
    feedback_id    INT  NOT NULL AUTO_INCREMENT,
    customer_id    INT  NOT NULL,
    travel_plan_id INT  NOT NULL,
    comments       TEXT,
    rating         INT CHECK (rating BETWEEN 1 AND 5),
    PRIMARY KEY (feedback_id),
    CONSTRAINT fk_feedback_customer
        FOREIGN KEY (customer_id)
        REFERENCES SPTours_Customers_Table (customer_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_feedback_travelplan
        FOREIGN KEY (travel_plan_id)
        REFERENCES SPTours_Travel_Plans_Table (travel_plan_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);
```

Excel import can be done using your Python script file import_sptours_data.py.

### Q2. Add guide_id to Travel Plans and set as foreign key
```sql
ALTER TABLE SPTours_Travel_Plans_Table
ADD COLUMN guide_id INT NULL,
ADD CONSTRAINT fk_travelplan_guide
    FOREIGN KEY (guide_id)
    REFERENCES SPTours_Guides_Table (guide_id)
    ON DELETE SET NULL
    ON UPDATE CASCADE;
```

### Q3. Retrieve planned trips with destination and hotel details
```sql
SELECT
    tp.destination,
    tp.start_date,
    tp.end_date,
    hb.hotel_name,
    hb.room_type
FROM SPTours_Travel_Plans_Table tp
JOIN SPTours_Hotel_Bookings_Table hb
    ON tp.travel_plan_id = hb.travel_plan_id
WHERE tp.status = 'Planned';
```

### Q4. Update travel plan status to Completed for travel_plan_id = 10
```sql
UPDATE SPTours_Travel_Plans_Table
SET status = 'Completed'
WHERE travel_plan_id = 10;
```

### Q5. Permanently remove Transport Bookings table
```sql
DROP TABLE IF EXISTS SPTours_Transport_Bookings_Table;
```

### Q6. Detailed itinerary for customer_id = 5 (multi-table join)
```sql
SELECT
    c.customer_id,
    c.first_name,
    c.last_name,
    c.email,
    c.phone_number,
    tp.travel_plan_id,
    tp.destination,
    tp.start_date,
    tp.end_date,
    hb.hotel_name,
    hb.room_type,
    tb.transport_type,
    tb.departure_date,
    tb.return_date,
    p.amount AS payment_amount,
    p.payment_method,
    p.payment_date
FROM SPTours_Customers_Table c
JOIN SPTours_Travel_Plans_Table tp
    ON c.customer_id = tp.customer_id
LEFT JOIN SPTours_Hotel_Bookings_Table hb
    ON tp.travel_plan_id = hb.travel_plan_id
LEFT JOIN SPTours_Transport_Bookings_Table tb
    ON tp.travel_plan_id = tb.travel_plan_id
LEFT JOIN SPTours_Payments_Table p
    ON tp.travel_plan_id = p.travel_plan_id
WHERE c.customer_id = 5
ORDER BY tp.start_date, p.payment_date;
```

### Q7. Total amount spent by destination
```sql
SELECT
    tp.destination,
    SUM(p.amount) AS total_amount_spent
FROM SPTours_Travel_Plans_Table tp
JOIN SPTours_Payments_Table p
    ON tp.travel_plan_id = p.travel_plan_id
GROUP BY tp.destination
ORDER BY total_amount_spent DESC;
```

### Q8. List hotels with no payments (no successful booking/payment linkage)
```sql
SELECT DISTINCT hb.hotel_name
FROM SPTours_Hotel_Bookings_Table hb
LEFT JOIN SPTours_Payments_Table p
    ON hb.travel_plan_id = p.travel_plan_id
WHERE p.payment_id IS NULL;
```

### Q9. Set availability to No for English-speaking guides
```sql
UPDATE SPTours_Guides_Table
SET available = 'No'
WHERE languages LIKE '%English%';
```

### Q10. Add payment_details column in Payments table
```sql
ALTER TABLE SPTours_Payments_Table
ADD COLUMN payment_details VARCHAR(255) NULL;
```

---

## SECTION-2 BI Visualization Solutions

### Q11. Python website visualizations for bookings and insights
Instead of Power BI/Tableau, implemented a Python web app using:
1. Backend and UI: Streamlit.
2. Database connectivity: SQLAlchemy + PyMySQL.
3. Charts: Plotly Express.

Implementation flow:
1. Connect to MySQL (SPTours_Database).
2. Pull data once and store table snapshots as JSON files in `sptours_dashboard/data_cache/`.
3. Load JSON files into pandas DataFrames.
4. Render interactive charts and KPI cards from JSON data on a web page.

Minimum visuals to satisfy expected outcome:
1. Bookings per destination (bar chart).
2. Monthly bookings trend (line chart using start_date month).
3. Transport type distribution (pie or donut chart).
4. Revenue by payment method (bar chart).
5. KPI cards: total bookings, total revenue, average feedback rating, unique customers.

SQL query set for Q11:
```sql
-- Bookings per destination
SELECT destination, COUNT(*) AS bookings
FROM SPTours_Travel_Plans_Table
GROUP BY destination
ORDER BY bookings DESC;

-- Monthly booking trend
SELECT DATE_FORMAT(start_date, '%Y-%m') AS month, COUNT(*) AS bookings
FROM SPTours_Travel_Plans_Table
GROUP BY DATE_FORMAT(start_date, '%Y-%m')
ORDER BY month;

-- Transport type distribution
SELECT transport_type, COUNT(*) AS cnt
FROM SPTours_Transport_Bookings_Table
GROUP BY transport_type;

-- Revenue by payment method
SELECT payment_method, SUM(amount) AS revenue
FROM SPTours_Payments_Table
GROUP BY payment_method
ORDER BY revenue DESC;

-- KPI values
SELECT
  (SELECT COUNT(*) FROM SPTours_Travel_Plans_Table) AS total_bookings,
  (SELECT COALESCE(SUM(amount),0) FROM SPTours_Payments_Table) AS total_revenue,
  (SELECT ROUND(AVG(rating),2) FROM SPTours_Customer_Feedback) AS avg_rating,
  (SELECT COUNT(DISTINCT customer_id) FROM SPTours_Customers_Table) AS unique_customers;
```

### Q12. Python dashboard for ratings and feedback correlation
Create a multi-section website dashboard in Streamlit:
1. Customer Experience section:
    destination-hotel table with avg rating, feedback count, and avg spend.
2. Operations section:
    destination-wise planned vs completed trips, plus monthly avg rating trend.
3. Executive Summary section:
    top destinations by revenue, low-rated hotels, and feedback sentiment highlights.

Core correlation query for destination and hotel performance:
```sql
SELECT
     tp.destination,
     hb.hotel_name,
     ROUND(AVG(cf.rating), 2) AS avg_rating,
     COUNT(cf.feedback_id) AS feedback_count,
     ROUND(AVG(p.amount), 2) AS avg_payment
FROM SPTours_Travel_Plans_Table tp
LEFT JOIN SPTours_Hotel_Bookings_Table hb
     ON tp.travel_plan_id = hb.travel_plan_id
LEFT JOIN SPTours_Customer_Feedback cf
     ON tp.travel_plan_id = cf.travel_plan_id
LEFT JOIN SPTours_Payments_Table p
     ON tp.travel_plan_id = p.travel_plan_id
GROUP BY tp.destination, hb.hotel_name
ORDER BY avg_rating DESC, avg_payment DESC;
```

Filters to include in website:
1. Destination.
2. Hotel name.
3. Date range.
4. Payment method.

Expected business insights from dashboard:
1. Which destinations generate highest booking volume and revenue.
2. Which hotels are associated with lower ratings and need intervention.
3. How customer satisfaction trends change over time.
4. Which payment methods and destination combinations contribute most revenue.

Deployment approach (website delivery):
1. Local run:
    - Install dependencies from requirements.txt.
    - Run: `streamlit run app.py` from the sptours_dashboard folder.
2. Cloud hosting options: Streamlit Community Cloud, Render, or Railway.
3. Environment variables for security: `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`.

Static website deployment (GitHub Pages / Netlify compatible):
1. A static dashboard is created under `docs/` using HTML + CSS + JavaScript + Plotly.
2. It consumes cached JSON files from `docs/data/` (copied from `sptours_dashboard/data_cache/`).
3. It retains the same insights/charts/KPIs as the Streamlit dashboard sections:
    - Executive Summary
    - Q11 Booking and Revenue
    - Q12 Ratings and Feedback
    - Operations
4. GitHub Pages deployment steps:
    - Push repository to GitHub.
    - Open repository Settings -> Pages.
    - Source: Deploy from branch.
    - Branch: `main`, folder: `/docs`.
    - Save and use the generated GitHub Pages URL.

Suggested project structure:
```text
sptours_dashboard/
  app.py
  db.py
  queries.py
  requirements.txt
```

Sample requirements.txt:
```text
streamlit
pandas
sqlalchemy
pymysql
plotly
```

Implemented files in this submission:
1. `sptours_dashboard/app.py`
2. `sptours_dashboard/db.py`
3. `sptours_dashboard/queries.py`
4. `sptours_dashboard/requirements.txt`
5. `docs/index.html`
6. `docs/styles.css`
7. `docs/app.js`
8. `docs/data/*.json`
9. `docs/.nojekyll`

JSON cache behavior implemented:
1. On first run, dashboard pulls data from MySQL and writes JSON files to `sptours_dashboard/data_cache/`.
2. Subsequent chart rendering and filtering are performed from JSON files only.
3. A sidebar button `Refresh JSON Cache From Database` is provided to manually re-sync cache.

Power BI-like enhancements implemented:
1. Tabbed layout: Executive Summary, Q11 Booking and Revenue, Q12 Ratings and Feedback, Operations.
2. Extended KPI strip: completion rate, completed trips, revenue per booking, feedback coverage.    
3. Additional visuals: revenue share treemap, top customers by spend, monthly revenue trend, lowest-rated hotels, and activity/attraction spend by destination.
4. Insight summary statements auto-generated from current filtered data.
---

## Optional Validation Queries (Post-Execution)

```sql
-- Validate status update
SELECT travel_plan_id, status
FROM SPTours_Travel_Plans_Table
WHERE travel_plan_id = 10;

-- Validate guide availability update
SELECT guide_id, first_name, last_name, languages, available
FROM SPTours_Guides_Table
WHERE languages LIKE '%English%';

-- Validate new payment_details column exists
SHOW COLUMNS FROM SPTours_Payments_Table LIKE 'payment_details';
```