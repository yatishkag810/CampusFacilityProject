import os
import smtplib
from email.message import EmailMessage
from datetime import datetime, timedelta
import threading
import time

from database import get_db_connection

try:
    from twilio.rest import Client
except ImportError:
    Client = None

# Load environment variables from .env file if it exists
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv not installed, use system environment variables

# Logging as fallback path
NOTIFICATION_LOG_PATH = os.path.abspath(os.getenv('NOTIFICATION_LOG_PATH', 'notifications.log'))

SMTP_HOST = os.getenv('SMTP_HOST', 'smtp.example.com')
SMTP_PORT = int(os.getenv('SMTP_PORT', 587))
SMTP_USER = os.getenv('SMTP_USER', '')
SMTP_PASS = os.getenv('SMTP_PASS', '')
SMTP_FROM = os.getenv('SMTP_FROM', 'no-reply@example.com')

TWILIO_SID = os.getenv('TWILIO_SID', '')
TWILIO_TOKEN = os.getenv('TWILIO_TOKEN', '')
TWILIO_FROM = os.getenv('TWILIO_FROM', '')

# Notification scheduler
notification_scheduler = None

def start_notification_scheduler():
    """Start the background notification scheduler"""
    global notification_scheduler
    if notification_scheduler is None:
        notification_scheduler = threading.Thread(target=_notification_worker, daemon=True)
        notification_scheduler.start()

def _notification_worker():
    """Background worker for scheduled notifications"""
    while True:
        try:
            _check_and_send_reminders()
            _check_and_send_peak_alerts()
        except Exception as e:
            print(f"[NOTIFICATION SCHEDULER] Error: {e}")
        time.sleep(300)  # Check every 5 minutes

def _check_and_send_reminders():
    """Check for upcoming bookings and send reminders"""
    conn = get_db_connection()
    try:
        # Find bookings starting in the next 2 hours
        now = datetime.now()
        reminder_time = now + timedelta(hours=2)

        upcoming_bookings = conn.execute('''
            SELECT b.id, b.user_id, b.facility_id, b.start_time, f.name as facility_name
            FROM bookings b
            JOIN facilities f ON b.facility_id = f.id
            WHERE b.status = 'approved'
            AND b.start_time BETWEEN ? AND ?
            AND b.reminder_sent = 0
        ''', (now.isoformat(), reminder_time.isoformat())).fetchall()

        for booking in upcoming_bookings:
            message = f"Reminder: Your booking for {booking['facility_name']} starts at {booking['start_time'][11:16]} today."
            send_notification(booking['user_id'], message, 'email')

            # Mark reminder as sent
            conn.execute("UPDATE bookings SET reminder_sent = 1 WHERE id = ?", (booking['id'],))

        conn.commit()

    except Exception as e:
        print(f"[REMINDER] Error: {e}")
    finally:
        conn.close()

def _check_and_send_peak_alerts():
    """Check for peak usage periods and send alerts"""
    from stats import get_peak_usage_analysis

    try:
        analysis = get_peak_usage_analysis()
        current_hour = datetime.now().hour

        # Check if current hour is a peak hour
        peak_hours = [int(hour) for hour, _ in analysis['peak_hours'][:2]]  # Top 2 peak hours

        if current_hour in peak_hours:
            # Check if we already sent an alert today
            today = datetime.now().date().isoformat()
            if not _peak_alert_sent_today(today):
                conn = get_db_connection()
                users = [u['id'] for u in conn.execute("SELECT id FROM users WHERE role IN ('student','faculty')").fetchall()]
                conn.close()

                alert_message = f"[Campus Alert] High usage period detected. Current peak hour: {current_hour}:00. Consider booking alternative times."
                send_bulk_alert(users, alert_message, 'email')

                # Mark alert as sent
                _mark_peak_alert_sent(today)

    except Exception as e:
        print(f"[PEAK ALERT] Error: {e}")

def _peak_alert_sent_today(date):
    """Check if peak alert was already sent today"""
    try:
        with open(NOTIFICATION_LOG_PATH, 'r') as f:
            content = f.read()
            return f"PEAK_ALERT_{date}" in content
    except:
        return False

