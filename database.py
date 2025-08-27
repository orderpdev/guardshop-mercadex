import sqlite3
import os
from datetime import datetime, date, timedelta
from contextlib import contextmanager

class Visit:
    def __init__(self, id, entry_time, exit_time, video_filename, status, camera_id):
        self.id = id
        self.entry_time = entry_time
        self.exit_time = exit_time
        self.video_filename = video_filename
        self.status = status
        self.camera_id = camera_id

class Database:
    def __init__(self, db_path='guardshop.db'):
        self.db_path = db_path
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def init_db(self):
        """Initialize the database with required tables"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Create visits table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS visits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    entry_time TIMESTAMP NOT NULL,
                    exit_time TIMESTAMP,
                    video_filename TEXT NOT NULL,
                    status TEXT DEFAULT 'unknown',
                    camera_id TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create payments table (for future integration)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS payments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    visit_id INTEGER,
                    payment_time TIMESTAMP NOT NULL,
                    amount DECIMAL(10,2),
                    payment_method TEXT,
                    transaction_id TEXT,
                    status TEXT DEFAULT 'completed',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (visit_id) REFERENCES visits (id)
                )
            ''')
            
            # Create index for faster queries
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_visits_entry_time 
                ON visits (entry_time)
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_visits_camera_id 
                ON visits (camera_id)
            ''')
            
            conn.commit()
            print("Database initialized successfully")
    
    def start_visit(self, entry_time, video_filename, camera_id):
        """Start a new visit record"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO visits (entry_time, video_filename, camera_id)
                VALUES (?, ?, ?)
            ''', (entry_time, video_filename, camera_id))
            conn.commit()
            return cursor.lastrowid
    
    def end_visit(self, visit_id, exit_time):
        """End a visit record"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE visits 
                SET exit_time = ? 
                WHERE id = ?
            ''', (exit_time, visit_id))
            conn.commit()
    
    def get_visits_by_date(self, target_date):
        """Get all visits for a specific date"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Convert date to string for SQL query
            date_str = target_date.strftime('%Y-%m-%d')
            
            cursor.execute('''
                SELECT id, entry_time, exit_time, video_filename, status, camera_id
                FROM visits 
                WHERE DATE(entry_time) = ?
                ORDER BY entry_time DESC
            ''', (date_str,))
            
            visits = []
            for row in cursor.fetchall():
                # Parse datetime strings back to datetime objects
                entry_time = datetime.fromisoformat(row['entry_time'])
                exit_time = datetime.fromisoformat(row['exit_time']) if row['exit_time'] else None
                
                visit = Visit(
                    id=row['id'],
                    entry_time=entry_time,
                    exit_time=exit_time,
                    video_filename=row['video_filename'],
                    status=row['status'],
                    camera_id=row['camera_id']
                )
                visits.append(visit)
            
            return visits
    
    def get_visit_by_id(self, visit_id):
        """Get a specific visit by ID"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, entry_time, exit_time, video_filename, status, camera_id
                FROM visits 
                WHERE id = ?
            ''', (visit_id,))
            
            row = cursor.fetchone()
            if row:
                entry_time = datetime.fromisoformat(row['entry_time'])
                exit_time = datetime.fromisoformat(row['exit_time']) if row['exit_time'] else None
                
                return Visit(
                    id=row['id'],
                    entry_time=entry_time,
                    exit_time=exit_time,
                    video_filename=row['video_filename'],
                    status=row['status'],
                    camera_id=row['camera_id']
                )
            return None
    
    def update_visit_status(self, visit_id, status):
        """Update the status of a visit"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE visits 
                SET status = ? 
                WHERE id = ?
            ''', (status, visit_id))
            conn.commit()
    
    def get_recent_visits(self, limit=50):
        """Get the most recent visits"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, entry_time, exit_time, video_filename, status, camera_id
                FROM visits 
                ORDER BY entry_time DESC 
                LIMIT ?
            ''', (limit,))
            
            visits = []
            for row in cursor.fetchall():
                entry_time = datetime.fromisoformat(row['entry_time'])
                exit_time = datetime.fromisoformat(row['exit_time']) if row['exit_time'] else None
                
                visit = Visit(
                    id=row['id'],
                    entry_time=entry_time,
                    exit_time=exit_time,
                    video_filename=row['video_filename'],
                    status=row['status'],
                    camera_id=row['camera_id']
                )
                visits.append(visit)
            
            return visits
    
    def cleanup_old_visits(self, days_to_keep=30):
        """Remove visit records older than specified days"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)
            cursor.execute('''
                DELETE FROM visits 
                WHERE entry_time < ?
            ''', (cutoff_date,))
            conn.commit()
            return cursor.rowcount
