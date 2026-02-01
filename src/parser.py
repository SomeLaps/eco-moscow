import requests
import time
from database import Database
from datetime import datetime


class MoscowAirQualityParser:
    def __init__(self):
        self.db = Database()
        self.moscow_grid = [
            # (id, name, district, lat, lon)
            (1, "Центр", "ЦАО", 55.7558, 37.6173),
            (2, "Север", "САО", 55.8070, 37.5941),
            (3, "Восток", "ВАО", 55.7650, 37.8000),
            (4, "Юг", "ЮАО", 55.6480, 37.6170),
            (5, "Запад", "ЗАО", 55.7350, 37.4400),
            (6, "СВ", "СВАО", 55.8300, 37.6700),
            (7, "ЮВ", "ЮВАО", 55.6600, 37.8000),
            (8, "ЮЗ", "ЮЗАО", 55.6300, 37.5000),
            (9, "СЗ", "СЗАО", 55.8200, 37.4200),
        ]

    def create_sensors(self):
        """Создать виртуальные датчики для всех точек сетки"""
        sensors = []
        for sensor_id, name, district, lat, lon in self.moscow_grid:
            sensors.append({
                'id': sensor_id,
                'name': f"Москва {name}",
                'district': district,
                'lat': lat,
                'lon': lon
            })

        self.db.insert_sensors(sensors)
        print(f"✓ Создано {len(sensors)} виртуальных датчиков по районам Москвы")

    def fetch_air_quality_for_point(self, lat, lon, days=1):
        """Получить данные для одной точки"""
        url = "https://air-quality-api.open-meteo.com/v1/air-quality"
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": "pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide",
            "forecast_days": days
        }

        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Ошибка для точки ({lat}, {lon}): {e}")
            return None

    def fetch_weather_for_point(self, lat, lon, days=1):
        """Получить погоду для одной точки"""
        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": "temperature_2m,relative_humidity_2m,pressure_msl,wind_speed_10m",
            "forecast_days": days,
            "timezone": "Europe/Moscow"
        }

        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Ошибка погоды для точки ({lat}, {lon}): {e}")
            return None

    def process_point_data(self, sensor_id, aq_data, weather_data):
        """Обработать данные для одной точки"""
        if not aq_data or not weather_data:
            return 0, 0

        timestamps = aq_data['hourly']['time']
        measurements = []
        weather_records = []

        for i in range(len(timestamps)):
            # Качество воздуха
            measurements.append({
                'sensor_id': sensor_id,
                'timestamp': timestamps[i],
                'pm25': aq_data['hourly']['pm2_5'][i] if i < len(aq_data['hourly']['pm2_5']) else None,
                'no2': aq_data['hourly']['nitrogen_dioxide'][i] if i < len(
                    aq_data['hourly']['nitrogen_dioxide']) else None,
                'so2': aq_data['hourly']['sulphur_dioxide'][i] if i < len(
                    aq_data['hourly']['sulphur_dioxide']) else None,
                'co': aq_data['hourly']['carbon_monoxide'][i] if i < len(aq_data['hourly']['carbon_monoxide']) else None
            })

            # Погода
            weather_records.append({
                'sensor_id': sensor_id,
                'timestamp': timestamps[i],
                'temperature': weather_data['hourly']['temperature_2m'][i] if i < len(
                    weather_data['hourly']['temperature_2m']) else None,
                'humidity': weather_data['hourly']['relative_humidity_2m'][i] if i < len(
                    weather_data['hourly']['relative_humidity_2m']) else None,
                'pressure': weather_data['hourly']['pressure_msl'][i] if i < len(
                    weather_data['hourly']['pressure_msl']) else None
            })

        # Сохраняем
        if measurements:
            self.db.insert_measurements(measurements)
        if weather_records:
            self.db.insert_weather(weather_records)

        return len(measurements), len(weather_records)

    def run_full_grid(self, days=1):
        """Запустить сбор данных по всей сетке"""
        print("Сбор данных о качестве воздуха по районам Москвы")
        print("=" * 60)

        # Создаём датчики
        self.create_sensors()

        total_measurements = 0
        total_weather = 0

        # Собираем данные для каждой точки
        for sensor_id, name, district, lat, lon in self.moscow_grid:
            print(f"\n {district} ({name}): {lat}, {lon}")

            # Получаем данные
            aq_data = self.fetch_air_quality_for_point(lat, lon, days)
            weather_data = self.fetch_weather_for_point(lat, lon, days)

            # Обрабатываем
            m_count, w_count = self.process_point_data(sensor_id, aq_data, weather_data)
            total_measurements += m_count
            total_weather += w_count

            print(f"   ✓ Сохранено: {m_count} измерений загрязнения, {w_count} погодных записей")

            # Пауза между запросами (вежливость к API)
            time.sleep(1)

        print("\n" + "=" * 60)
        print(f"Сбор завершён!")
        print(f"   • Всего датчиков: {len(self.moscow_grid)}")
        print(f"   • Всего измерений: {total_measurements}")
        print(f"   • Всего погодных записей: {total_weather}")
        print("\nТеперь можно строить тепловую карту по районам Москвы!")
        print("© Данные: Open-Meteo.com (лицензия CC BY 4.0)")
        print("=" * 60)


def main():
    parser = MoscowAirQualityParser()

    if parser.db.test_connection():
        parser.run_full_grid(days=1)  # 1 день для быстрого старта
    else:
        print("Ошибка подключения к БД")


if __name__ == "__main__":
    main()