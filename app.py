import os
import secrets
import psycopg2
from psycopg2.extras import RealDictCursor
from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash, abort
)
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax"
)


def get_db_connection():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "db"),
        port=5432,
        database="movie_ticket_reservation",
        user="cinema_user",
        password=os.environ["DB_PASSWORD"],
        cursor_factory=RealDictCursor
    )


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "customer_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "customer_id" not in session:
            return redirect(url_for("login"))
        if session.get("role") != "admin":
            abort(403)
        return f(*args, **kwargs)
    return decorated_function


@app.route("/health")
def health():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
        return {"status": "ok", "database": "connected"}
    finally:
        conn.close()
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT customer_id, first_name, role
                    FROM customer
                    WHERE email = %s
                    AND password = crypt(%s, password)
                """, (email, password))

                user = cur.fetchone()
        finally:
            conn.close()

        if user:
            session.clear()
            session["customer_id"] = user["customer_id"]
            session["first_name"] = user["first_name"]
            session["role"] = user["role"]

            if user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))

            return redirect(url_for("home"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")

        if not first_name or not last_name or not email:
            flash("Please complete all required fields.", "error")
            return render_template("register.html")

        if len(password) < 8 or len(password.encode("utf-8")) > 72:
            flash("Password must be at least 8 characters and at most 72 bytes.", "error")
            return render_template("register.html")

        conn = get_db_connection()

        try:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO customer
                    (first_name, last_name, email, phone, password, role)
                    VALUES (%s, %s, %s, %s,
                    crypt(%s, gen_salt('bf')), 'customer')
                """, (first_name, last_name, email, phone, password))

            conn.commit()
            flash("Account created successfully.", "success")
            return redirect(url_for("login"))

        except psycopg2.IntegrityError:
            conn.rollback()
            flash("This email is already registered.", "error")

        except psycopg2.DataError:
            conn.rollback()
            flash("One or more fields are invalid or too long.", "error")

        finally:
            conn.close()

    return render_template("register.html")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))
@app.route("/")
@login_required
def home():
    search = request.args.get("search", "").strip()
    genre = request.args.get("genre", "").strip()
    release_date = request.args.get("release_date", "").strip()

    query = "SELECT * FROM movie WHERE 1=1"
    params = []

    if search:
        query += " AND title ILIKE %s"
        params.append("%" + search + "%")

    if genre:
        query += " AND genre = %s"
        params.append(genre)

    if release_date:
        query += " AND release_date::text = %s"
        params.append(release_date)

    query += " ORDER BY movie_id"

    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(query, params)
            movies = cur.fetchall()

            cur.execute("""
                SELECT DISTINCT genre
                FROM movie
                WHERE genre IS NOT NULL
                ORDER BY genre
            """)
            genres = cur.fetchall()
    finally:
        conn.close()

    return render_template(
        "home.html",
        movies=movies,
        genres=genres,
        search=search,
        selected_genre=genre,
        release_date=release_date
    )


@app.route("/movie/<int:movie_id>")
@login_required
def movie_detail(movie_id):
    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT * FROM movie
                WHERE movie_id = %s
            """, (movie_id,))

            movie = cur.fetchone()

            if not movie:
                abort(404)

            cur.execute("""
                SELECT sh.*, h.hall_name
                FROM showtime sh
                JOIN hall h ON sh.hall_id = h.hall_id
                WHERE sh.movie_id = %s
                ORDER BY sh.screening_date, sh.start_time
            """, (movie_id,))

            showtimes = cur.fetchall()
    finally:
        conn.close()

    return render_template(
        "movie_detail.html",
        movie=movie,
        showtimes=showtimes
    )
@app.route("/showtime/<int:showtime_id>/seats")
@login_required
def select_seat(showtime_id):
    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT sh.*, m.title, h.hall_name
                FROM showtime sh
                JOIN movie m ON sh.movie_id = m.movie_id
                JOIN hall h ON sh.hall_id = h.hall_id
                WHERE sh.showtime_id = %s
            """, (showtime_id,))

            showtime = cur.fetchone()

            if not showtime:
                abort(404)

            cur.execute("""
                SELECT s.*,
                    (t.ticket_id IS NOT NULL) AS booked
                FROM seat s
                LEFT JOIN ticket t
                    ON s.seat_id = t.seat_id
                    AND t.showtime_id = %s
                WHERE s.hall_id = %s
                ORDER BY s.row_number, s.seat_number
            """, (showtime_id, showtime["hall_id"]))

            seats = cur.fetchall()

    finally:
        conn.close()

    return render_template(
        "seats.html",
        showtime=showtime,
        seats=seats
    )


