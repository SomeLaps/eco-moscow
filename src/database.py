import psycopg2
from psycopg2.extras import RealDictCursor
import pandas as pd
from sqlalchemy import create_engine
import os
from dotenv import load_dotenv
from pathlib import Path
import sys


def load_env():
    # Ищем .env в текущей директории и родительских
    current = Path.cwd()
    for _ in range(3):  # Поднимаемся максимум на 3 уровня
        env_path = current / '.env'
        if env_path.exists():
            load_dotenv(env_path)
            print(f"✓ Загружен .env из: {env_path}")
            return
        current = current.parent
    print("⚠ Файл .env не найден. Используются значения по умолчанию.")


load_env()


class Database:
    def __init__(self):
        self.conn_params = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': os.getenv('DB_PORT', '5432'),
            'database': os.getenv('DB_NAME', 'eco_moscow_db'),
            'user': os.getenv('DB_USER', 'eco_moscow'),
            'password': os.getenv('DB_PASSWORD', '')
        }
        self.engine = None

    def get_connection(self):
        """Получить соединение"""
        return psycopg2.connect(**self.conn_params)

    def get_engine(self):
        """Получить SQLAlchemy engine для pandas"""
        if not self.engine:
            conn_str = f"postgresql://{self.conn_params['user']}:{self.conn_params['password']}@" \
                       f"{self.conn_params['host']}:{self.conn_params['port']}/{self.conn_params['database']}"
            self.engine = create_engine(conn_str)
        return self.engine

    def test_connection(self):
        """Тест подключения"""
        try:
            conn = self.get_connection()
            print("✓ Подключение к базе данных успешно!")
            conn.close()
            return True
        except:
            return False

    def fetch_all(self, query, params=None):
        """Получить все результаты запроса"""
        conn = self.get_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        try:
            cursor.execute(query, params)
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    def get_district_averages(self):
        """Получить средние показатели по районам"""
        # Для виртуального датчика Москвы используем другой запрос
        query = """
            SELECT 
                s.district,
                ROUND(AVG(m.pm25)::NUMERIC, 2) as avg_pm25,
                ROUND(AVG(m.no2)::NUMERIC, 2) as avg_no2,
                ROUND(AVG(m.so2)::NUMERIC, 2) as avg_so2,
                ROUND(AVG(m.co)::NUMERIC, 2) as avg_co,
                COUNT(*) as measurement_count
            FROM measurements m
            JOIN sensors s ON m.sensor_id = s.id
            WHERE m.timestamp > NOW() - INTERVAL '7 days'
            GROUP BY s.district
        """
        return pd.read_sql(query, self.get_engine())

    def insert_sensors(self, sensors_data):
        """Вставить данные о датчиках"""
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            for sensor in sensors_data:
                cursor.execute("""
                    INSERT INTO sensors (id, name, district, lat, lon)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name,
                        district = EXCLUDED.district,
                        lat = EXCLUDED.lat,
                        lon = EXCLUDED.lon
                """, (
                    sensor['id'],
                    sensor['name'],
                    sensor['district'],
                    sensor['lat'],
                    sensor['lon']
                ))
            conn.commit()
        finally:
            cursor.close()
            conn.close()

    def insert_measurements(self, measurements_data):
        """Вставить измерения"""
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            for m in measurements_data:
                cursor.execute("""
                    INSERT INTO measurements 
                        (sensor_id, timestamp, pm25, no2, so2, co)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (sensor_id, timestamp) DO UPDATE SET
                        pm25 = EXCLUDED.pm25,
                        no2 = EXCLUDED.no2,
                        so2 = EXCLUDED.so2,
                        co = EXCLUDED.co
                """, (
                    m['sensor_id'],
                    m['timestamp'],
                    m['pm25'],
                    m['no2'],
                    m['so2'],
                    m['co']
                ))
            conn.commit()
        finally:
            cursor.close()
            conn.close()

    def insert_weather(self, weather_data):
        """Вставить метеоданные"""
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            for w in weather_data:
                cursor.execute("""
                    INSERT INTO weather 
                        (sensor_id, timestamp, temperature, humidity, pressure)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (sensor_id, timestamp) DO UPDATE SET
                        temperature = EXCLUDED.temperature,
                        humidity = EXCLUDED.humidity,
                        pressure = EXCLUDED.pressure
                """, (
                    w['sensor_id'],
                    w['timestamp'],
                    w.get('temperature'),
                    w.get('humidity'),
                    w.get('pressure')
                ))
            conn.commit()
        finally:
            cursor.close()
            conn.close()

    def get_sensor_data(self, sensor_id=None, days=7):
        """
        Получить исторические данные для датчика(ов)

        Args:
            sensor_id: ID датчика (None для всех датчиков)
            days: количество дней для анализа (по умолчанию 7)

        Returns:
            pandas.DataFrame с колонками:
            - sensor_id, name, district, lat, lon
            - timestamp
            - pm25, no2, so2, co (качество воздуха)
            - temperature, humidity, pressure (погода)
        """
        # Базовый запрос с объединением измерений и погоды
        query = """
            SELECT 
                s.id as sensor_id,
                s.name,
                s.district,
                s.lat,
                s.lon,
                m.timestamp,
                m.pm25,
                m.no2,
                m.so2,
                m.co,
                w.temperature,
                w.humidity,
                w.pressure
            FROM sensors s
            LEFT JOIN measurements m 
                ON s.id = m.sensor_id 
                AND m.timestamp > NOW() - INTERVAL '%(days)s days'
            LEFT JOIN weather w 
                ON s.id = w.sensor_id 
                AND m.timestamp = w.timestamp
        """

        params = {'days': days}

        # Фильтр по конкретному датчику
        if sensor_id is not None:
            query += " WHERE s.id = %(sensor_id)s"
            params['sensor_id'] = sensor_id

        query += " ORDER BY m.timestamp DESC"

        try:
            df = pd.read_sql(query, self.get_engine(), params=params)

            # Преобразуем timestamp в datetime
            if not df.empty and 'timestamp' in df.columns:
                df['timestamp'] = pd.to_datetime(df['timestamp'])

            return df

        except Exception as e:
            print(f"⚠ Ошибка получения данных датчика: {e}")
            return pd.DataFrame()

    def get_latest_measurements(self):
        """
        Получить самые свежие измерения по всем датчикам

        Returns:
            pandas.DataFrame с колонками:
            - sensor_id, name, district, lat, lon
            - timestamp (последнее измерение)
            - pm25, no2, so2, co
            - temperature, humidity, pressure
        """
        query = """
            WITH latest_measurements AS (
                SELECT 
                    sensor_id,
                    MAX(timestamp) as latest_timestamp
                FROM measurements
                GROUP BY sensor_id
            )
            SELECT 
                s.id as sensor_id,
                s.name,
                s.district,
                s.lat,
                s.lon,
                m.timestamp,
                m.pm25,
                m.no2,
                m.so2,
                m.co,
                w.temperature,
                w.humidity,
                w.pressure
            FROM sensors s
            JOIN latest_measurements lm ON s.id = lm.sensor_id
            JOIN measurements m 
                ON m.sensor_id = lm.sensor_id 
                AND m.timestamp = lm.latest_timestamp
            LEFT JOIN weather w 
                ON w.sensor_id = m.sensor_id 
                AND w.timestamp = m.timestamp
            ORDER BY s.district
        """

        try:
            df = pd.read_sql(query, self.get_engine())
            if not df.empty and 'timestamp' in df.columns:
                df['timestamp'] = pd.to_datetime(df['timestamp'])
            return df
        except Exception as e:
            print(f"⚠ Ошибка получения свежих измерений: {e}")
            return pd.DataFrame()