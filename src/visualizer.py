import folium
from folium.plugins import HeatMap, TimestampedGeoJson
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
from database import Database
import os
from datetime import datetime


class AirQualityVisualizer:
    def __init__(self):
        self.db = Database()
        self.output_dir = "output"
        os.makedirs(self.output_dir, exist_ok=True)

        # Нормативы ВОЗ (Всемирная организация здравоохранения)
        self.who_limits = {
            'pm25': 15,  # мкг/м³ (суточная норма)
            'no2': 25,  # мкг/м³ (годовая норма)
            'so2': 20,  # мкг/м³ (суточная норма)
        }

    def create_heatmap(self, filename="moscow_air_quality_heatmap.html"):
        """Создать интерактивную тепловую карту качества воздуха"""
        print("Создание тепловой карты...")

        # Получаем свежие данные по всем датчикам
        df = self.db.get_latest_measurements()

        if df.empty:
            print("Нет данных для визуализации")
            return None

        # Центр карты — Москва
        moscow_center = [55.7558, 37.6173]
        m = folium.Map(location=moscow_center, zoom_start=10, tiles="CartoDB positron")

        # Подготовка данных для тепловой карты
        heat_data = []
        for _, row in df.iterrows():
            if pd.notna(row['pm25']):
                # Вес = уровень загрязнения (чем выше, тем "горячее" точка)
                weight = min(row['pm25'] / 50, 1.0)  # Нормализация для лучшей визуализации
                heat_data.append([row['lat'], row['lon'], weight])

        # Добавляем тепловую карту
        HeatMap(
            heat_data,
            radius=30,
            blur=20,
            max_zoom=1,
            gradient={
                0.2: 'green',  # Низкое загрязнение
                0.5: 'yellow',  # Умеренное
                0.8: 'orange',  # Повышенное
                1.0: 'red'  # Высокое
            }
        ).add_to(m)

        # Добавляем маркеры с информацией для каждого района
        for _, row in df.iterrows():
            if pd.notna(row['pm25']):
                # Определяем цвет маркера по уровню загрязнения
                if row['pm25'] <= self.who_limits['pm25']:
                    color = 'green'
                    status = 'Норма ВОЗ'
                elif row['pm25'] <= 35:
                    color = 'orange'
                    status = 'Повышено'
                else:
                    color = 'red'
                    status = 'Высокий уровень'

                # Всплывающая подсказка
                popup_html = f"""
                <div style="font-family: Arial, sans-serif; min-width: 200px;">
                    <h4><b>{row['district']}</b></h4>
                    <p><b>PM2.5:</b> {row['pm25']:.1f} мкг/м³</p>
                    <p><b>Статус:</b> {status}</p>
                    <p><b>Температура:</b> {row['temperature']:.1f}°C</p>
                    <p><b>Время:</b> {row['timestamp'].strftime('%Y-%m-%d %H:%M')}</p>
                    <hr>
                    <small>Данные: Open-Meteo.com (CC BY 4.0)</small>
                </div>
                """

                folium.Marker(
                    location=[row['lat'], row['lon']],
                    popup=folium.Popup(popup_html, max_width=300),
                    icon=folium.Icon(color=color, icon='info-sign'),
                    tooltip=f"{row['district']}: {row['pm25']:.1f} мкг/м³"
                ).add_to(m)

        # Добавляем легенду
        legend_html = f'''
        <div style="
            position: fixed; 
            bottom: 50px; 
            left: 50px; 
            width: 220px; 
            background-color: white; 
            border: 2px solid #ccc; 
            z-index: 9999; 
            font-size: 14px; 
            padding: 15px;
            box-shadow: 0 0 15px rgba(0,0,0,0.2);
        ">
            <b>Качество воздуха (PM2.5)</b><br>
            <i>Норматив ВОЗ: ≤ {self.who_limits['pm25']} мкг/м³</i><br><br>
            <span style="color:green;">🟢 < 15 мкг/м³</span> — Хорошее<br>
            <span style="color:orange;">🟡 15–35 мкг/м³</span> — Умеренное<br>
            <span style="color:red;">🔴 > 35 мкг/м³</span> — Неблагоприятное<br><br>
            <small>Источник: Open-Meteo.com (CC BY 4.0)</small>
        </div>
        '''
        m.get_root().html.add_child(folium.Element(legend_html))

        # Сохраняем карту
        filepath = os.path.join(self.output_dir, filename)
        m.save(filepath)
        print(f"✓ Тепловая карта сохранена: {filepath}")
        return m

    def create_time_series(self, days=3, filename="air_quality_timeseries.png"):
        """Создать график динамики загрязнения по времени"""
        print("Создание графика динамики загрязнения...")

        # Получаем данные за указанный период
        df = self.db.get_sensor_data(days=days)

        if df.empty:
            print("⚠ Нет временных данных для визуализации")
            return None

        # Преобразуем временные метки
        df['hour'] = df['timestamp'].dt.strftime('%m-%d %H:00')

        plt.figure(figsize=(14, 8))

        # Строим динамику PM2.5 по районам
        districts = df['district'].unique()

        for district in districts:
            district_data = df[df['district'] == district].sort_values('timestamp')
            plt.plot(
                district_data['timestamp'],
                district_data['pm25'],
                marker='o',
                linewidth=2,
                label=district,
                alpha=0.8
            )

        # Добавляем линию норматива ВОЗ
        plt.axhline(
            y=self.who_limits['pm25'],
            color='red',
            linestyle='--',
            linewidth=2,
            label=f'Норматив ВОЗ ({self.who_limits["pm25"]} мкг/м³)'
        )

        # Оформление графика
        plt.title(f'Динамика концентрации PM2.5 по районам Москвы\n(последние {days} дня)', fontsize=16,
                  fontweight='bold')
        plt.xlabel('Время', fontsize=12)
        plt.ylabel('PM2.5 (мкг/м³)', fontsize=12)
        plt.legend(loc='upper right', fontsize=10)
        plt.grid(True, alpha=0.3)
        plt.xticks(rotation=45)
        plt.tight_layout()

        # Сохраняем
        filepath = os.path.join(self.output_dir, filename)
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"✓ График динамики сохранён: {filepath}")
        return filepath

    def create_correlation_analysis(self, filename="correlation_analysis.png"):
        """Создать анализ корреляции погоды и загрязнения"""
        print("Создание корреляционного анализа...")

        # Получаем данные
        df = self.db.get_sensor_data(days=7)

        if df.empty or df['pm25'].isna().all() or df['temperature'].isna().all():
            print("⚠ Недостаточно данных для корреляционного анализа")
            return None

        # Убираем пропущенные значения
        df_clean = df.dropna(subset=['pm25', 'temperature', 'humidity'])

        # Создаём фигуру с двумя графиками
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))

        # График 1: Корреляция температуры и PM2.5
        scatter = ax1.scatter(
            df_clean['temperature'],
            df_clean['pm25'],
            c=df_clean['humidity'],
            cmap='coolwarm',
            s=60,
            alpha=0.6,
            edgecolors='black',
            linewidth=0.5
        )

        # Линия тренда
        z = np.polyfit(df_clean['temperature'], df_clean['pm25'], 1)
        p = np.poly1d(z)
        ax1.plot(
            df_clean['temperature'],
            p(df_clean['temperature']),
            "r--",
            linewidth=2,
            label=f'Тренд: {z[0]:.2f}x + {z[1]:.2f}'
        )

        ax1.set_xlabel('Температура (°C)', fontsize=12, fontweight='bold')
        ax1.set_ylabel('PM2.5 (мкг/м³)', fontsize=12, fontweight='bold')
        ax1.set_title('Корреляция: Температура ↔ PM2.5', fontsize=14, fontweight='bold')
        ax1.grid(True, alpha=0.3)
        ax1.legend()

        # Добавляем цветовую шкалу для влажности
        cbar = plt.colorbar(scatter, ax=ax1)
        cbar.set_label('Влажность (%)', rotation=270, labelpad=20)

        # График 2: Тепловая карта корреляций
        corr_cols = ['pm25', 'no2', 'temperature', 'humidity', 'pressure']
        corr_df = df_clean[corr_cols].corr()

        sns.heatmap(
            corr_df,
            annot=True,
            fmt=".2f",
            cmap='RdBu_r',
            center=0,
            square=True,
            ax=ax2,
            cbar_kws={'label': 'Коэффициент корреляции'}
        )
        ax2.set_title('Матрица корреляций параметров', fontsize=14, fontweight='bold')

        plt.tight_layout()

        # Сохраняем
        filepath = os.path.join(self.output_dir, filename)
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"✓ Корреляционный анализ сохранён: {filepath}")
        return filepath

    def create_district_comparison(self, filename="district_comparison.png"):
        """Создать сравнение районов по качеству воздуха"""
        print("Создание сравнения районов...")

        # Получаем свежие данные
        df = self.db.get_latest_measurements()

        if df.empty:
            print("⚠ Нет данных для сравнения районов")
            return None

        # Сортируем по уровню загрязнения
        df_sorted = df.sort_values('pm25', ascending=False)

        plt.figure(figsize=(14, 8))

        # Столбчатая диаграмма PM2.5 по районам
        bars = plt.barh(
            df_sorted['district'],
            df_sorted['pm25'],
            color=[
                'green' if x <= self.who_limits['pm25']
                else 'orange' if x <= 35
                else 'red'
                for x in df_sorted['pm25']
            ],
            edgecolor='black',
            linewidth=1.2
        )

        # Добавляем значения на столбцы
        for i, (bar, row) in enumerate(zip(bars, df_sorted.itertuples())):
            plt.text(
                bar.get_width() + 0.5,
                bar.get_y() + bar.get_height() / 2,
                f"{row.pm25:.1f} мкг/м³",
                va='center',
                fontweight='bold'
            )

        # Линия норматива ВОЗ
        plt.axvline(
            x=self.who_limits['pm25'],
            color='red',
            linestyle='--',
            linewidth=2,
            label=f'Норматив ВОЗ ({self.who_limits["pm25"]} мкг/м³)'
        )

        plt.xlabel('Концентрация PM2.5 (мкг/м³)', fontsize=13, fontweight='bold')
        plt.ylabel('Район', fontsize=13, fontweight='bold')
        plt.title('Сравнение качества воздуха по районам Москвы\n(самые свежие данные)', fontsize=16, fontweight='bold')
        plt.legend(loc='lower right', fontsize=11)
        plt.grid(axis='x', alpha=0.3)
        plt.tight_layout()

        # Сохраняем
        filepath = os.path.join(self.output_dir, filename)
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"✓ Сравнение районов сохранено: {filepath}")
        return filepath

    def create_dashboard(self, filename="moscow_air_quality_dashboard.html"):
        """Создать единый интерактивный дашборд"""
        print("Создание комплексного дашборда...")

        # Получаем данные
        latest_df = self.db.get_latest_measurements()
        timeseries_df = self.db.get_sensor_data(days=3)

        if latest_df.empty:
            print("⚠ Нет данных для создания дашборда")
            return None

        # Создаём карту
        moscow_center = [55.7558, 37.6173]
        m = folium.Map(location=moscow_center, zoom_start=10, tiles="CartoDB positron")

        # Добавляем маркеры с расширенной информацией
        features = []
        for _, row in latest_df.iterrows():
            if pd.notna(row['pm25']):
                # Цвет по уровню загрязнения
                if row['pm25'] <= self.who_limits['pm25']:
                    color = '#2ecc71'  # Зелёный
                    icon = 'thumbs-up'
                elif row['pm25'] <= 35:
                    color = '#f39c12'  # Оранжевый
                    icon = 'exclamation-triangle'
                else:
                    color = '#e74c3c'  # Красный
                    icon = 'exclamation-circle'

                popup_html = f"""
                <div style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; min-width: 280px;">
                    <h3 style="color: #2c3e50; margin-bottom: 10px;">{row['district']}</h3>
                    <div style="background: #f8f9fa; padding: 12px; border-radius: 8px; margin-bottom: 10px;">
                        <p style="margin: 5px 0;"><b>PM2.5:</b> <span style="font-size: 20px; color: {color}; font-weight: bold;">{row['pm25']:.1f}</span> мкг/м³</p>
                        <p style="margin: 5px 0;"><b>NO₂:</b> {row['no2']:.1f} мкг/м³</p>
                        <p style="margin: 5px 0;"><b>Температура:</b> {row['temperature']:.1f}°C</p>
                        <p style="margin: 5px 0;"><b>Влажность:</b> {row['humidity']:.0f}%</p>
                    </div>
                    <div style="font-size: 12px; color: #7f8c8d; margin-top: 8px;">
                        Данные на: {row['timestamp'].strftime('%d.%m.%Y %H:%M')}<br>
                        Источник: Open-Meteo.com (CC BY 4.0)
                    </div>
                </div>
                """

                folium.Marker(
                    location=[row['lat'], row['lon']],
                    popup=folium.Popup(popup_html, max_width=350),
                    icon=folium.Icon(color='white', icon=icon, prefix='fa', icon_color=color),
                    tooltip=f"{row['district']}: {row['pm25']:.1f} мкг/м³"
                ).add_to(m)

                # Для анимации (если есть временные данные)
                features.append({
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [row['lon'], row['lat']]
                    },
                    "properties": {
                        "time": row['timestamp'].isoformat(),
                        "style": {"color": color, "opacity": 0.8},
                        "icon": "circle",
                        "iconstyle": {
                            "fillColor": color,
                            "fillOpacity": 0.8,
                            "stroke": "true",
                            "radius": max(8, min(row['pm25'] / 2, 15))
                        },
                        "popup": f"{row['district']}: {row['pm25']:.1f} мкг/м³"
                    }
                })

        # Добавляем границы административных округов Москвы (упрощённо)
        # Координаты центров округов для визуального разделения
        districts_geojson = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {"district": "ЦАО"},
                    "geometry": {"type": "Point", "coordinates": [37.6173, 55.7558]}
                },
                {
                    "type": "Feature",
                    "properties": {"district": "САО"},
                    "geometry": {"type": "Point", "coordinates": [37.5941, 55.8070]}
                },
                {
                    "type": "Feature",
                    "properties": {"district": "ВАО"},
                    "geometry": {"type": "Point", "coordinates": [37.8000, 55.7650]}
                },
                {
                    "type": "Feature",
                    "properties": {"district": "ЮАО"},
                    "geometry": {"type": "Point", "coordinates": [37.6170, 55.6480]}
                },
                {
                    "type": "Feature",
                    "properties": {"district": "ЗАО"},
                    "geometry": {"type": "Point", "coordinates": [37.4400, 55.7350]}
                }
            ]
        }

        # Добавляем легенду
        legend_html = f'''
        <div style="
            position: fixed; 
            bottom: 50px; 
            left: 50px; 
            width: 280px; 
            background-color: rgba(255, 255, 255, 0.95); 
            border-radius: 10px;
            border: 2px solid #3498db; 
            z-index: 9999; 
            font-family: Arial, sans-serif;
            font-size: 14px; 
            padding: 15px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.3);
        ">
            <h4 style="margin: 0 0 10px 0; color: #2c3e50; text-align: center;">
                <i class="fa fa-wind"></i> Качество воздуха Москвы
            </h4>
            <div style="display: flex; justify-content: space-between; margin: 8px 0;">
                <span style="color: #2ecc71; font-weight: bold;">🟢 < 15</span>
                <span>Норма ВОЗ</span>
            </div>
            <div style="display: flex; justify-content: space-between; margin: 8px 0;">
                <span style="color: #f39c12; font-weight: bold;">🟡 15–35</span>
                <span>Повышено</span>
            </div>
            <div style="display: flex; justify-content: space-between; margin: 8px 0;">
                <span style="color: #e74c3c; font-weight: bold;">🔴 > 35</span>
                <span>Неблагоприятно</span>
            </div>
            <hr style="margin: 12px 0; border-color: #eee;">
            <div style="font-size: 12px; color: #7f8c8d; text-align: center;">
                Данные: <a href="https://open-meteo.com" target="_blank" style="color: #3498db; text-decoration: none;">Open-Meteo.com</a><br>
                Лицензия: <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" style="color: #3498db; text-decoration: none;">CC BY 4.0</a>
            </div>
        </div>
        '''
        m.get_root().html.add_child(folium.Element(legend_html))

        # Сохраняем дашборд
        filepath = os.path.join(self.output_dir, filename)
        m.save(filepath)
        print(f"✓ Интерактивный дашборд сохранён: {filepath}")
        return m

    def generate_report(self):
        """Создать полный отчёт со всеми визуализациями"""
        print("=" * 60)
        print("ГЕНЕРАЦИЯ ПОЛНОГО ОТЧЁТА ПО КАЧЕСТВУ ВОЗДУХА МОСКВЫ")
        print("=" * 60)
        print(f"Дата генерации: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()

        # Создаём все визуализации
        self.create_heatmap()
        self.create_time_series(days=3)
        self.create_correlation_analysis()
        self.create_district_comparison()
        self.create_dashboard()

        # Формируем текстовый отчёт
        latest_df = self.db.get_latest_measurements()
        if not latest_df.empty:
            avg_pm25 = latest_df['pm25'].mean()
            worst_district = latest_df.loc[latest_df['pm25'].idxmax()]
            best_district = latest_df.loc[latest_df['pm25'].idxmin()]

            report_text = f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    ОТЧЁТ ПО КАЧЕСТВУ ВОЗДУХА МОСКВЫ                          ║
║                     Дата генерации: {datetime.now().strftime('%d.%m.%Y %H:%M')}                    ║
╚══════════════════════════════════════════════════════════════════════════════╝

СТАТИСТИКА ЗАГРЯЗНЕНИЯ (PM2.5):
   • Средний уровень по городу: {avg_pm25:.1f} мкг/м³
   • Норматив ВОЗ: ≤ {self.who_limits['pm25']} мкг/м³
   • Статус: {"В пределах нормы" if avg_pm25 <= self.who_limits['pm25'] else "Превышение норматива"}

ХУДШИЙ РАЙОН:
   • {worst_district['district']} — {worst_district['pm25']:.1f} мкг/м³
   • Температура: {worst_district['temperature']:.1f}°C

ЛУЧШИЙ РАЙОН:
   • {best_district['district']} — {best_district['pm25']:.1f} мкг/м³
   • Температура: {best_district['temperature']:.1f}°C

КЛЮЧЕВЫЕ НАБЛЮДЕНИЯ:
   • Данные получены из 9 точек мониторинга по районам Москвы
   • Использована метеорологическая модель Open-Meteo
   • Все значения являются расчётными оценками (не прямые измерения)

ВАЖНО:
   Проект создан в учебных целях. Данные предназначены для демонстрации
   навыков работы с открытыми данными, визуализации и анализа.

СГЕНЕРИРОВАННЫЕ ФАЙЛЫ:
   • Тепловая карта: moscow_air_quality_heatmap.html
   • Динамика загрязнения: air_quality_timeseries.png
   • Корреляционный анализ: correlation_analysis.png
   • Сравнение районов: district_comparison.png
   • Интерактивный дашборд: moscow_air_quality_dashboard.html

© Источник данных: Open-Meteo.com (лицензия CC BY 4.0)
   Нормативы: Всемирная организация здравоохранения (ВОЗ)
"""
            print(report_text)

            # Сохраняем текстовый отчёт
            with open(os.path.join(self.output_dir, "air_quality_report.txt"), 'w', encoding='utf-8') as f:
                f.write(report_text)
            print("✓ Текстовый отчёт сохранён: output/air_quality_report.txt")

        print()
        print("=" * 60)
        print("Отчёт успешно сгенерирован!")
        print(f"Все файлы находятся в папке: {os.path.abspath(self.output_dir)}")
        print("=" * 60)


def main():
    visualizer = AirQualityVisualizer()

    # Проверка подключения к БД
    if not visualizer.db.test_connection():
        print("Ошибка: не удалось подключиться к базе данных")
        return

    # Генерация полного отчёта
    visualizer.generate_report()


if __name__ == "__main__":
    main()