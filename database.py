import sqlite3
import os

# Use environment variable for DB path, default to local 'campus_facility.db'
DB_PATH = os.getenv('DB_PATH', 'campus_facility.db')

# Ensure the database directory exists (useful for persistent volumes like /data/)
db_dir = os.path.dirname(DB_PATH)
if db_dir and not os.path.exists(db_dir):
    os.makedirs(db_dir, exist_ok=True)

def set_db_path(path):
    global DB_PATH
    DB_PATH = path


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    c = conn.cursor()
    
    # Create tables
    c.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            password TEXT NOT NULL DEFAULT '1234',
            role TEXT NOT NULL,
            email TEXT,
            phone TEXT
        );
        
        CREATE TABLE IF NOT EXISTS facilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT NOT NULL,
            capacity INTEGER NOT NULL
        );
        
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            facility_id INTEGER NOT NULL,
            start_time DATETIME NOT NULL,
            end_time DATETIME NOT NULL,
            status TEXT NOT NULL,
            reminder_sent INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (facility_id) REFERENCES facilities (id)
        );
        
        CREATE TABLE IF NOT EXISTS user_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            action TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        );
        
        -- Create indexes for performance optimization
        CREATE INDEX IF NOT EXISTS idx_bookings_facility_time ON bookings (facility_id, start_time, end_time);
        CREATE INDEX IF NOT EXISTS idx_bookings_user_id ON bookings (user_id);
    ''')
    
    # Ensure facilities include requested additions and remove deprecated ones
    desired_facilities = [
        ('Seminar Hall-5 (SH 5)', 'seminar_hall', 200),
        ('NRGF', 'classroom', 80),
        ('Room 116', 'classroom', 80),
        ('Room 115', 'classroom', 80),
        ('DS Lab', 'lab', 40),
        ('IOT Lab', 'lab', 30),
        ('Computing Lab', 'lab', 50),
        ('PL', 'lab', 30),
        ('Library', 'library', 120),
        ('Basketball Court', 'sports', 20),
        ('Badminton Court', 'sports', 4),
        ('Cricket Ground', 'sports', 22),
    ]

    remove_names = [
        'Tennis Court',
        'Physics Lab',
        'Computer Lab',
        'Main Hall',
        'Computing Lab (CL)',
    ]

    # Insert desired facilities if missing
    for name, ftype, cap in desired_facilities:
        c.execute('SELECT id FROM facilities WHERE name=?', (name,))
        if c.fetchone() is None:
            c.execute('INSERT INTO facilities (name, type, capacity) VALUES (?, ?, ?)', (name, ftype, cap))

    # Remove unwanted facilities
    for name in remove_names:
        c.execute('DELETE FROM facilities WHERE name=?', (name,))

    # Extra cleanup by keyword in case old entries have variant names
    c.execute("DELETE FROM facilities WHERE name LIKE '%Tennis%' OR name LIKE '%Physics Lab%' OR name LIKE '%Computer Lab%' OR name LIKE '%Main Hall%' OR name LIKE '%Main Seminar Hall%'")

    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
    print("Database initialized successfully.")
