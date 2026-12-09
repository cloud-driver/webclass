from datetime import datetime
from flask import Flask, redirect, render_template, request, url_for
import psycopg2
from psycopg2.extras import RealDictCursor

app = Flask(__name__)

# PostgreSQL 連線設定（請依本機環境修改）
DB_CONFIG = {
    "host": "localhost",
    "database": "hotel_db",
    "user": "justus581",
    "password": "",
    "port": "5432"
}

ROOMS = [
    ("101", "Single Room", 1000),
    ("102", "Double Room", 2000),
    ("103", "Deluxe Room", 5000),
    ("201", "Deluxe Double", 3500),
    ("305", "Single Room", 1200),
]
ROOM_MAP = {num: (rtype, price) for num, rtype, price in ROOMS}


def get_db_connection():
    return psycopg2.connect(**DB_CONFIG, cursor_factory=RealDictCursor)


# 首頁：歡迎頁面與訂房入口
@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


# 訂房頁面與送出訂房
@app.route("/booking", methods=["GET", "POST"])
def booking():
    error_message = None
    form_data = {
        "guest_name": "",
        "room_number": ROOMS[0][0],
        "check_in_date": "",
        "check_out_date": "",
        "contact_info": "",
    }

    if request.method == "POST":
        form_data = {
            "guest_name": request.form.get("guest_name", "").strip(),
            "room_number": request.form.get("room_number", "").strip(),
            "check_in_date": request.form.get("check_in_date", "").strip(),
            "check_out_date": request.form.get("check_out_date", "").strip(),
            "contact_info": request.form.get("contact_info", "").strip(),
        }

        guest_name = form_data["guest_name"]
        room_number = form_data["room_number"]
        check_in_str = form_data["check_in_date"]
        check_out_str = form_data["check_out_date"]
        contact_info = form_data["contact_info"]

        if not all([guest_name, room_number, check_in_str, check_out_str, contact_info]):
            error_message = "Please fill in all required fields."
        elif room_number not in ROOM_MAP:
            error_message = "Invalid room selected."
        else:
            try:
                check_in = datetime.strptime(check_in_str, "%Y-%m-%d").date()
                check_out = datetime.strptime(check_out_str, "%Y-%m-%d").date()
            except ValueError:
                error_message = "Invalid date format."
            else:
                if check_out <= check_in:
                    error_message = "Check-out date must be after check-in date."
                else:
                    room_type, _ = ROOM_MAP[room_number]
                    conn = get_db_connection()
                    cur = conn.cursor()
                    cur.execute(
                        """
                        SELECT booking_id FROM bookings
                        WHERE room_number = %s
                          AND status != 'Cancelled'
                          AND check_in_date < %s
                          AND check_out_date > %s
                        LIMIT 1;
                        """,
                        (room_number, check_out, check_in)
                    )
                    conflict = cur.fetchone()

                    if conflict is not None:
                        cur.close()
                        conn.close()
                        error_message = f"Room {room_number} ({room_type}) is already booked for the selected dates."
                    else:
                        cur.execute(
                            """
                            INSERT INTO bookings (
                                room_number, customer_name, contact_info,
                                check_in_date, check_out_date, room_type, status
                            )
                            VALUES (%s, %s, %s, %s, %s, %s, 'Confirmed')
                            RETURNING booking_id;
                            """,
                            (
                                room_number,
                                guest_name,
                                contact_info,
                                check_in,
                                check_out,
                                room_type,
                            )
                        )
                        new_booking_id = cur.fetchone()["booking_id"]
                        conn.commit()
                        cur.close()
                        conn.close()
                        return redirect(
                            url_for("booking_detail", booking_id=new_booking_id, booked=1)
                        )

    return render_template(
        "booking.html",
        rooms=ROOMS,
        form_data=form_data,
        error_message=error_message,
    )


@app.route("/book", methods=["GET"])
def book_redirect():
    return redirect(url_for("booking"))


# 任務 2：依 Booking ID 查詢訂房狀態
@app.route("/status", methods=["GET", "POST"])
def status():
    booking_record = None
    error_message = None
    searched_id = ""

    if request.method == "POST":
        searched_id = request.form.get("booking_id", "").strip()

        if not searched_id.isdigit():
            error_message = "Invalid input. Please enter numbers only for the Booking ID."
        else:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute(
                "SELECT * FROM bookings WHERE booking_id = %s;",
                (int(searched_id),)
            )
            booking_record = cur.fetchone()
            cur.close()
            conn.close()

            if booking_record is None:
                error_message = "Booking not found"

    return render_template(
        "status.html",
        booking=booking_record,
        error_message=error_message,
        searched_id=searched_id
    )


# 訂房詳細資訊
@app.route("/booking/<int:booking_id>")
def booking_detail(booking_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM bookings WHERE booking_id = %s;", (booking_id,))
    booking_record = cur.fetchone()
    cur.close()
    conn.close()

    nights = None
    estimated_total = None
    if booking_record:
        nights = (booking_record["check_out_date"] - booking_record["check_in_date"]).days
        room_info = ROOM_MAP.get(booking_record["room_number"])
        if room_info and nights > 0:
            estimated_total = room_info[1] * nights

    booked = request.args.get("booked") == "1"
    cancelled = request.args.get("cancelled") == "1"
    return render_template(
        "booking_detail.html",
        booking=booking_record,
        nights=nights,
        estimated_total=estimated_total,
        booked=booked,
        cancelled=cancelled,
    )


# 取消訂房
@app.route("/booking/<int:booking_id>/cancel", methods=["POST"])
def cancel_booking(booking_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE bookings SET status = 'Cancelled' WHERE booking_id = %s;",
        (booking_id,)
    )
    conn.commit()
    cur.close()
    conn.close()
    return redirect(url_for("booking_detail", booking_id=booking_id, cancelled=1))


# 任務 1：管理員後台 - 依條件查詢訂房紀錄
@app.route("/admin", methods=["GET"])
def admin():
    booking_id = request.args.get("booking_id", "").strip()
    guest_name = request.args.get("guest_name", "").strip()
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()

    error_message = None
    bookings = []

    if booking_id and not booking_id.isdigit():
        error_message = "Invalid Booking ID. Please enter numeric digits only."
    else:
        query = "SELECT * FROM bookings WHERE 1=1"
        params = []

        if booking_id:
            query += " AND booking_id = %s"
            params.append(int(booking_id))

        if guest_name:
            query += " AND customer_name ILIKE %s"
            params.append(f"%{guest_name}%")

        if start_date:
            query += " AND check_in_date >= %s"
            params.append(start_date)

        if end_date:
            query += " AND check_out_date <= %s"
            params.append(end_date)

        query += " ORDER BY booking_id ASC;"

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(query, tuple(params))
        bookings = cur.fetchall()
        cur.close()
        conn.close()

    return render_template(
        "admin.html",
        bookings=bookings,
        booking_id=booking_id,
        guest_name=guest_name,
        start_date=start_date,
        end_date=end_date,
        error_message=error_message
    )


if __name__ == "__main__":
    app.run(debug=True)
