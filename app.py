from flask import Flask, render_template, request, redirect, session, jsonify
from database import get_db_connection, init_db
from booking_engine import submit_booking
from stats import get_utilization_stats, generate_usage_report, get_peak_usage_analysis
from notifications import send_notification, send_bulk_alert, start_notification_scheduler
import sqlite3
import os
from datetime import datetime, timedelta
import json

app = Flask(__name__)
app.secret_key = "secret123"

# Initialize our new db if needed
from database import DB_PATH, init_db
if not os.path.exists(DB_PATH):
    init_db()

def log_action(user_id, action):
    conn = get_db_connection()
    try:
        conn.execute("INSERT INTO user_logs (user_id, action) VALUES (?,?)", (user_id, action))
        conn.commit()
    finally:
        conn.close()

# ---------- AUTHENTICATION ----------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/signup", methods=["GET", "POST"])
def signup():
    message = ""
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        role = request.form["role"] # student, faculty, admin

        conn = get_db_connection()
        try:
            conn.execute("INSERT INTO users(name, role, password) VALUES(?,?,?)", (username, role, password))
            conn.commit()
            
            # Auto log-in
            user = conn.execute("SELECT * FROM users WHERE name=? AND role=?", (username, role)).fetchone()
            if user:
                session["user_id"] = user['id']
                session["username"] = user['name']
                session["role"] = user['role']
                
                log_action(user['id'], "Account created and logged in")
                
                if role == "faculty":
                    return redirect("/faculty")
                elif role == "admin":
                    return redirect("/admin")
                else:
                    return redirect("/student")
                    
        except Exception as e:
            message = f"Error: {str(e)}"
        finally:
            conn.close()

    return render_template("signup.html", message=message)

@app.route("/login/<role>", methods=["GET", "POST"])
def login(role):
    message = ""
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE name=? AND password=? AND role=?", (username, password, role)).fetchone()
        conn.close()

        if user:
            session["user_id"] = user['id']
            session["username"] = user['name']
            session["role"] = user['role']

            log_action(user['id'], "Logged in")

            if role == "faculty":
                return redirect("/faculty")
            elif role == "admin":
                return redirect("/admin")
            else:
                return redirect("/student")
        else:
            message = "Invalid Login"

    return render_template("login.html", role=role, message=message)


@app.route("/logout")
def logout():
    if "user_id" in session:
        log_action(session["user_id"], "Logged out")
    session.clear()
    return redirect("/")

# ---------- DASHBOARDS ----------
@app.route("/student", methods=["GET", "POST"])
def student():
    if "role" not in session or session["role"] != "student":
        return redirect("/login/student")
    
    conn = get_db_connection()
    facilities = conn.execute(
        "SELECT * FROM facilities ORDER BY CASE type WHEN 'seminar_hall' THEN 1 WHEN 'classroom' THEN 2 WHEN 'lab' THEN 3 WHEN 'library' THEN 4 WHEN 'sports' THEN 5 ELSE 6 END, name"
    ).fetchall()
    
    message = ""
    if request.method == "POST":
        action = request.form.get("action")
        if action == "delete":
            booking_id = request.form.get("booking_id")
            # Verify the booking belongs to the user
            booking = conn.execute("SELECT id FROM bookings WHERE id=? AND user_id=?", (booking_id, session["user_id"])).fetchone()
            if booking:
                conn.execute("DELETE FROM bookings WHERE id=?", (booking_id,))
                conn.execute("INSERT INTO user_logs (user_id, action) VALUES (?,?)", (session["user_id"], f"Deleted own booking {booking_id}"))
                message = "Booking deleted successfully."
            else:
                message = "Booking not found or not yours."
        else:
            facility_id = request.form["facility_id"]
            start_time = request.form["start_time"]
            end_time = request.form["end_time"]
            
            # In our system, all bookings check for conflict automatically. 
            # If no conflict, we can make it "pending" for student until Admin approves.
            # Let's use the engine, which approves if no conflict exist.
            res = submit_booking(session["user_id"], facility_id, start_time, end_time)
            
            # If approved by engine, change status to pending for student (requires admin approval)
            if res.get("status") == "approved":
                conn.execute("UPDATE bookings SET status='pending' WHERE id=?", (res["booking_id"],))
                conn.commit()
                message = "Booking requested successfully. Waiting for admin approval."
            else:
                message = res.get("reason", res.get("status"))

    my_bookings = conn.execute('''
        SELECT b.*, f.name as facility_name 
        FROM bookings b JOIN facilities f ON b.facility_id = f.id 
        WHERE b.user_id = ? ORDER BY b.start_time DESC
    ''', (session["user_id"],)).fetchall()
    conn.close()

    return render_template("student.html", facilities=facilities, bookings=my_bookings, message=message)