@app.route("/book/<int:showtime_id>", methods=["POST"])
@login_required
def book_ticket(showtime_id):
    seat_id = request.form.get("seat_id", type=int)
    payment_method = request.form.get("payment_method")

    if not seat_id or payment_method not in (
        "Credit Card", "Debit Card", "Online Wallet"
    ):
        flash("Please select a seat and payment method.", "error")
        return redirect(url_for(
            "select_seat", showtime_id=showtime_id
        ))

    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT sh.showtime_id, m.title
                FROM showtime sh
                JOIN movie m ON sh.movie_id = m.movie_id
                JOIN seat s ON s.hall_id = sh.hall_id
                WHERE sh.showtime_id = %s
                AND s.seat_id = %s
                AND sh.screening_date + sh.start_time > CURRENT_TIMESTAMP
                FOR SHARE OF sh, s
            """, (showtime_id, seat_id))

            selected = cur.fetchone()

            if not selected:
                flash("Invalid seat or expired showtime.", "error")
                return redirect(url_for(
                    "select_seat", showtime_id=showtime_id
                ))

            prices = {
                "Scarface": 200,
                "Psycho": 200,
                "Obsession": 450,
                "Ayla": 200,
                "Titanic": 300
            }

            price = prices.get(selected["title"], 200)

            cur.execute("""
                INSERT INTO ticket
                (customer_id, showtime_id, seat_id,
                 purchase_date, price)
                VALUES (%s, %s, %s, CURRENT_TIMESTAMP, %s)
                RETURNING ticket_id
            """, (
                session["customer_id"],
                showtime_id,
                seat_id,
                price
            ))

            ticket_id = cur.fetchone()["ticket_id"]

            cur.execute("""
                INSERT INTO payment
                (ticket_id, payment_method,
                 amount_paid, transaction_status)
                VALUES (%s, %s, %s, 'Completed')
            """, (ticket_id, payment_method, price))

        conn.commit()
        flash("Ticket booked successfully!", "success")
        return redirect(url_for("my_tickets"))

    except psycopg2.IntegrityError:
        conn.rollback()
        flash("This seat is no longer available.", "error")

    finally:
        conn.close()

    return redirect(url_for(
        "select_seat", showtime_id=showtime_id
    ))
@app.route("/my-tickets")
@login_required
def my_tickets():
    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT t.ticket_id, m.title,
                       h.hall_name, s.row_number,
                       s.seat_number, sh.screening_date,
                       sh.start_time, t.purchase_date,
                       t.price, p.payment_method,
                       p.transaction_status,
                       (sh.screening_date + sh.start_time
                        > CURRENT_TIMESTAMP) AS is_active
                FROM ticket t
                JOIN showtime sh
                    ON t.showtime_id = sh.showtime_id
                JOIN movie m
                    ON sh.movie_id = m.movie_id
                JOIN hall h
                    ON sh.hall_id = h.hall_id
                JOIN seat s
                    ON t.seat_id = s.seat_id
                LEFT JOIN payment p
                    ON t.ticket_id = p.ticket_id
                WHERE t.customer_id = %s
                ORDER BY sh.screening_date DESC,
                         sh.start_time DESC
            """, (session["customer_id"],))

            tickets = cur.fetchall()

    finally:
        conn.close()

    return render_template(
        "my_tickets.html", tickets=tickets
    )


