import pytest
from app import app
from database import get_db_connection, init_db, set_db_path
import os

@pytest.fixture
def client():
    # Use a separate test database
    test_db = "test_routes_campus.db"
    set_db_path(test_db)
    init_db()
    
    # Pre-populate with data
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("INSERT INTO users (name, role, password) VALUES (?,?,?)", ("admin1", "admin", "1234"))
    c.execute("INSERT INTO users (name, role, password) VALUES (?,?,?)", ("student1", "student", "1234"))
    conn.commit()
    conn.close()
    
    app.config['TESTING'] = True
    app.config['SECRET_KEY'] = 'testsecret'
    
    with app.test_client() as client:
        yield client
    
    # Clean up
    if os.path.exists(test_db):
        os.remove(test_db)

def test_index_route(client):
    rv = client.get('/')
    assert rv.status_code == 200
    assert b"Optimize Your" in rv.data or b"Campus" in rv.data

def test_login_student(client):
    rv = client.post('/login/student', data=dict(
        username="student1",
        password="1234"
    ), follow_redirects=True)
    assert b"student" in rv.data.lower()
    assert b"Book Facility" in rv.data

def test_login_admin(client):
    rv = client.post('/login/admin', data=dict(
        username="admin1",
        password="1234"
    ), follow_redirects=True)
    assert b"admin" in rv.data.lower()
    assert b"Analytics Dashboard" in rv.data

def test_analytics_route_unauthorized(client):
    # Try accessing analytics without login
    rv = client.get('/analytics', follow_redirects=True)
    assert b"Login" in rv.data or b"Optimize" in rv.data

def test_analytics_route_authorized(client):
    # Login as admin first
    client.post('/login/admin', data=dict(
        username="admin1",
        password="1234"
    ))
    rv = client.get('/analytics')
    assert rv.status_code == 200
    assert b"Facility Utilization Analytics" in rv.data

def test_api_analytics_data(client):
    client.post('/login/admin', data=dict(
        username="admin1",
        password="1234"
    ))
    rv = client.get('/api/analytics-data')
    assert rv.status_code == 200
    json_data = rv.get_json()
    assert 'facility_usage' in json_data
