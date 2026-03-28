from database import get_db_connection
from datetime import datetime, timedelta
import json

def get_utilization_stats():
    """
    Generates utilization statistics using data aggregation.
    """
    conn = get_db_connection()
    c = conn.cursor()

    # 1. Total bookings per facility (only approved)
    c.execute('''
        SELECT f.name, f.type, COUNT(b.id) as total_bookings
        FROM facilities f
        LEFT JOIN bookings b ON f.id = b.facility_id AND b.status = 'approved'
        GROUP BY f.id
    ''')
    facility_bookings = [dict(row) for row in c.fetchall()]

    # 2. Total hours booked and detailed time-based utilization tracking
    c.execute('''
        SELECT f.name, b.start_time, b.end_time
        FROM facilities f
        JOIN bookings b ON f.id = b.facility_id AND b.status = 'approved'
    ''')
    bookings_time = c.fetchall()

    hours_utilization = {}
    daily_usage = {}
    weekly_usage = {}
    hourly_usage = {}
    facility_time = {}
    monthly_usage = {}

    for row in bookings_time:
        fname = row['name']
        start_raw = row['start_time']
        end_raw = row['end_time']

        if start_raw is None or end_raw is None:
            continue

        start_str = start_raw.replace('Z', '+00:00') if isinstance(start_raw, str) else start_raw
        end_str = end_raw.replace('Z', '+00:00') if isinstance(end_raw, str) else end_raw

        try:
            start = datetime.fromisoformat(start_str)
            end = datetime.fromisoformat(end_str)
        except Exception:
            # fallback for naive strings
            try:
                start = datetime.fromisoformat(start_raw)
                end = datetime.fromisoformat(end_raw)
            except Exception:
                continue

        duration = max(0, (end - start).total_seconds() / 3600.0)

        facility_time[fname] = facility_time.get(fname, 0) + duration

        # Hourly usage (by hour of day)
        hour_key = start.strftime('%H')
        hourly_usage[hour_key] = hourly_usage.get(hour_key, 0) + duration

        # Daily usage
        day_key = start.strftime('%Y-%m-%d')
        daily_usage[day_key] = daily_usage.get(day_key, 0) + duration

        # Weekly usage (by week)
        iso_year, iso_week, _ = start.isocalendar()
        week_key = f"{iso_year}-W{iso_week:02d}"
        weekly_usage[week_key] = weekly_usage.get(week_key, 0) + duration

        # Monthly usage
        month_key = start.strftime('%Y-%m')
        monthly_usage[month_key] = monthly_usage.get(month_key, 0) + duration

    conn.close()

    peak_hour = max(hourly_usage, key=hourly_usage.get) if hourly_usage else 'N/A'
    peak_day = max(daily_usage, key=daily_usage.get) if daily_usage else 'N/A'
    busiest_facility = max(facility_time, key=facility_time.get) if facility_time else 'N/A'

    return {
        'bookings_count': facility_bookings,
        'hours_utilized': facility_time,
        'daily_usage': dict(sorted(daily_usage.items())),
        'weekly_usage': dict(sorted(weekly_usage.items())),
        'monthly_usage': dict(sorted(monthly_usage.items())),
        'hourly_usage': dict(sorted(hourly_usage.items())),
        'peak_hour': peak_hour,
        'peak_day': peak_day,
        'busiest_facility': busiest_facility
    }