@app.route("/faculty", methods=["GET", "POST"])
def faculty():
    if "role" not in session or session["role"] != "faculty":
        return redirect("/login/faculty")

    conn = get_db_connection()
    facilities = conn.execute(
        "SELECT * FROM facilities ORDER BY CASE type WHEN 'seminar_hall' THEN 1 WHEN 'classroom' THEN 2 WHEN 'lab' THEN 3 WHEN 'library' THEN 4 WHEN 'sports' THEN 5 ELSE 6 END, name"
    ).fetchall()
    message = ""
    if request.method == "POST":
        action = request.form.get("action")
        if action == "delete":
            booking_id = request.form.get("booking_id")
            # Verify the booking belongs to the user
            booking = conn.execute("SELECT id FROM bookings WHERE id=? AND user_id=?", (booking_id, session["user_id"])).fetchone()
            if booking:
                conn.execute("DELETE FROM bookings WHERE id=?", (booking_id,))
                conn.execute("INSERT INTO user_logs (user_id, action) VALUES (?,?)", (session["user_id"], f"Deleted own booking {booking_id}"))
                message = "Booking deleted successfully."
            else:
                message = "Booking not found or not yours."
        else:
            facility_id = request.form["facility_id"]
            start_time = request.form["start_time"]
            end_time = request.form["end_time"]
            
            # Faculty bookings are auto-approved via queue (higher priority)
            res = submit_booking(session["user_id"], facility_id, start_time, end_time)
            message = res.get("reason", res.get("status"))
        
    my_bookings = conn.execute('''
        SELECT b.*, f.name as facility_name 
        FROM bookings b JOIN facilities f ON b.facility_id = f.id 
        WHERE b.user_id = ? ORDER BY b.start_time DESC
    ''', (session["user_id"],)).fetchall()
    conn.close()
    
    return render_template("faculty.html", facilities=facilities, bookings=my_bookings, message=message)

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if "role" not in session or session["role"] != "admin":
        return redirect("/login/admin")

    conn = get_db_connection()
    stats = get_utilization_stats()
    message = ""

    if request.method == "POST":
        action = request.form.get("action")
        booking_id = request.form.get("booking_id")
        notify_channel = request.form.get("notify_channel", "email")

        try:
            booking = conn.execute("SELECT user_id, facility_id FROM bookings WHERE id=?", (booking_id,)).fetchone() if booking_id else None
            if action in ["approve", "reject"] and booking:
                new_status = 'approved' if action == 'approve' else 'rejected'
                conn.execute("UPDATE bookings SET status=? WHERE id=?", (new_status, booking_id))
                conn.execute("INSERT INTO user_logs (user_id, action) VALUES (?,?)", (session["user_id"], f"{new_status.title()} booking {booking_id}"))
                send_notification(booking['user_id'], f"Your booking #{booking_id} has been {new_status.upper()}.", notify_channel)
                message = f"Booking {booking_id} {new_status} and user notified via {notify_channel.upper()}."

            elif action == "delete" and booking:
                conn.execute("DELETE FROM bookings WHERE id=?", (booking_id,))
                conn.execute("INSERT INTO user_logs (user_id, action) VALUES (?,?)", (session["user_id"], f"Deleted booking {booking_id}"))
                send_notification(booking['user_id'], f"Your booking #{booking_id} has been DELETED.", notify_channel)
                message = f"Booking {booking_id} deleted and user notified via {notify_channel.upper()}."

            elif action == "notify_peak":
                users = [u['id'] for u in conn.execute("SELECT id FROM users WHERE role IN ('student','faculty')").fetchall()]
                alert_message = f"[Campus alert] Peak time {stats['peak_hour']} on {stats['peak_day']} with busiest facility {stats['busiest_facility']} ."
                send_bulk_alert(users, alert_message, notify_channel)
                conn.execute("INSERT INTO user_logs (user_id, action) VALUES (?,?)", (session["user_id"], f"Sent peak alert via {notify_channel.upper()}"))
                message = f"Peak alert sent to {len(users)} users via {notify_channel.upper()}."

            conn.commit()
        finally:
            conn.close()

    all_bookings = conn.execute('''
        SELECT b.*, f.name as facility_name, u.name as username, u.role as user_role 
        FROM bookings b 
        JOIN facilities f ON b.facility_id = f.id 
        JOIN users u ON b.user_id = u.id
        ORDER BY b.start_time DESC
    ''').fetchall()

    all_users = conn.execute('SELECT id, name, role FROM users ORDER BY role, name').fetchall()
    
    conn.close()
    return render_template("admin.html", bookings=all_bookings, stats=stats, users=all_users, message=message)


