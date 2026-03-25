CREATE DATABASE IF NOT EXISTS SPTours_Database;
USE SPTours_Database;

/* Q1: Create tables */
CREATE TABLE IF NOT EXISTS SPTours_Customers_Table (
    customer_id   INT          NOT NULL AUTO_INCREMENT,
    first_name    VARCHAR(50)  NOT NULL,
    last_name     VARCHAR(50)  NOT NULL,
    email         VARCHAR(100) NOT NULL UNIQUE,
    phone_number  VARCHAR(15),
    address       VARCHAR(255),
    PRIMARY KEY (customer_id)
);

CREATE TABLE IF NOT EXISTS SPTours_Travel_Plans_Table (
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

CREATE TABLE IF NOT EXISTS SPTours_Hotel_Bookings_Table (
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

CREATE TABLE IF NOT EXISTS SPTours_Transport_Bookings_Table (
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

CREATE TABLE IF NOT EXISTS SPTours_Payments_Table (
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

CREATE TABLE IF NOT EXISTS SPTours_Guides_Table (
    guide_id     INT          NOT NULL AUTO_INCREMENT,
    first_name   VARCHAR(50)  NOT NULL,
    last_name    VARCHAR(50)  NOT NULL,
    languages    VARCHAR(100),
    available    ENUM('Yes', 'No') DEFAULT 'Yes',
    rating       FLOAT        DEFAULT 0.0,
    PRIMARY KEY (guide_id)
);

CREATE TABLE IF NOT EXISTS SP_tours_Tour_Activities_Table (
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

CREATE TABLE IF NOT EXISTS SPTours_Customer_Feedback (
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

/* Q2 */
ALTER TABLE SPTours_Travel_Plans_Table
ADD COLUMN IF NOT EXISTS guide_id INT NULL,
ADD CONSTRAINT fk_travelplan_guide
    FOREIGN KEY (guide_id)
    REFERENCES SPTours_Guides_Table (guide_id)
    ON DELETE SET NULL
    ON UPDATE CASCADE;

/* Q3 */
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

/* Q4 */
UPDATE SPTours_Travel_Plans_Table
SET status = 'Completed'
WHERE travel_plan_id = 10;

/* Q5 */
DROP TABLE IF EXISTS SPTours_Transport_Bookings_Table;

/* Q6: run this before Q5 or recreate transport table */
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

/* Q7 */
SELECT
    tp.destination,
    SUM(p.amount) AS total_amount_spent
FROM SPTours_Travel_Plans_Table tp
JOIN SPTours_Payments_Table p
    ON tp.travel_plan_id = p.travel_plan_id
GROUP BY tp.destination
ORDER BY total_amount_spent DESC;

/* Q8 */
SELECT DISTINCT hb.hotel_name
FROM SPTours_Hotel_Bookings_Table hb
LEFT JOIN SPTours_Payments_Table p
    ON hb.travel_plan_id = p.travel_plan_id
WHERE p.payment_id IS NULL;

/* Q9 */
UPDATE SPTours_Guides_Table
SET available = 'No'
WHERE languages LIKE '%English%';

/* Q10 */
ALTER TABLE SPTours_Payments_Table
ADD COLUMN IF NOT EXISTS payment_details VARCHAR(255) NULL;