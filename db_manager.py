import sqlite3
import json
from datetime import datetime

# Попытка импорта настроек, если они есть
try:
    from config import settings
    DB_NAME = "trendscout_storage.db"
except ImportError:
    DB_NAME = "trendscout_storage.db"

class DBManager:
    """
    SQL DATABASE MANAGER (Storage Layer).
    Creates a local file database (trendscout_storage.db).
    """
    
    def __init__(self):
        # Подключаемся к файлу базы данных
        self.db_name = DB_NAME
        self.init_db()

    def get_connection(self):
        return sqlite3.connect(self.db_name, check_same_thread=False)

    def init_db(self):
        """Создает таблицы, если их нет"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Таблица Видео
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS videos (
                id TEXT PRIMARY KEY,
                author TEXT,
                caption TEXT,
                views INTEGER,
                likes INTEGER,
                comments INTEGER,
                shares INTEGER,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица Результатов (Palantir Score)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS analysis_results (
                video_id TEXT,
                score REAL,
                status TEXT,
                details_json TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(video_id) REFERENCES videos(id)
            )
        ''')
        
        conn.commit()
        conn.close()

    def save_videos(self, videos_list):
        """Сохраняет видео"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        count = 0
        for v in videos_list:
            # Безопасное извлечение данных из объекта или словаря
            if isinstance(v, dict):
                vid_id = v.get('id', 'unknown')
                author = v.get('author_username', 'unknown')
                caption = v.get('caption', '')
                views = v.get('views', 0)
            else:
                vid_id = getattr(v, 'id', 'unknown')
                author = getattr(v, 'author_username', 'unknown')
                caption = getattr(v, 'caption', '') or getattr(v, 'desc', '')
                views = getattr(v, 'views', 0)
            
            cursor.execute('''
                INSERT OR REPLACE INTO videos (id, author, caption, views)
                VALUES (?, ?, ?, ?)
            ''', (str(vid_id), author, caption, views))
            count += 1
            
        conn.commit()
        conn.close()
        print(f"💾 SQL: Saved {count} items.")

    def save_score(self, vid_id, score_data):
        """Сохраняет результат анализа"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO analysis_results (video_id, score, status, details_json)
            VALUES (?, ?, ?, ?)
        ''', (str(vid_id), score_data['score'], score_data['status'], json.dumps(score_data['details'])))
        conn.commit()
        conn.close()