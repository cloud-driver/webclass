from flask import Flask, render_template, request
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


def get_db_connection():
    return psycopg2.connect(**DB_CONFIG, cursor_factory=RealDictCursor)


# 任務 2：前端首頁 - 依 Booking ID 查詢訂房狀態
@app.route("/", methods=["GET", "POST"])
def index():
    booking = None
    error_message = None
    searched_id = ""

    if request.method == "POST":
        searched_id = request.form.get("booking_id", "").strip()

        # 加分項目：驗證是否為純數字
        if not searched_id.isdigit():
            error_message = "Invalid input. Please enter numbers only for the Booking ID."
        else:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute(
                "SELECT * FROM bookings WHERE booking_id = %s;",
                (int(searched_id),)
            )
            booking = cur.fetchone()
            cur.close()
            conn.close()

            if booking is None:
                error_message = "Booking not found"

    return render_template(
        "index.html",
        booking=booking,
        error_message=error_message,
        searched_id=searched_id
    )


# 加分項目：點擊查詢結果檢視更多訂房詳細資訊
@app.route("/booking/<int:booking_id>")
def booking_detail(booking_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM bookings WHERE booking_id = %s;", (booking_id,))
    booking = cur.fetchone()
    cur.close()
    conn.close()

    return render_template("booking_detail.html", booking=booking)


# 任務 1：管理員後台 - 依條件查詢訂房紀錄
@app.route("/admin", methods=["GET"])
def admin():
    booking_id = request.args.get("booking_id", "").strip()
    guest_name = request.args.get("guest_name", "").strip()
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()

    error_message = None
    bookings = []

    # 驗證 Booking ID 是否為純數字（若有輸入的話）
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
