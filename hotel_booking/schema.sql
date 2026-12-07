DROP TABLE IF EXISTS bookings;

CREATE TABLE bookings (
    booking_id SERIAL PRIMARY KEY,
    room_number VARCHAR(10) NOT NULL,
    customer_name VARCHAR(100) NOT NULL,
    contact_info VARCHAR(100) NOT NULL,
    check_in_date DATE NOT NULL,
    check_out_date DATE NOT NULL,
    room_type VARCHAR(50) DEFAULT 'Standard Room',
    status VARCHAR(20) DEFAULT 'Confirmed'
);

INSERT INTO bookings (booking_id, room_number, customer_name, contact_info, check_in_date, check_out_date, room_type, status)
VALUES
    (101, '201', 'John Doe', 'john@example.com', '2025-12-18', '2025-12-20', 'Deluxe Double', 'Confirmed'),
    (102, '305', 'Jane Smith', 'jane@example.com', '2025-12-22', '2025-12-25', 'Single Room', 'Confirmed'),
    (103, '102', 'Alice Wang', '0912-345-678', '2026-01-05', '2026-01-08', 'Twin Room', 'Checked-in');

SELECT setval('bookings_booking_id_seq', (SELECT MAX(booking_id) FROM bookings));