def _mark_peak_alert_sent(date):
    """Mark that peak alert was sent today"""
    try:
        with open(NOTIFICATION_LOG_PATH, 'a') as f:
            f.write(f"[PEAK_ALERT_{date}] Sent peak usage alert\n")
    except:
        pass

# A helper to resolve user contact info (extensible)
# For now it returns placeholders. Replace with DB fields when available.

def _resolve_user_contact(user_id):
    if user_id is None:
        return {'email': '', 'phone': ''}

    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute('SELECT email, phone, name FROM users WHERE id=?', (user_id,))
        row = cur.fetchone()
        conn.close()

        if row:
            return {
                'email': row['email'] if 'email' in row.keys() and row['email'] else f"{row['name']}@example.com",
                'phone': row['phone'] if 'phone' in row.keys() and row['phone'] else '',
            }
    except Exception as e:
        print(f"[NOTIFICATION] contact resolution error for user {user_id}: {e}")

    # Fallback value only if no explicit fields present.
    return {
        'email': f'user{user_id}@example.com',
        'phone': f'+1555{100000 + int(user_id):07d}' if user_id is not None else '',
    }


def send_via_smtp(to_email, subject, body):
    # Check if SMTP is properly configured
    if not SMTP_USER or not SMTP_PASS or SMTP_HOST == 'smtp.example.com':
        print(f"[EMAIL] Mock email sent to {to_email}: {subject} - {body}")
        return

    msg = EmailMessage()
    msg['From'] = SMTP_FROM
    msg['To'] = to_email
    msg['Subject'] = subject
    msg.set_content(body)

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as server:
            server.starttls()
            if SMTP_USER and SMTP_PASS:
                server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)
    except Exception as e:
        print(f"[EMAIL] SMTP Error: {e}")
        raise


def send_via_twilio(to_phone, body):
    # Check if Twilio is properly configured
    if not (TWILIO_SID and TWILIO_TOKEN and TWILIO_FROM):
        print(f"[SMS] Mock SMS sent to {to_phone}: {body}")
        return "mock_sid"

    if Client is None:
        raise RuntimeError('Twilio is not installed (pip install twilio)')

    client = Client(TWILIO_SID, TWILIO_TOKEN)
    message = client.messages.create(
        body=body,
        from_=TWILIO_FROM,
        to=to_phone
    )
    return message.sid


def _log_notification(channel, user_id, destination, message):
    banner = f"[NOTIFICATION - {channel.upper()}] to user-id-{user_id} ({destination}): {message}"
    try:
        print(banner)
    except OSError:
        pass # Console might be in a weird state on Windows background processes
        
    try:
        with open(NOTIFICATION_LOG_PATH, 'a', encoding='utf-8') as f:
            f.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} {banner}\n")
    except Exception as e:
        try:
            print(f"[LOG ERROR] Could not write to {NOTIFICATION_LOG_PATH}: {e}")
        except OSError:
            pass


def send_notification(user_id, message, channel='email'):
    channel = channel.lower() if channel else 'email'
    contact = _resolve_user_contact(user_id)

    if channel == 'email':
        email_to = contact.get('email')
        if email_to:
            try:
                send_via_smtp(email_to, 'Campus Facility Notification', message)
                _log_notification('email', user_id, email_to, message)
            except Exception as e:
                _log_notification('email-failed', user_id, email_to, f'{message} (error: {e})')
        else:
            _log_notification('email-missing', user_id, '', message)

    elif channel == 'sms':
        phone_to = contact.get('phone')
        if phone_to:
            try:
                send_via_twilio(phone_to, message)
                _log_notification('sms', user_id, phone_to, message)
            except Exception as e:
                _log_notification('sms-failed', user_id, phone_to, f'{message} (error: {e})')
        else:
            _log_notification('sms-missing', user_id, '', message)

    else:
        # fallback: log only
        _log_notification(channel, user_id, contact.get(channel, 'unknown'), message)


def send_bulk_alert(users, message, channel='email'):
    for u in users:
        send_notification(u, message, channel)

