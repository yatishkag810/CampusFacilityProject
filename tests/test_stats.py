import pytest
from stats import get_utilization_stats, generate_usage_report, get_peak_usage_analysis
from database import get_db_connection, init_db, set_db_path
import os
from datetime import datetime, timedelta

@pytest.fixture(autouse=True)
def setup_test_db():
    test_db = "test_stats_campus.db"
    set_db_path(test_db)
    init_db()
    
    # Pre-populate with some data
    conn = get_db_connection()
    c = conn.cursor()
    
    # Add a user
    c.execute("INSERT INTO users (name, role, password) VALUES (?,?,?)", ("testuser", "student", "1234"))
    user_id = c.lastrowid
    
    # Add some bookings (approved)
    start1 = "2026-04-01 10:00:00"
    end1 = "2026-04-01 12:00:00"
    c.execute("INSERT INTO bookings (user_id, facility_id, start_time, end_time, status) VALUES (?,?,?,?,?)",
              (user_id, 2, start1, end1, 'approved'))
    
    start2 = "2026-04-01 14:00:00"
    end2 = "2026-04-01 15:00:00"
    c.execute("INSERT INTO bookings (user_id, facility_id, start_time, end_time, status) VALUES (?,?,?,?,?)",
              (user_id, 2, start2, end2, 'approved'))
    
    conn.commit()
    conn.close()
    
    yield
    
    if os.path.exists(test_db):
        os.remove(test_db)

def test_utilization_stats():
    stats = get_utilization_stats()
    assert stats['hours_utilized']['NRGF'] == 3.0 
    
    assert stats['peak_hour'] in ['10', '14']
    assert stats['busiest_facility'] == 'NRGF'

def test_usage_report():
    report = generate_usage_report(start_date="2026-04-01", end_date="2026-04-01")
    assert report['total_bookings'] == 2
    assert report['total_hours'] == 3.0
    assert 'NRGF' in report['facility_usage']

def test_peak_usage_analysis():
    analysis = get_peak_usage_analysis()
    assert analysis['avg_daily_usage'] == 3.0
    assert len(analysis['peak_hours']) >= 1
    assert 'NRGF' in analysis['utilization_rates']