@app.route("/cancel/<int:ticket_id>", methods=["POST"])
@login_required
def cancel_ticket(ticket_id):
    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT t.ticket_id
                FROM ticket t
                JOIN showtime sh
                    ON t.showtime_id = sh.showtime_id
                WHERE t.ticket_id = %s
                AND t.customer_id = %s
                AND sh.screening_date + sh.start_time
                    > CURRENT_TIMESTAMP
                FOR UPDATE OF t
            """, (ticket_id, session["customer_id"]))

            if not cur.fetchone():
                flash("This ticket cannot be cancelled.", "error")
                return redirect(url_for("my_tickets"))

            cur.execute("""
                DELETE FROM payment
                WHERE ticket_id = %s
            """, (ticket_id,))

            cur.execute("""
                DELETE FROM ticket
                WHERE ticket_id = %s
            """, (ticket_id,))

        conn.commit()
        flash("Reservation cancelled successfully.", "success")

    except psycopg2.Error:
        conn.rollback()
        flash("Cancellation failed.", "error")

    finally:
        conn.close()

    return redirect(url_for("my_tickets"))
@app.route("/admin")
@admin_required
def admin_dashboard():
    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM movie ORDER BY movie_id")
            movies = cur.fetchall()

            cur.execute("SELECT COUNT(*) AS total FROM customer")
            customer_count = cur.fetchone()["total"]

            cur.execute("SELECT COUNT(*) AS total FROM ticket")
            ticket_count = cur.fetchone()["total"]

            cur.execute("""
                SELECT COALESCE(SUM(amount_paid), 0) AS total
                FROM payment
                WHERE transaction_status = 'Completed'
            """)
            revenue = cur.fetchone()["total"]

    finally:
        conn.close()

    return render_template(
        "admin.html",
        movies=movies,
        customer_count=customer_count,
        ticket_count=ticket_count,
        revenue=revenue
    )


@app.route("/admin/movie/add", methods=["GET", "POST"])
@admin_required
def add_movie():
    if request.method == "POST":
        conn = get_db_connection()

        try:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO movie
                    (title, genre, duration, release_date,
                     director, synopsis)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    request.form["title"].strip(),
                    request.form["genre"],
                    request.form["duration"],
                    request.form["release_date"] or None,
                    request.form["director"],
                    request.form["synopsis"]
                ))

            conn.commit()
            flash("Movie added successfully.", "success")
            return redirect(url_for("admin_dashboard"))

        except psycopg2.Error:
            conn.rollback()
            flash("Movie could not be added. Check the fields.", "error")

        finally:
            conn.close()

    return render_template("movie_form.html", movie=None)


@app.route("/admin/movie/edit/<int:movie_id>",
           methods=["GET", "POST"])
@admin_required
def edit_movie(movie_id):
    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT * FROM movie WHERE movie_id = %s
            """, (movie_id,))

            movie = cur.fetchone()

            if not movie:
                abort(404)

            if request.method == "POST":
                cur.execute("""
                    UPDATE movie
                    SET title = %s,
                        genre = %s,
                        duration = %s,
                        release_date = %s,
                        director = %s,
                        synopsis = %s
                    WHERE movie_id = %s
                """, (
                    request.form["title"].strip(),
                    request.form["genre"],
                    request.form["duration"],
                    request.form["release_date"] or None,
                    request.form["director"],
                    request.form["synopsis"],
                    movie_id
                ))

                conn.commit()
                flash("Movie updated successfully.", "success")
                return redirect(url_for("admin_dashboard"))

    except psycopg2.Error:
        conn.rollback()
        flash("Movie could not be updated.", "error")
        return redirect(url_for("admin_dashboard"))

    finally:
        conn.close()

    return render_template("movie_form.html", movie=movie)


@app.route("/admin/movie/delete/<int:movie_id>",
           methods=["POST"])
@admin_required
def delete_movie(movie_id):
    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                DELETE FROM movie WHERE movie_id = %s
            """, (movie_id,))

            deleted = cur.rowcount

        conn.commit()

        if deleted:
            flash("Movie deleted successfully.", "success")
        else:
            flash("Movie not found.", "error")

    except psycopg2.IntegrityError:
        conn.rollback()
        flash(
            "Cannot delete a movie with existing showtimes.",
            "error"
        )

    finally:
        conn.close()

    return redirect(url_for("admin_dashboard"))
@app.route("/admin/showtimes")
@admin_required
def manage_showtimes():
    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT sh.*, m.title, h.hall_name
                FROM showtime sh
                JOIN movie m ON sh.movie_id = m.movie_id
                JOIN hall h ON sh.hall_id = h.hall_id
                ORDER BY sh.screening_date, sh.start_time
            """)
            showtimes = cur.fetchall()

            cur.execute("SELECT * FROM movie ORDER BY title")
            movies = cur.fetchall()

            cur.execute("SELECT * FROM hall ORDER BY hall_id")
            halls = cur.fetchall()

    finally:
        conn.close()

    return render_template(
        "showtimes.html",
        showtimes=showtimes,
        movies=movies,
        halls=halls
    )


