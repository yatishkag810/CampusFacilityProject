import pytest
import unittest.mock as mock
from notifications import send_notification, send_bulk_alert
from database import get_db_connection, init_db, set_db_path
import os

@pytest.fixture(autouse=True)
def setup_test_db():
    test_db = "test_notif_campus.db"
    set_db_path(test_db)
    init_db()
    
    # Pre-populate with a user
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("INSERT INTO users (name, role, password, email, phone) VALUES (?,?,?,?,?)", ("testuser", "student", "1234", "test@example.com", "+1234567890"))
    user_id = c.lastrowid
    conn.commit()
    conn.close()
    
    yield
    
    if os.path.exists(test_db):
        os.remove(test_db)

@mock.patch("notifications.send_via_smtp")
@mock.patch("notifications.send_via_twilio")
def test_send_notification_email(mock_twilio, mock_smtp):
    send_notification(1, "Test Email Notif", "email")
    mock_smtp.assert_called_once()
    assert mock_smtp.call_args[0][1] == "Campus Facility Notification"
    assert "Test Email Notif" in mock_smtp.call_args[0][2]

@mock.patch("notifications.send_via_smtp")
@mock.patch("notifications.send_via_twilio")
def test_send_notification_sms(mock_twilio, mock_smtp):
    send_notification(1, "Test SMS Notif", "sms")
    mock_twilio.assert_called_once()
    assert mock_twilio.call_args[0][0] == "+1234567890"
    assert "Test SMS Notif" in mock_twilio.call_args[0][1]

@mock.patch("notifications.send_via_smtp")
@mock.patch("notifications.send_via_twilio")
def test_send_bulk_alert(mock_twilio, mock_smtp):
    send_bulk_alert([1], "Bulk Alert", "email")
    mock_smtp.assert_called_once()
    assert "Bulk Alert" in mock_smtp.call_args[0][2]
