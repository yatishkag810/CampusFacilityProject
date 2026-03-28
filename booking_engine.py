import queue
import threading
from database import get_db_connection

# A Queue to hold booking requests
booking_queue = queue.Queue()

def log_action(user_id, action):
    conn = get_db_connection()
    conn.execute('INSERT INTO user_logs (user_id, action) VALUES (?, ?)', (user_id, action))
    conn.commit()
    conn.close()

def process_booking_request(request):
    """
    Process a single booking request safely to resolve slot conflicts.
    request: dict with user_id, facility_id, start_time, end_time
    """
    user_id = request['user_id']
    facility_id = request['facility_id']
    start_time = request['start_time']
    end_time = request['end_time']
    
    conn = get_db_connection()
    c = conn.cursor()
    
    try:
        # Check for conflicts
        # Overlap logic: (ExistingStart < NewEnd) AND (ExistingEnd > NewStart)
        c.execute('''
            SELECT * FROM bookings 
            WHERE facility_id = ? AND status = 'approved'
            AND start_time < ? AND end_time > ?
        ''', (facility_id, end_time, start_time))
        
        conflicts = c.fetchall()
        
        if len(conflicts) > 0:
            # Conflict detected -> reject
            c.execute('''
                INSERT INTO bookings (user_id, facility_id, start_time, end_time, status)
                VALUES (?, ?, ?, ?, 'rejected')
            ''', (user_id, facility_id, start_time, end_time))
            booking_id = c.lastrowid
            
            # Inline logging to avoid db lock from nested connection
            c.execute('INSERT INTO user_logs (user_id, action) VALUES (?, ?)', (user_id, f"Booking request rejected (Conflict) for facility {facility_id}"))
            
            conn.commit()
            return {"status": "rejected", "booking_id": booking_id, "reason": "Time slot conflict"}
        else:
            # Clear to book
            c.execute('''
                INSERT INTO bookings (user_id, facility_id, start_time, end_time, status)
                VALUES (?, ?, ?, ?, 'approved')
            ''', (user_id, facility_id, start_time, end_time))
            booking_id = c.lastrowid
            
            # Inline logging to avoid db lock
            c.execute('INSERT INTO user_logs (user_id, action) VALUES (?, ?)', (user_id, f"Booking approved for facility {facility_id}"))
            
            conn.commit()
            return {"status": "approved", "booking_id": booking_id}
            
    except Exception as e:
        conn.rollback()
        print(f"Error processing booking: {e}")
        return {"status": "error", "reason": str(e)}
    finally:
        conn.close()

def booking_worker():
    """
    Background worker that continuously processes the booking queue.
    """
    while True:
        request, result_container = booking_queue.get()
        if request is None:
            break
        
        # Process booking
        result = process_booking_request(request)
        
        # Pass result back via container references
        result_container['result'] = result
        
        booking_queue.task_done()

# Start the worker thread
worker_thread = threading.Thread(target=booking_worker, daemon=True)
worker_thread.start()

def submit_booking(user_id, facility_id, start_time, end_time):
    """
    Submit a booking request to the queue and wait for the result.
    """
    request = {
        'user_id': user_id,
        'facility_id': facility_id,
        'start_time': start_time,
        'end_time': end_time
    }
    result_container = {}
    
    # Put into queue
    booking_queue.put((request, result_container))
    
    # Wait for the queue to process this task
    booking_queue.join()
    
    return result_container.get('result', {"status": "error"})
