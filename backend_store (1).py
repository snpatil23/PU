import os
import sqlite3
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import pandas as pd
import json
from models import MessageLog, AdminSummary

try:
    import psycopg2
    import psycopg2.extras
    POSTGRES_AVAILABLE = True
except ImportError:
    POSTGRES_AVAILABLE = False
    logging.warning("PostgreSQL adapter not available, falling back to SQLite")

class DatabaseManager:
    """Database manager with PostgreSQL/SQLite fallback"""
    
    def __init__(self):
        self.db_url = os.getenv("DATABASE_URL")
        self.use_postgres = POSTGRES_AVAILABLE and self.db_url
        self.connection = None
        
        if not self.use_postgres:
            # Use SQLite fallback
            db_path = os.getenv("SQLITE_DB_PATH", "campus_assistant.db")
            self.db_url = f"sqlite:///{db_path}"
            logging.info(f"Using SQLite database: {db_path}")
        else:
            logging.info("Using PostgreSQL database")
    
    async def initialize(self):
        """Initialize database tables"""
        try:
            if self.use_postgres:
                await self._init_postgres()
            else:
                await self._init_sqlite()
            
            logging.info("Database initialized successfully")
        except Exception as e:
            logging.error(f"Database initialization failed: {e}")
            raise
    
    async def _init_postgres(self):
        """Initialize PostgreSQL tables"""
        import psycopg2
        
        conn = psycopg2.connect(self.db_url)
        cursor = conn.cursor()
        
        # Create message_logs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS message_logs (
                id SERIAL PRIMARY KEY,
                session_id VARCHAR(255) NOT NULL,
                user_text TEXT NOT NULL,
                detected_lang VARCHAR(10) NOT NULL,
                reply_text TEXT NOT NULL,
                source VARCHAR(500),
                confidence FLOAT NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_session_id (session_id),
                INDEX idx_timestamp (timestamp),
                INDEX idx_confidence (confidence)
            )
        """)
        
        # Create sessions table for context
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id VARCHAR(255) PRIMARY KEY,
                context_data TEXT,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        cursor.close()
        conn.close()
    
    async def _init_sqlite(self):
        """Initialize SQLite tables"""
        db_path = self.db_url.replace("sqlite:///", "")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Create message_logs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS message_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                user_text TEXT NOT NULL,
                detected_lang TEXT NOT NULL,
                reply_text TEXT NOT NULL,
                source TEXT,
                confidence REAL NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create indexes for better performance
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_session_id ON message_logs(session_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON message_logs(timestamp)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_confidence ON message_logs(confidence)")
        
        # Create sessions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                context_data TEXT,
                last_updated DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        cursor.close()
        conn.close()
    
    async def log_message(self, session_id: str, user_text: str, detected_lang: str, 
                         reply_text: str, source: str, confidence: float):
        """Log a chat message"""
        try:
            if self.use_postgres:
                await self._log_message_postgres(session_id, user_text, detected_lang, 
                                               reply_text, source, confidence)
            else:
                await self._log_message_sqlite(session_id, user_text, detected_lang,
                                             reply_text, source, confidence)
        except Exception as e:
            logging.error(f"Error logging message: {e}")
    
    async def _log_message_postgres(self, session_id: str, user_text: str, detected_lang: str,
                                   reply_text: str, source: str, confidence: float):
        """Log message to PostgreSQL"""
        import psycopg2
        
        conn = psycopg2.connect(self.db_url)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO message_logs 
            (session_id, user_text, detected_lang, reply_text, source, confidence)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (session_id, user_text, detected_lang, reply_text, source, confidence))
        
        conn.commit()
        cursor.close()
        conn.close()
    
    async def _log_message_sqlite(self, session_id: str, user_text: str, detected_lang: str,
                                 reply_text: str, source: str, confidence: float):
        """Log message to SQLite"""
        db_path = self.db_url.replace("sqlite:///", "")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO message_logs 
            (session_id, user_text, detected_lang, reply_text, source, confidence)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (session_id, user_text, detected_lang, reply_text, source, confidence))
        
        conn.commit()
        cursor.close()
        conn.close()
    
    async def get_recent_logs(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent conversation logs"""
        try:
            if self.use_postgres:
                return await self._get_recent_logs_postgres(limit)
            else:
                return await self._get_recent_logs_sqlite(limit)
        except Exception as e:
            logging.error(f"Error getting recent logs: {e}")
            return []
    
    async def _get_recent_logs_postgres(self, limit: int) -> List[Dict[str, Any]]:
        """Get recent logs from PostgreSQL"""
        import psycopg2.extras
        
        conn = psycopg2.connect(self.db_url)
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        cursor.execute("""
            SELECT * FROM message_logs 
            ORDER BY timestamp DESC 
            LIMIT %s
        """, (limit,))
        
        logs = cursor.fetchall()
        cursor.close()
        conn.close()
        
        return [dict(log) for log in logs]
    
    async def _get_recent_logs_sqlite(self, limit: int) -> List[Dict[str, Any]]:
        """Get recent logs from SQLite"""
        db_path = self.db_url.replace("sqlite:///", "")
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row  # Enable dict-like access
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM message_logs 
            ORDER BY timestamp DESC 
            LIMIT ?
        """, (limit,))
        
        logs = cursor.fetchall()
        cursor.close()
        conn.close()
        
        return [dict(log) for log in logs]
    
    async def get_admin_summary(self) -> AdminSummary:
        """Get admin dashboard summary"""
        try:
            if self.use_postgres:
                return await self._get_admin_summary_postgres()
            else:
                return await self._get_admin_summary_sqlite()
        except Exception as e:
            logging.error(f"Error getting admin summary: {e}")
            return AdminSummary(
                total_queries=0,
                total_sessions=0,
                unresolved_count=0,
                avg_confidence=0.0,
                language_distribution={},
                intent_distribution={},
                recent_activity=[]
            )
    
    async def _get_admin_summary_sqlite(self) -> AdminSummary:
        """Get admin summary from SQLite"""
        db_path = self.db_url.replace("sqlite:///", "")
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Total queries
        cursor.execute("SELECT COUNT(*) as count FROM message_logs")
        total_queries = cursor.fetchone()['count']
        
        # Total sessions
        cursor.execute("SELECT COUNT(DISTINCT session_id) as count FROM message_logs")
        total_sessions = cursor.fetchone()['count']
        
        # Unresolved (low confidence) queries
        cursor.execute("SELECT COUNT(*) as count FROM message_logs WHERE confidence < 0.35")
        unresolved_count = cursor.fetchone()['count']
        
        # Average confidence
        cursor.execute("SELECT AVG(confidence) as avg_conf FROM message_logs")
        avg_result = cursor.fetchone()
        avg_confidence = float(avg_result['avg_conf']) if avg_result['avg_conf'] else 0.0
        
        # Language distribution
        cursor.execute("""
            SELECT detected_lang, COUNT(*) as count 
            FROM message_logs 
            GROUP BY detected_lang 
            ORDER BY count DESC
        """)
        lang_dist = {row['detected_lang']: row['count'] for row in cursor.fetchall()}
        
        # Intent distribution (from source)
        cursor.execute("""
            SELECT source, COUNT(*) as count 
            FROM message_logs 
            WHERE source != 'Fallback System' AND source != 'Error Handler'
            GROUP BY source 
            ORDER BY count DESC 
            LIMIT 10
        """)
        intent_dist = {row['source']: row['count'] for row in cursor.fetchall()}
        
        # Recent activity
        cursor.execute("""
            SELECT session_id, user_text, reply_text, confidence, timestamp 
            FROM message_logs 
            ORDER BY timestamp DESC 
            LIMIT 10
        """)
        recent_activity = [
            {
                'session_id': row['session_id'],
                'user_text': row['user_text'][:100] + '...' if len(row['user_text']) > 100 else row['user_text'],
                'reply_text': row['reply_text'][:100] + '...' if len(row['reply_text']) > 100 else row['reply_text'],
                'confidence': row['confidence'],
                'timestamp': row['timestamp']
            }
            for row in cursor.fetchall()
        ]
        
        cursor.close()
        conn.close()
        
        return AdminSummary(
            total_queries=total_queries,
            total_sessions=total_sessions,
            unresolved_count=unresolved_count,
            avg_confidence=avg_confidence,
            language_distribution=lang_dist,
            intent_distribution=intent_dist,
            recent_activity=recent_activity
        )
    
    async def _get_admin_summary_postgres(self) -> AdminSummary:
        """Get admin summary from PostgreSQL"""
        import psycopg2.extras
        
        conn = psycopg2.connect(self.db_url)
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Total queries
        cursor.execute("SELECT COUNT(*) as count FROM message_logs")
        total_queries = cursor.fetchone()['count']
        
        # Total sessions
        cursor.execute("SELECT COUNT(DISTINCT session_id) as count FROM message_logs")
        total_sessions = cursor.fetchone()['count']
        
        # Unresolved queries
        cursor.execute("SELECT COUNT(*) as count FROM message_logs WHERE confidence < 0.35")
        unresolved_count = cursor.fetchone()['count']
        
        # Average confidence
        cursor.execute("SELECT AVG(confidence) as avg_conf FROM message_logs")
        avg_result = cursor.fetchone()
        avg_confidence = float(avg_result['avg_conf']) if avg_result['avg_conf'] else 0.0
        
        # Language distribution
        cursor.execute("""
            SELECT detected_lang, COUNT(*) as count 
            FROM message_logs 
            GROUP BY detected_lang 
            ORDER BY count DESC
        """)
        lang_dist = {row['detected_lang']: row['count'] for row in cursor.fetchall()}
        
        # Intent distribution
        cursor.execute("""
            SELECT source, COUNT(*) as count 
            FROM message_logs 
            WHERE source != 'Fallback System' AND source != 'Error Handler'
            GROUP BY source 
            ORDER BY count DESC 
            LIMIT 10
        """)
        intent_dist = {row['source']: row['count'] for row in cursor.fetchall()}
        
        # Recent activity
        cursor.execute("""
            SELECT session_id, user_text, reply_text, confidence, timestamp 
            FROM message_logs 
            ORDER BY timestamp DESC 
            LIMIT 10
        """)
        recent_activity = [
            {
                'session_id': row['session_id'],
                'user_text': row['user_text'][:100] + '...' if len(row['user_text']) > 100 else row['user_text'],
                'reply_text': row['reply_text'][:100] + '...' if len(row['reply_text']) > 100 else row['reply_text'],
                'confidence': row['confidence'],
                'timestamp': row['timestamp'].isoformat() if row['timestamp'] else None
            }
            for row in cursor.fetchall()
        ]
        
        cursor.close()
        conn.close()
        
        return AdminSummary(
            total_queries=total_queries,
            total_sessions=total_sessions,
            unresolved_count=unresolved_count,
            avg_confidence=avg_confidence,
            language_distribution=lang_dist,
            intent_distribution=intent_dist,
            recent_activity=recent_activity
        )
    
    async def get_unresolved_queries(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get unresolved (low confidence) queries"""
        try:
            if self.use_postgres:
                return await self._get_unresolved_postgres(limit)
            else:
                return await self._get_unresolved_sqlite(limit)
        except Exception as e:
            logging.error(f"Error getting unresolved queries: {e}")
            return []
    
    async def _get_unresolved_sqlite(self, limit: int) -> List[Dict[str, Any]]:
        """Get unresolved queries from SQLite"""
        db_path = self.db_url.replace("sqlite:///", "")
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT session_id, user_text, reply_text, confidence, timestamp 
            FROM message_logs 
            WHERE confidence < 0.35 
            ORDER BY timestamp DESC 
            LIMIT ?
        """, (limit,))
        
        unresolved = [dict(row) for row in cursor.fetchall()]
        cursor.close()
        conn.close()
        
        return unresolved
    
    async def _get_unresolved_postgres(self, limit: int) -> List[Dict[str, Any]]:
        """Get unresolved queries from PostgreSQL"""
        import psycopg2.extras
        
        conn = psycopg2.connect(self.db_url)
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        cursor.execute("""
            SELECT session_id, user_text, reply_text, confidence, timestamp 
            FROM message_logs 
            WHERE confidence < 0.35 
            ORDER BY timestamp DESC 
            LIMIT %s
        """, (limit,))
        
        unresolved = [dict(row) for row in cursor.fetchall()]
        cursor.close()
        conn.close()
        
        return unresolved
    
    async def export_logs_to_csv(self, output_path: str, days: int = 30):
        """Export logs to CSV for analysis"""
        try:
            if self.use_postgres:
                await self._export_logs_postgres(output_path, days)
            else:
                await self._export_logs_sqlite(output_path, days)
        except Exception as e:
            logging.error(f"Error exporting logs: {e}")
            raise
    
    async def _export_logs_sqlite(self, output_path: str, days: int):
        """Export SQLite logs to CSV"""
        db_path = self.db_url.replace("sqlite:///", "")
        conn = sqlite3.connect(db_path)
        
        # Calculate date threshold
        date_threshold = (datetime.now() - timedelta(days=days)).isoformat()
        
        query = """
            SELECT * FROM message_logs 
            WHERE timestamp >= ? 
            ORDER BY timestamp DESC
        """
        
        df = pd.read_sql_query(query, conn, params=(date_threshold,))
        df.to_csv(output_path, index=False)
        
        conn.close()
        logging.info(f"Exported {len(df)} logs to {output_path}")
    
    async def _export_logs_postgres(self, output_path: str, days: int):
        """Export PostgreSQL logs to CSV"""
        import psycopg2
        
        conn = psycopg2.connect(self.db_url)
        
        # Calculate date threshold
        date_threshold = datetime.now() - timedelta(days=days)
        
        query = """
            SELECT * FROM message_logs 
            WHERE timestamp >= %s 
            ORDER BY timestamp DESC
        """
        
        df = pd.read_sql_query(query, conn, params=(date_threshold,))
        df.to_csv(output_path, index=False)
        
        conn.close()
        logging.info(f"Exported {len(df)} logs to {output_path}")