def generate_usage_report(start_date=None, end_date=None, facility_id=None):
    """
    Generate detailed usage report for a date range and/or specific facility
    """
    conn = get_db_connection()
    c = conn.cursor()

    query_conditions = []
    params = []

    if start_date:
        # Ensure start_date is in proper format for SQLite
        if len(start_date) == 10:  # YYYY-MM-DD format
            start_date += " 00:00:00"
        query_conditions.append("b.start_time >= ?")
        params.append(start_date)

    if end_date:
        # Ensure end_date is in proper format for SQLite
        if len(end_date) == 10:  # YYYY-MM-DD format
            end_date += " 23:59:59"
        query_conditions.append("b.end_time <= ?")
        params.append(end_date)

    if facility_id:
        query_conditions.append("b.facility_id = ?")
        params.append(facility_id)

    where_clause = " AND ".join(query_conditions) if query_conditions else "1=1"

    # Get bookings data
    c.execute(f'''
        SELECT b.*, f.name as facility_name, f.type as facility_type, f.capacity,
               u.name as user_name, u.role as user_role
        FROM bookings b
        JOIN facilities f ON b.facility_id = f.id
        JOIN users u ON b.user_id = u.id
        WHERE b.status = 'approved' AND {where_clause}
        ORDER BY b.start_time
    ''', params)

    bookings = [dict(row) for row in c.fetchall()]

    # Calculate duration for each booking
    for booking in bookings:
        try:
            start = datetime.fromisoformat(booking['start_time'])
            end = datetime.fromisoformat(booking['end_time'])
            booking['duration_hours'] = round((end - start).total_seconds() / 3600, 1)
        except:
            booking['duration_hours'] = 0

    # Calculate utilization metrics
    total_bookings = len(bookings)
    total_hours = 0
    facility_usage = {}
    user_stats = {}
    status_distribution = {'approved': 0, 'pending': 0, 'rejected': 0}

    for booking in bookings:
        # Calculate duration
        start = datetime.fromisoformat(booking['start_time'])
        end = datetime.fromisoformat(booking['end_time'])
        duration = (end - start).total_seconds() / 3600.0
        total_hours += duration

        # Facility usage
        facility_usage[booking['facility_name']] = facility_usage.get(booking['facility_name'], 0) + duration

        # User stats
        user_key = f"{booking['user_name']} ({booking['user_role']})"
        user_stats[user_key] = user_stats.get(user_key, 0) + duration

        # Status distribution (though we're filtering for approved, keep for completeness)
        status_distribution[booking['status']] = status_distribution.get(booking['status'], 0) + 1

    conn.close()

    return {
        'total_bookings': total_bookings,
        'total_hours': round(total_hours, 2),
        'facility_usage': dict(sorted(facility_usage.items(), key=lambda x: x[1], reverse=True)),
        'user_stats': dict(sorted(user_stats.items(), key=lambda x: x[1], reverse=True)),
        'status_distribution': status_distribution,
        'bookings': bookings,
        'date_range': {'start': start_date, 'end': end_date}
    }

def get_peak_usage_analysis():
    """
    Advanced peak usage analysis including patterns and recommendations
    """
    stats = get_utilization_stats()

    # Analyze hourly patterns
    hourly_data = stats['hourly_usage']
    peak_hours = sorted(hourly_data.items(), key=lambda x: x[1], reverse=True)[:3]

    # Analyze daily patterns (last 30 days)
    daily_data = stats['daily_usage']
    recent_days = sorted(daily_data.items(), key=lambda x: x[0], reverse=True)[:30]
    avg_daily_usage = sum([day[1] for day in recent_days]) / len(recent_days) if recent_days else 0

    # Find busiest days
    busiest_days = sorted(daily_data.items(), key=lambda x: x[1], reverse=True)[:5]

    # Calculate utilization rates (assuming 8-hour operational day)
    operational_hours_per_day = 8
    utilization_rates = {}
    for facility, hours in stats['hours_utilized'].items():
        # This is approximate - we'd need total available hours for accurate calculation
        utilization_rates[facility] = min(100, (hours / (len(daily_data) * operational_hours_per_day)) * 100)

    return {
        'peak_hours': peak_hours,
        'avg_daily_usage': round(avg_daily_usage, 2),
        'busiest_days': busiest_days,
        'utilization_rates': utilization_rates,
        'recommendations': generate_recommendations(stats)
    }

def generate_recommendations(stats):
    """
    Generate actionable recommendations based on usage patterns
    """
    recommendations = []

    # Peak hour recommendations
    peak_hour = stats['peak_hour']
    if peak_hour != 'N/A':
        hour_int = int(peak_hour)
        if 9 <= hour_int <= 11:
            recommendations.append("Consider extending morning availability or adding more facilities during peak morning hours")
        elif 14 <= hour_int <= 16:
            recommendations.append("Afternoon peak suggests high demand - consider capacity expansion")

    # Facility utilization recommendations
    facility_usage = stats['hours_utilized']
    if facility_usage:
        max_usage = max(facility_usage.values())
        min_usage = min(facility_usage.values())

        if max_usage > min_usage * 2:
            recommendations.append("Significant utilization disparity detected - consider redistributing resources")

    # Low utilization facilities
    low_utilization = [name for name, hours in facility_usage.items() if hours < 10]  # arbitrary threshold
    if low_utilization:
        recommendations.append(f"Consider reviewing usage of underutilized facilities: {', '.join(low_utilization[:3])}")

    return recommendations if recommendations else ["System performing optimally - no specific recommendations at this time"]
