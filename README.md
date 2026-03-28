# Campus Facility Booking System - Milestone 5 (Final)

## Overview
This is a comprehensive campus facility booking system with advanced analytics, reporting, and notification features.

## Features Implemented in Milestone 5

### 1. Robust Testing Suite
- **Unit Tests**: Full coverage for `booking_engine`, `stats`, and `notifications` components.
- **Integration Tests**: Automated route testing for auth, dashboard, and administrative actions.
- **Mock Testing**: Isolated testing using mocked SMTP and Twilio services.

### 2. Deployment Readiness
- **Production WSGI**: Pre-configured `wsgi.py` and `gunicorn` support.
- **Docker Support**: `Dockerfile` and `.dockerignore` for containerized environments.
- **Heroku/Render Support**: `Procfile` included for seamless cloud deployment.
- **Static Asset Optimization**: `WhiteNoise` integration for efficient serving of CSS/JS.

### 3. Performance & Optimization
- **Database Indexing**: Optimized SQL indexes for bookings and user search.
- **Code Audit**: Enhanced error handling and resource cleanup (DB connections).
- **Cleanup**: Removal of all redundant development scripts and temporary files.

### 4. Comprehensive Documentation
- **UAT Guide**: Path: [UAT_GUIDE.md](file:///c:/Users/acer/OneDrive/Desktop/CampusFacilityProject/UAT_GUIDE.md) - Manual verification steps.
- **Final README**: Detailed setup for local, production, and testing environments.

## Features Implemented in Milestone 4 (Legacy)

#### 📊 Analytics Dashboard (`/analytics`)
- **Facility Usage Charts**: Interactive bar charts showing hours used by each facility
- **Daily Usage Trends**: Line chart displaying usage patterns over the last 30 days
- **Hourly Usage Patterns**: Bar chart showing peak usage hours throughout the day
- **Peak Usage Analysis**: Detailed analysis of peak hours, busiest days, and utilization recommendations
- **Real-time Statistics**: Live updates of facility utilization metrics

#### 📋 Usage Reports (`/reports`)
- **Custom Date Range Reports**: Generate reports for specific time periods
- **Facility-specific Reports**: Filter reports by individual facilities or all facilities
- **Comprehensive Metrics**:
  - Total bookings and hours
  - Facility usage breakdown with percentages
  - User activity statistics
  - Detailed booking listings
- **Export Options**: CSV export and print-friendly reports
- **Visual Analytics**: Doughnut charts for facility usage distribution

#### 🔔 Advanced Notification System (`/notifications`)
- **Automated Booking Reminders**: 2-hour advance reminders for upcoming bookings
- **Peak Usage Alerts**: Automatic alerts during high-usage periods
- **Bulk Alert System**: Send notifications to all students and faculty
- **Multi-channel Support**: Email and SMS notifications
- **Custom Alert Types**:
  - Maintenance alerts
  - Peak usage warnings
  - Custom messages
- **Background Scheduler**: Automated notification processing

### 2. Technical Enhancements

#### Database Schema Updates
- Added `reminder_sent` field to bookings table
- Added `email` and `phone` fields to users table
- Enhanced data tracking for analytics

#### API Endpoints
- `/api/analytics-data`: JSON API for chart data
- Enhanced notification management endpoints

#### Background Services
- Notification scheduler for automated reminders
- Peak usage monitoring and alerts

## Installation & Setup

### Prerequisites
```bash
pip install -r requirements.txt
```

### Environment Variables (Optional)
```bash
# Email Configuration
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USER=your-email@example.com
SMTP_PASS=your-password
SMTP_FROM=noreply@example.com

# SMS Configuration (Twilio)
TWILIO_SID=your-twilio-sid
TWILIO_TOKEN=your-twilio-token
TWILIO_FROM=+1234567890

# Notification Log Path
NOTIFICATION_LOG_PATH=/path/to/notifications.log
```

### SMS Setup Guide

#### 1. Install Dependencies
```bash
pip install twilio python-dotenv
```

#### 2. Get Twilio Credentials
1. Sign up at [Twilio Console](https://www.twilio.com/console)
2. Get your Account SID and Auth Token
3. Purchase a phone number for SMS sending

#### 3. Create .env File
Create a `.env` file in the project root with UTF-8 encoding:
```bash
TWILIO_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_TOKEN=your_auth_token_here
TWILIO_FROM=+1234567890
```

**Important**: Ensure the `.env` file is saved in UTF-8 encoding. If you encounter encoding errors, recreate the file using:
```bash
python -c "
with open('.env', 'w', encoding='utf-8') as f:
    f.write('TWILIO_SID=your_sid\\nTWILIO_TOKEN=your_token\\nTWILIO_FROM=+1234567890\\n')
"
```

#### 4. Add Phone Numbers to Database
Update user phone numbers in the database:
```python
# Run this script to add test phone numbers
python -c "
from database import get_db_connection
conn = get_db_connection()
cursor = conn.cursor()
cursor.execute('UPDATE users SET phone = ? WHERE id = ?', ('+15551234567', 1))
conn.commit()
conn.close()
print('Phone number added')
"
```

#### 5. Test SMS Setup
```bash
python test_sms_setup.py
```

#### 6. Enable Real SMS
- Replace sample values in `.env` with real Twilio credentials
- Restart the application
- SMS notifications will automatically switch from mock to real mode

**Note**: Without Twilio credentials, the system uses mock SMS for testing. All SMS functionality works in both modes.

### Database Initialization
```bash
python database.py
```

### Running the Application (Development)
```bash
python app.py
```
The application will start on `http://localhost:5000`

### Running for Production (Gunicorn)
```bash
gunicorn wsgi:app --bind 0.0.0.0:5000 --timeout 600
```

### Running with Docker
```bash
# Build the image
docker build -t campus-facility .

# Run the container
docker run -p 5000:5000 campus-facility
```

### Running Automated Tests
```bash
# Ensure pytest and pytest-flask are installed
pip install pytest pytest-flask

# Run all tests
pytest tests/
```

## Usage Guide

### For Administrators

1. **Access Analytics**: Navigate to `/analytics` for comprehensive usage dashboards
2. **Generate Reports**: Use `/reports` to create custom usage reports with date ranges and facility filters
3. **Manage Notifications**: Visit `/notifications` to send bulk alerts and manage automated notifications
4. **Monitor Activity**: Check `/logs` for system activity and user actions

### Key Features

#### Analytics Dashboard
- View real-time facility utilization
- Analyze peak usage patterns
- Get AI-powered recommendations for capacity planning
- Interactive charts with Chart.js

#### Report Generation
- Select custom date ranges
- Filter by specific facilities
- Export data to CSV
- Print-friendly report layouts

#### Notification Management
- Automated reminders (no manual intervention needed)
- Peak usage alerts during busy periods
- Bulk messaging for campus-wide announcements
- Support for both email and SMS channels

## API Reference

### Analytics Data API
```
GET /api/analytics-data
```
Returns JSON data for charts including facility usage, daily trends, and hourly patterns.

## File Structure
```
├── app.py                 # Main Flask application
├── database.py           # Database models and initialization
├── stats.py              # Analytics and reporting functions
├── notifications.py      # Notification system
├── booking_engine.py     # Booking logic
├── templates/            # HTML templates
│   ├── analytics.html    # Analytics dashboard
│   ├── reports.html      # Report generation
│   ├── notifications.html # Notification management
│   └── ...
├── static/               # Static assets
│   └── css/
│       └── style.css     # Stylesheets
└── requirements.txt      # Python dependencies
```

## Real SMS & Email Setup Guide

### Quick Setup (Automated)
Run the interactive setup wizard:
```bash
python setup_notifications.py
```

### Manual SMS Setup (Twilio)

#### 1. Create Twilio Account
1. Go to [https://www.twilio.com/try-twilio](https://www.twilio.com/try-twilio)
2. Sign up for a free account
3. Complete phone verification
4. You'll get $15.50 free credit

#### 2. Get Your Credentials
- **Account SID**: Dashboard → Account Info → Account SID
- **Auth Token**: Dashboard → Account Info → Auth Token
- **Phone Number**: Phone Numbers → Manage → Buy a number ($1/month)

#### 3. Update .env File
```bash
TWILIO_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_TOKEN=your_actual_auth_token_here
TWILIO_FROM=+1234567890
```

#### 4. Test SMS
```bash
python -c "
from notifications import send_via_twilio
result = send_via_twilio('+15551234567', 'Real SMS test!')
print('Result:', result)
"
```

### Manual Email Setup

#### Gmail (Recommended)
1. Enable 2-Factor Authentication on your Google account
2. Go to [myaccount.google.com/security](https://myaccount.google.com/security)
3. Click "App passwords" → Generate password for "Campus System"
4. Use the 16-character password (not your regular password)

#### Update .env File
```bash
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASS=abcd-efgh-ijkl-mnop  # 16-char app password
SMTP_FROM=your-email@gmail.com
```

#### Test Email
```bash
python -c "
from notifications import send_via_smtp
send_via_smtp('your-email@gmail.com', 'Test', 'Real email working!')
"
```

### Other Email Providers

#### Outlook/Hotmail
```bash
SMTP_HOST=smtp-mail.outlook.com
SMTP_PORT=587
SMTP_USER=your-email@outlook.com
SMTP_PASS=your-password
```

#### Yahoo
```bash
SMTP_HOST=smtp.mail.yahoo.com
SMTP_PORT=587
SMTP_USER=your-email@yahoo.com
SMTP_PASS=your-password
```
*Note: Enable "Allow apps that use less secure sign in"*

### Testing Real Notifications

#### Via Web Interface
1. Start app: `python app.py`
2. Visit `/notifications`
3. Send test SMS/email to users

#### Via Command Line
```bash
# Test SMS to user ID 1
python -c "from notifications import send_notification; send_notification(1, 'Test SMS', 'sms')"

# Test email to user ID 1
python -c "from notifications import send_notification; send_notification(1, 'Test Email', 'email')"
```

### Cost Information

**Twilio SMS:**
- Free account: $15.50 credit
- Phone number: $1/month
- SMS cost: ~$0.0075 per message
- Monitor: [twilio.com/console](https://www.twilio.com/console)

**Email:**
- Gmail/Outlook/Yahoo: Free
- Custom SMTP: Provider-dependent

### Troubleshooting

**SMS Issues:**
- Check [Twilio Console](https://www.twilio.com/console) for errors
- Verify phone format: +1234567890
- Ensure account balance

**Email Issues:**
- Gmail: Must use App Password (not regular password)
- Check spam/junk folder
- Verify SMTP settings

**Common Errors:**
- `Mock mode active`: Credentials not set in .env
- `Authentication failed`: Wrong credentials
- `UnicodeDecodeError`: Recreate .env in UTF-8

### Security Best Practices

- Never commit .env file to git
- Use App Passwords for Gmail
- Rotate API keys regularly
- Monitor Twilio usage for unexpected charges
- Use environment variables in production

## Security Features
- Session-based authentication
- Role-based access control
- Input validation and sanitization
- Secure database operations

## Future Enhancements
- Advanced predictive analytics
- Mobile app integration
- Integration with calendar systems
- Advanced reporting with PDF generation
- Real-time dashboard updates via WebSockets

## Troubleshooting

### Report Generation Issues
If the "Generate Report" button is not working:

1. **Check Login Status**: Ensure you are logged in as an admin user
   - Username: `admin1`
   - Password: `1234`

2. **Date Range Selection**: Make sure the selected date range includes bookings
   - Test data includes bookings from April 2026
   - Try selecting dates like 2026-04-01 to 2026-04-30

3. **Use Test Button**: Click the "Generate Test Report (April 2026)" button for immediate testing

### Email/SMS Notification Issues
The system now works with mock notifications when credentials are not configured:

- **Email**: Prints mock email messages to console and logs
- **SMS**: Prints mock SMS messages (requires phone numbers in database)

To enable real notifications:

1. **Email Setup**:
   ```bash
   export SMTP_HOST=smtp.gmail.com
   export SMTP_PORT=587
   export SMTP_USER=your-email@gmail.com
   export SMTP_PASS=your-app-password
   export SMTP_FROM=your-email@gmail.com
   ```

2. **SMS Setup** (requires Twilio account):
   ```bash
   pip install twilio
   export TWILIO_SID=your-twilio-sid
   export TWILIO_TOKEN=your-twilio-token
   export TWILIO_FROM=+1234567890
   ```

3. **Database Setup**: Add email and phone fields to users:
   ```sql
   UPDATE users SET email='user@example.com', phone='+1234567890' WHERE id=1;
   ```

### Testing the System

1. **Start the Application**:
   ```bash
   python app.py
   ```

2. **Seed Test Data**:
   ```bash
   python seed_db.py
   ```

3. **Login as Admin**:
   - Go to `/login/admin`
   - Username: `admin1`, Password: `1234`

4. **Test Features**:
   - Analytics: Visit `/analytics`
   - Reports: Visit `/reports` and use the test button
   - Notifications: Visit `/notifications` and send test alerts

### Log Files
- `notifications.log`: Contains all notification attempts
- Flask console: Shows application logs and errors