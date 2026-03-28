# User Acceptance Testing (UAT) Guide

This guide outlines the steps for users to verify that the Campus Facility Booking System functions as expected.

## 1. Prerequisites
- Ensure the application is running: `python app.py` (Development) or `gunicorn wsgi:app` (Production).
- Access the web interface at `http://localhost:5000`.

## 2. Testing Scenarios

### A. Authentication
1. **Sign Up**: Navigate to `/signup` and create a new account (student, faculty, or admin).
2. **Login**: Login with the newly created account at `/login/<role>`.
3. **Logout**: Click the "Logout" button and verify redirection to the home page.

### B. Facility Booking (Student/Faculty)
1. **View Facilities**: Log in as a student or faculty and verify the list of available facilities.
2. **Submit Booking**:
   - Choose a facility and a time slot.
   - Verify that the booking appears in "My Bookings".
   - (Faculty): Verify bookings are auto-approved if no conflict.
   - (Student): Verify bookings start as "pending" for admin approval.
3. **Conflict Detection**:
   - Try to book a facility for a time slot that is already occupied.
   - Verify that the system notifies you of the conflict and rejects the booking.

### C. Admin Dashboard
1. **Approve/Reject Bookings**:
   - Log in as `admin1` (password `1234`).
   - Navigate to `/admin`.
   - Approve a student's pending booking and verify the status change.
   - Reject a booking and verify the status change.
2. **Analytics**:
   - Navigate to `/analytics`.
   - Verify charts are rendered correctly with usage data.
3. **Reports**:
   - Navigate to `/reports`.
   - Select a date range and click "Generate Report".
   - Verify the summary stats and booking list are displayed.
4. **Notifications**:
   - Navigate to `/notifications`.
   - Send a manual reminder for an upcoming booking.
   - Send a "Bulk Alert" (Maintenance) and verify it logs the action.

## 3. Verification of Notifications
- Check the console output or `notifications.log` for mock notifications (if real SMTP/Twilio credentials are not set).
- Verify the content of the notification matches the event (e.g., "Your booking has been APPROVED").

## 4. Performance & Reliability
- Verify that the dashboard loads quickly (thanks to database indexing).
- Verify all database connections are handled safely.
