-- Удаляем таблицы, если они существуют (без ошибок, если их нет)
DROP TABLE IF EXISTS measurements CASCADE;
DROP TABLE IF EXISTS weather CASCADE;
DROP TABLE IF EXISTS sensors CASCADE;

-- Таблица датчиков
CREATE TABLE sensors (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    district TEXT NOT NULL,
    lat DOUBLE PRECISION NOT NULL,
    lon DOUBLE PRECISION NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Таблица измерений качества воздуха
CREATE TABLE measurements (
    id SERIAL PRIMARY KEY,
    sensor_id INTEGER NOT NULL REFERENCES sensors(id) ON DELETE CASCADE,
    timestamp TIMESTAMP NOT NULL,
    pm25 REAL,
    no2 REAL,
    so2 REAL,
    co REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(sensor_id, timestamp)
);

-- Таблица метеоданных
CREATE TABLE weather (
    id SERIAL PRIMARY KEY,
    sensor_id INTEGER NOT NULL REFERENCES sensors(id) ON DELETE CASCADE,
    timestamp TIMESTAMP NOT NULL,
    temperature REAL,
    humidity REAL,
    pressure REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(sensor_id, timestamp)
);

-- Индексы для ускорения запросов
CREATE INDEX idx_measurements_sensor_time ON measurements(sensor_id, timestamp);
CREATE INDEX idx_measurements_timestamp ON measurements(timestamp);
CREATE INDEX idx_sensors_district ON sensors(district);
CREATE INDEX idx_weather_sensor_time ON weather(sensor_id, timestamp);

-- ИСПРАВЛЕННОЕ представление: приведение к NUMERIC для корректной работы ROUND
CREATE VIEW district_air_quality AS
SELECT 
    s.district,
    ROUND(AVG(m.pm25)::NUMERIC, 2) as avg_pm25,
    ROUND(AVG(m.no2)::NUMERIC, 2) as avg_no2,
    ROUND(AVG(m.so2)::NUMERIC, 2) as avg_so2,
    ROUND(AVG(m.co)::NUMERIC, 2) as avg_co,
    COUNT(DISTINCT m.sensor_id) as sensor_count
FROM measurements m
JOIN sensors s ON m.sensor_id = s.id
WHERE m.timestamp > NOW() - INTERVAL '7 days'
GROUP BY s.district
ORDER BY avg_pm25 DESC;