@app.route("/logs")
def logs():
    if "role" not in session or session["role"] != "admin":
        return redirect("/")
    conn = get_db_connection()
    logs = conn.execute('''
        SELECT l.id, u.name as username, l.action, l.timestamp 
        FROM user_logs l JOIN users u ON l.user_id = u.id 
        ORDER BY l.timestamp DESC LIMIT 100
    ''').fetchall()
    conn.close()
    return render_template("logs.html", logs=logs)

@app.route("/analytics")
def analytics():
    if "role" not in session or session["role"] != "admin":
        return redirect("/")
    
    stats = get_utilization_stats()
    peak_analysis = get_peak_usage_analysis()
    
    return render_template("analytics.html", stats=stats, peak_analysis=peak_analysis)

@app.route("/reports", methods=["GET", "POST"])
def reports():
    if "role" not in session or session["role"] != "admin":
        return redirect("/")
    
    conn = get_db_connection()
    facilities = conn.execute("SELECT id, name FROM facilities ORDER BY name").fetchall()
    conn.close()
    
    report_data = None
    message = ""
    
    if request.method == "POST":
        start_date = request.form.get("start_date")
        end_date = request.form.get("end_date")
        facility_id = request.form.get("facility_id")
        
        if facility_id == "":
            facility_id = None
        
        try:
            report_data = generate_usage_report(start_date, end_date, facility_id)
            message = f"Report generated for {len(report_data['bookings'])} bookings"
        except Exception as e:
            message = f"Error generating report: {str(e)}"
    
    return render_template("reports.html", facilities=facilities, report_data=report_data, message=message)

@app.route("/api/analytics-data")
def analytics_data():
    if "role" not in session or session["role"] != "admin":
        return jsonify({"error": "Unauthorized"}), 403
    
    stats = get_utilization_stats()
    
    # Prepare data for charts
    chart_data = {
        'facility_usage': {
            'labels': list(stats['hours_utilized'].keys()),
            'data': list(stats['hours_utilized'].values())
        },
        'daily_usage': {
            'labels': list(stats['daily_usage'].keys())[-30:],  # Last 30 days
            'data': list(stats['daily_usage'].values())[-30:]
        },
        'hourly_usage': {
            'labels': [f"{h}:00" for h in stats['hourly_usage'].keys()],
            'data': list(stats['hourly_usage'].values())
        }
    }
    
    return jsonify(chart_data)

@app.route("/notifications", methods=["GET", "POST"])
def notifications():
    if "role" not in session or session["role"] != "admin":
        return redirect("/")
    
    conn = get_db_connection()
    message = ""
    
    if request.method == "POST":
        action = request.form.get("action")
        
        if action == "send_reminder":
            booking_id = request.form.get("booking_id")
            notify_channel = request.form.get("notify_channel", "email")
            
            booking = conn.execute("SELECT user_id, facility_id FROM bookings WHERE id=?", (booking_id,)).fetchone()
            if booking:
                facility = conn.execute("SELECT name FROM facilities WHERE id=?", (booking['facility_id'],)).fetchone()
                message_text = f"Reminder: Your booking for {facility['name']} is coming up soon."
                send_notification(booking['user_id'], message_text, notify_channel)
                message = f"Reminder sent via {notify_channel.upper()}."
        
        elif action == "bulk_alert":
            alert_type = request.form.get("alert_type")
            notify_channel = request.form.get("notify_channel", "email")
            
            users = [u['id'] for u in conn.execute("SELECT id FROM users WHERE role IN ('student','faculty')").fetchall()]
            
            if alert_type == "maintenance":
                alert_message = "[Campus Alert] Scheduled maintenance will affect facility availability. Please check status before booking."
            elif alert_type == "peak_usage":
                stats = get_utilization_stats()
                alert_message = f"[Campus Alert] Peak usage detected. Busiest facility: {stats['busiest_facility']}. Consider alternative booking times."
            else:
                alert_message = request.form.get("custom_message", "[Campus Alert] General notification.")
            
            send_bulk_alert(users, alert_message, notify_channel)
            message = f"Bulk alert sent to {len(users)} users via {notify_channel.upper()}."
    
    # Get recent bookings for reminders
    recent_bookings = conn.execute('''
        SELECT b.id, b.start_time, f.name as facility_name, u.name as user_name
        FROM bookings b
        JOIN facilities f ON b.facility_id = f.id
        JOIN users u ON b.user_id = u.id
        WHERE b.status = 'approved' AND b.start_time > datetime('now')
        ORDER BY b.start_time ASC
        LIMIT 20
    ''').fetchall()
    
    conn.close()
    
    return render_template("notifications.html", bookings=recent_bookings, message=message)

if __name__ == "__main__":
    # Start notification scheduler
    start_notification_scheduler()
    app.run(debug=True, port=5000)