@app.route("/admin/showtime/add", methods=["POST"])
@admin_required
def add_showtime():
    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO showtime
                (movie_id, hall_id, screening_date, start_time)
                SELECT %s, %s, %s::date, %s::time
                WHERE %s::date + %s::time > CURRENT_TIMESTAMP
            """, (
                request.form["movie_id"],
                request.form["hall_id"],
                request.form["screening_date"],
                request.form["start_time"],
                request.form["screening_date"],
                request.form["start_time"]
            ))

            added = cur.rowcount

        conn.commit()

        if added:
            flash("Showtime added successfully.", "success")
        else:
            flash("Showtime must be in the future.", "error")

    except psycopg2.Error:
        conn.rollback()
        flash("Invalid or conflicting showtime.", "error")

    finally:
        conn.close()

    return redirect(url_for("manage_showtimes"))


@app.route("/admin/showtime/delete/<int:showtime_id>",
           methods=["POST"])
@admin_required
def delete_showtime(showtime_id):
    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                DELETE FROM showtime
                WHERE showtime_id = %s
            """, (showtime_id,))

        conn.commit()
        flash("Showtime deleted successfully.", "success")

    except psycopg2.IntegrityError:
        conn.rollback()
        flash("Cannot delete a showtime with booked tickets.", "error")

    finally:
        conn.close()

    return redirect(url_for("manage_showtimes"))


@app.route("/admin/halls")
@admin_required
def manage_halls():
    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT h.*, COUNT(s.seat_id) AS seat_count
                FROM hall h
                LEFT JOIN seat s ON h.hall_id = s.hall_id
                GROUP BY h.hall_id
                ORDER BY h.hall_id
            """)
            halls = cur.fetchall()

    finally:
        conn.close()

    return render_template("halls.html", halls=halls)


@app.route("/admin/hall/update/<int:hall_id>",
           methods=["POST"])
@admin_required
def update_hall(hall_id):
    capacity = request.form.get("total_capacity", type=int)

    if capacity is None or capacity <= 0:
        flash("Invalid hall capacity.", "error")
        return redirect(url_for("manage_halls"))

    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE hall
                SET total_capacity = %s
                WHERE hall_id = %s
                AND %s >= (
                    SELECT COUNT(*)
                    FROM seat
                    WHERE hall_id = %s
                )
            """, (capacity, hall_id, capacity, hall_id))

            updated = cur.rowcount

        conn.commit()

        if updated:
            flash("Hall capacity updated.", "success")
        else:
            flash("Capacity cannot be below existing seat count.", "error")

    except psycopg2.Error:
        conn.rollback()
        flash("Hall could not be updated.", "error")

    finally:
        conn.close()

    return redirect(url_for("manage_halls"))


@app.route("/admin/reports")
@admin_required
def sales_reports():
    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT m.title,
                       COUNT(t.ticket_id) AS tickets_sold,
                       COALESCE(SUM(p.amount_paid), 0) AS revenue
                FROM movie m
                LEFT JOIN showtime sh
                    ON m.movie_id = sh.movie_id
                LEFT JOIN ticket t
                    ON sh.showtime_id = t.showtime_id
                LEFT JOIN payment p
                    ON t.ticket_id = p.ticket_id
                    AND p.transaction_status = 'Completed'
                GROUP BY m.movie_id, m.title
                ORDER BY revenue DESC
            """)
            sales = cur.fetchall()

            cur.execute("""
                SELECT sh.showtime_id, m.title, h.hall_name,
                       sh.screening_date, sh.start_time,
                       h.total_capacity,
                       COUNT(t.ticket_id) AS booked_seats,
                       ROUND(
                           COUNT(t.ticket_id) * 100.0
                           / h.total_capacity, 2
                       ) AS occupancy
                FROM showtime sh
                JOIN movie m ON sh.movie_id = m.movie_id
                JOIN hall h ON sh.hall_id = h.hall_id
                LEFT JOIN ticket t
                    ON sh.showtime_id = t.showtime_id
                GROUP BY sh.showtime_id, m.title,
                         h.hall_name, h.total_capacity
                ORDER BY sh.screening_date, sh.start_time
            """)
            occupancy = cur.fetchall()

    finally:
        conn.close()

    return render_template(
        "reports.html",
        sales=sales,
        occupancy=occupancy
    )
@app.before_request
def security_checks():

    if request.method == "POST":
        expected_token = session.get("csrf_token", "")
        received_token = request.form.get("csrf_token", "")

        if not expected_token or not secrets.compare_digest(
            expected_token, received_token
        ):
            abort(403)

    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)

    if "customer_id" in session:
        conn = get_db_connection()

        try:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT customer_id, first_name, role
                    FROM customer
                    WHERE customer_id = %s
                """, (session["customer_id"],))

                user = cur.fetchone()

            if not user:
                session.clear()
                return redirect(url_for("login"))

            session["role"] = user["role"]
            session["first_name"] = user["first_name"]

        finally:
            conn.close()


@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    return response


@app.errorhandler(403)
def forbidden(error):
    return "403 - Access Denied", 403


@app.errorhandler(404)
def not_found(error):
    return "404 - Page Not Found", 404

