import pytest
from booking_engine import process_booking_request, submit_booking
from database import get_db_connection, init_db, set_db_path
import os

@pytest.fixture(autouse=True)
def setup_test_db():
    # Use a separate test database
    test_db = "test_campus_facility.db"
    set_db_path(test_db)
    init_db()
    
    yield
    
    # Clean up after tests
    if os.path.exists(test_db):
        os.remove(test_db)

def test_successful_booking():
    request = {
        'user_id': 1,
        'facility_id': 2, # NRGF
        'start_time': '2026-04-01 10:00:00',
        'end_time': '2026-04-01 11:00:00'
    }
    result = process_booking_request(request)
    assert result['status'] == 'approved'
    assert 'booking_id' in result

def test_conflict_booking():
    # First booking
    request1 = {
        'user_id': 1,
        'facility_id': 2,
        'start_time': '2026-04-01 10:00:00',
        'end_time': '2026-04-01 11:00:00'
    }
    process_booking_request(request1)
    
    # Conflicting booking
    request2 = {
        'user_id': 2,
        'facility_id': 2,
        'start_time': '2026-04-01 10:30:00',
        'end_time': '2026-04-01 11:30:00'
    }
    result = process_booking_request(request2)
    assert result['status'] == 'rejected'
    assert result['reason'] == 'Time slot conflict'

def test_submit_booking_queue():
    # Test submission through the queue
    result = submit_booking(1, 2, '2026-04-01 14:00:00', '2026-04-01 15:00:00')
    assert result['status'] == 'approved'
