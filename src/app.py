import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import webbrowser
import os
import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np
from database import Database


class AirQualityApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🌿 ЭкоМониторинг Москвы")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)

        # Цветовая схема (экологичная)
        self.colors = {
            'bg_main': '#f8f9fa',
            'bg_card': '#ffffff',
            'border': '#dee2e6',
            'text': '#212529',
            'text_secondary': '#6c757d',
            'primary': '#2c7be5',
            'success': '#28a745',  # Зелёный (норма)
            'warning': '#ffc107',  # Жёлтый (повышено)
            'danger': '#dc3545',  # Красный (опасно)
            'info': '#17a2b8'
        }

        # Инициализация БД
        self.db = Database()

        # Проверка подключения
        if not self.db.test_connection():
            messagebox.showerror("Ошибка", "Не удалось подключиться к базе данных!")
            self.root.quit()
            return

        # Загрузка данных
        self.latest_data = self.db.get_latest_measurements()
        self.timeseries_data = self.db.get_sensor_data(days=3)

        # Создание интерфейса
        self.create_widgets()

        # Загрузка первой вкладки
        self.load_dashboard()

    def create_widgets(self):
        """Создание всех виджетов интерфейса"""
        # Стили
        style = ttk.Style()
        style.theme_use('clam')

        # Кастомные стили
        style.configure('Main.TFrame', background=self.colors['bg_main'])
        style.configure('Card.TFrame', background=self.colors['bg_card'], relief='flat')
        style.configure('Header.TLabel', background=self.colors['bg_card'], font=('Segoe UI', 16, 'bold'))
        style.configure('Subheader.TLabel', background=self.colors['bg_card'], font=('Segoe UI', 12))
        style.configure('Status.Green.TLabel', background=self.colors['success'], foreground='white',
                        font=('Segoe UI', 10, 'bold'))
        style.configure('Status.Yellow.TLabel', background=self.colors['warning'], foreground='black',
                        font=('Segoe UI', 10, 'bold'))
        style.configure('Status.Red.TLabel', background=self.colors['danger'], foreground='white',
                        font=('Segoe UI', 10, 'bold'))

        # Главный контейнер
        main_frame = ttk.Frame(self.root, style='Main.TFrame')
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Заголовок приложения
        header_frame = ttk.Frame(main_frame, style='Card.TFrame')
        header_frame.pack(fill=tk.X, padx=20, pady=15)

        ttk.Label(
            header_frame,
            text="🌿 ЭкоМониторинг Москвы",
            font=('Segoe UI', 24, 'bold'),
            foreground=self.colors['primary'],
            background=self.colors['bg_card']
        ).pack(side=tk.LEFT, padx=10)

        ttk.Label(
            header_frame,
            text="Качество воздуха в реальном времени",
            font=('Segoe UI', 14),
            foreground=self.colors['text_secondary'],
            background=self.colors['bg_card']
        ).pack(side=tk.LEFT, padx=10)

        # Кнопка обновления данных
        ttk.Button(
            header_frame,
            text="🔄 Обновить данные",
            command=self.refresh_data,
            style='Accent.TButton'
        ).pack(side=tk.RIGHT, padx=10)

        # Вкладки навигации
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 15))

        # Вкладка 1: Дашборд
        self.dashboard_frame = ttk.Frame(self.notebook, style='Main.TFrame')
        self.notebook.add(self.dashboard_frame, text="📊 Дашборд")

        # Вкладка 2: Карта
        self.map_frame = ttk.Frame(self.notebook, style='Main.TFrame')
        self.notebook.add(self.map_frame, text="🗺️ Карта")

        # Вкладка 3: Графики
        self.charts_frame = ttk.Frame(self.notebook, style='Main.TFrame')
        self.notebook.add(self.charts_frame, text="📈 Графики")

        # Вкладка 4: Районы
        self.districts_frame = ttk.Frame(self.notebook, style='Main.TFrame')
        self.notebook.add(self.districts_frame, text="🏘️ Районы")

        # Вкладка 5: Отчёт
        self.report_frame = ttk.Frame(self.notebook, style='Main.TFrame')
        self.notebook.add(self.report_frame, text="📄 Отчёт")

        # Создание содержимого каждой вкладки
        self.create_dashboard_tab()
        self.create_map_tab()
        self.create_charts_tab()
        self.create_districts_tab()
        self.create_report_tab()

    def create_dashboard_tab(self):
        """Создание вкладки дашборда"""
        # Сетка карточек
        grid_frame = ttk.Frame(self.dashboard_frame, style='Main.TFrame')
        grid_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)

        # Верхняя строка: 3 карточки
        top_frame = ttk.Frame(grid_frame, style='Main.TFrame')
        top_frame.pack(fill=tk.X, pady=(0, 15))

        # Карточка: Средний уровень PM2.5
        if not self.latest_data.empty:
            avg_pm25 = self.latest_data['pm25'].mean()
            self.create_stat_card(
                top_frame,
                "Средний PM2.5",
                f"{avg_pm25:.1f} мкг/м³",
                self.get_status_color(avg_pm25),
                "Норматив ВОЗ: ≤ 15 мкг/м³",
                0
            )

            # Карточка: Худший район
            worst = self.latest_data.loc[self.latest_data['pm25'].idxmax()]
            self.create_stat_card(
                top_frame,
                "Худший район",
                worst['district'],
                self.get_status_color(worst['pm25']),
                f"PM2.5: {worst['pm25']:.1f} мкг/м³",
                1
            )

            # Карточка: Лучший район
            best = self.latest_data.loc[self.latest_data['pm25'].idxmin()]
            self.create_stat_card(
                top_frame,
                "Лучший район",
                best['district'],
                self.get_status_color(best['pm25']),
                f"PM2.5: {best['pm25']:.1f} мкг/м³",
                2
            )

        # Нижняя строка: график и таблица
        bottom_frame = ttk.Frame(grid_frame, style='Main.TFrame')
        bottom_frame.pack(fill=tk.BOTH, expand=True)

        # Левая часть: график динамики
        chart_frame = ttk.LabelFrame(bottom_frame, text="Динамика загрязнения (последние 24 часа)", padding=10)
        chart_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        if not self.timeseries_data.empty:
            self.plot_timeseries(chart_frame)

        # Правая часть: таблица районов
        table_frame = ttk.LabelFrame(bottom_frame, text="Районы Москвы", padding=10)
        table_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))

        if not self.latest_data.empty:
            self.create_districts_table(table_frame)

    def create_stat_card(self, parent, title, value, color, subtitle, column):
        """Создание карточки со статистикой"""
        card = ttk.Frame(parent, style='Card.TFrame', relief='solid', borderwidth=1)
        card.grid(row=0, column=column, sticky='nsew', padx=5)
        parent.columnconfigure(column, weight=1)

        # Цветной индикатор сверху
        indicator = tk.Frame(card, bg=color, height=6)
        indicator.pack(fill=tk.X)

        # Содержимое
        content = ttk.Frame(card, style='Card.TFrame', padding=15)
        content.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            content,
            text=title,
            font=('Segoe UI', 12, 'bold'),
            foreground=self.colors['text_secondary'],
            background=self.colors['bg_card']
        ).pack(anchor='w')

        ttk.Label(
            content,
            text=value,
            font=('Segoe UI', 24, 'bold'),
            foreground=color,
            background=self.colors['bg_card']
        ).pack(anchor='w', pady=(5, 0))

        ttk.Label(
            content,
            text=subtitle,
            font=('Segoe UI', 10),
            foreground=self.colors['text_secondary'],
            background=self.colors['bg_card']
        ).pack(anchor='w', pady=(5, 0))

    def plot_timeseries(self, parent):
        """Построение графика динамики в виджете Tkinter"""
        if self.timeseries_data.empty:
            ttk.Label(parent, text="Нет данных для графика", foreground=self.colors['text_secondary']).pack()
            return

        # Фильтруем последние 24 часа
        df = self.timeseries_data.sort_values('timestamp').tail(50)

        # Создаём фигуру matplotlib
        fig = Figure(figsize=(6, 4), dpi=100, facecolor=self.colors['bg_card'])
        ax = fig.add_subplot(111)
        fig.patch.set_facecolor(self.colors['bg_card'])
        ax.set_facecolor(self.colors['bg_card'])

        # Строим график для 3-х районов
        districts = df['district'].unique()[:3]
        colors = [self.colors['primary'], self.colors['danger'], self.colors['warning']]

        for i, district in enumerate(districts):
            district_data = df[df['district'] == district]
            ax.plot(
                district_data['timestamp'],
                district_data['pm25'],
                label=district,
                linewidth=2.5,
                color=colors[i],
                marker='o',
                markersize=4,
                alpha=0.8
            )

        # Линия норматива ВОЗ
        ax.axhline(y=15, color=self.colors['success'], linestyle='--', linewidth=2, label='Норматив ВОЗ (15 мкг/м³)')

        # Оформление
        ax.set_xlabel('Время', fontsize=10, color=self.colors['text_secondary'])
        ax.set_ylabel('PM2.5 (мкг/м³)', fontsize=10, color=self.colors['text_secondary'])
        ax.set_title('Динамика загрязнения воздуха', fontsize=12, fontweight='bold', color=self.colors['text'])
        ax.legend(loc='upper right', fontsize=9)
        ax.grid(True, alpha=0.3, linestyle='--')
        ax.tick_params(axis='x', rotation=45, labelsize=8)
        ax.tick_params(axis='y', labelsize=9)

        # Встраиваем график в Tkinter
        canvas = FigureCanvasTkAgg(fig, master=parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def create_districts_table(self, parent):
        """Создание таблицы с данными по районам"""
        # Заголовки таблицы
        headers = ['Район', 'PM2.5', 'Статус', 'Темп.']
        tree = ttk.Treeview(parent, columns=headers, show='headings', height=8)

        # Настройка колонок
        tree.heading('Район', text='Район')
        tree.heading('PM2.5', text='PM2.5 (мкг/м³)')
        tree.heading('Статус', text='Статус')
        tree.heading('Темп.', text='Темп. (°C)')

        tree.column('Район', width=120, anchor='w')
        tree.column('PM2.5', width=100, anchor='center')
        tree.column('Статус', width=100, anchor='center')
        tree.column('Темп.', width=80, anchor='center')

        # Добавление данных
        if not self.latest_data.empty:
            for _, row in self.latest_data.sort_values('pm25', ascending=False).iterrows():
                status, color = self.get_status_text(row['pm25'])

                tree.insert('', tk.END, values=(
                    row['district'],
                    f"{row['pm25']:.1f}",
                    status,
                    f"{row['temperature']:.1f}"
                ), tags=(color,))

        # Цветовые теги для строк
        tree.tag_configure('green', background='#e8f5e9')
        tree.tag_configure('yellow', background='#fffde7')
        tree.tag_configure('red', background='#ffebee')

        # Прокрутка
        scrollbar = ttk.Scrollbar(parent, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)

        # Размещение
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def create_map_tab(self):
        """Создание вкладки с картой"""
        frame = ttk.Frame(self.map_frame, style='Main.TFrame', padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        # Заголовок
        ttk.Label(
            frame,
            text="🗺️ Интерактивная карта качества воздуха",
            font=('Segoe UI', 18, 'bold'),
            foreground=self.colors['primary'],
            background=self.colors['bg_main']
        ).pack(pady=(0, 20))

        # Описание
        desc = ttk.Label(
            frame,
            text="Карта отображает расчётные данные качества воздуха по 9 точкам мониторинга в районах Москвы.\n"
                 "Цвет маркера указывает на уровень загрязнения частицами PM2.5.",
            font=('Segoe UI', 11),
            foreground=self.colors['text_secondary'],
            background=self.colors['bg_main'],
            justify=tk.CENTER
        )
        desc.pack(pady=(0, 25))

        # Кнопки действий
        buttons_frame = ttk.Frame(frame, style='Main.TFrame')
        buttons_frame.pack(pady=10)

        ttk.Button(
            buttons_frame,
            text="🗺️ Открыть тепловую карту",
            command=lambda: self.open_html_file("moscow_air_quality_heatmap.html"),
            width=25,
            style='Accent.TButton'
        ).pack(side=tk.LEFT, padx=10)

        ttk.Button(
            buttons_frame,
            text="📊 Открыть дашборд",
            command=lambda: self.open_html_file("moscow_air_quality_dashboard.html"),
            width=25,
            style='Accent.TButton'
        ).pack(side=tk.LEFT, padx=10)

        # Легенда карты
        legend_frame = ttk.LabelFrame(frame, text="Легенда", padding=15)
        legend_frame.pack(fill=tk.X, padx=50, pady=30)

        legend_items = [
            (self.colors['success'], "🟢 Норма ВОЗ (< 15 мкг/м³)"),
            (self.colors['warning'], "🟡 Повышенный (15–35 мкг/м³)"),
            (self.colors['danger'], "🔴 Неблагоприятный (> 35 мкг/м³)")
        ]

        for color, text in legend_items:
            item_frame = ttk.Frame(legend_frame, style='Main.TFrame')
            item_frame.pack(anchor='w', pady=5)

            color_box = tk.Canvas(item_frame, width=20, height=20, bg=color, highlightthickness=0)
            color_box.pack(side=tk.LEFT, padx=(0, 10))

            ttk.Label(
                item_frame,
                text=text,
                font=('Segoe UI', 11),
                background=self.colors['bg_card']
            ).pack(side=tk.LEFT)

        # Примечание об источнике
        ttk.Label(
            frame,
            text="ℹ️ Данные: Open-Meteo.com (лицензия CC BY 4.0)\n"
                 "Значения являются расчётными оценками метеорологической модели",
            font=('Segoe UI', 9, 'italic'),
            foreground=self.colors['text_secondary'],
            background=self.colors['bg_main'],
            justify=tk.CENTER
        ).pack(pady=(30, 0))

    def create_charts_tab(self):
        """Создание вкладки с графиками"""
        frame = ttk.Frame(self.charts_frame, style='Main.TFrame', padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            frame,
            text="📈 Корреляционный анализ: погода ↔ загрязнение",
            font=('Segoe UI', 18, 'bold'),
            foreground=self.colors['primary'],
            background=self.colors['bg_main']
        ).pack(pady=(0, 20))

        # Описание
        ttk.Label(
            frame,
            text="Анализ взаимосвязи между метеорологическими условиями и концентрацией загрязняющих веществ",
            font=('Segoe UI', 11),
            foreground=self.colors['text_secondary'],
            background=self.colors['bg_main']
        ).pack(pady=(0, 25))

        # Кнопки для открытия графиков
        buttons_frame = ttk.Frame(frame, style='Main.TFrame')
        buttons_frame.pack(pady=10)

        ttk.Button(
            buttons_frame,
            text="🌡️ Температура ↔ PM2.5",
            command=lambda: self.open_image_file("correlation_analysis.png"),
            width=25,
            style='Accent.TButton'
        ).pack(side=tk.LEFT, padx=10)

        ttk.Button(
            buttons_frame,
            text="⏱️ Динамика за 3 дня",
            command=lambda: self.open_image_file("air_quality_timeseries.png"),
            width=25,
            style='Accent.TButton'
        ).pack(side=tk.LEFT, padx=10)

        ttk.Button(
            buttons_frame,
            text="🏘️ Сравнение районов",
            command=lambda: self.open_image_file("district_comparison.png"),
            width=25,
            style='Accent.TButton'
        ).pack(side=tk.LEFT, padx=10)

        # Встроенный график (пример корреляции)
        if not self.timeseries_data.empty:
            chart_frame = ttk.LabelFrame(frame, text="Корреляция: Температура и PM2.5", padding=15)
            chart_frame.pack(fill=tk.BOTH, expand=True, pady=30)

            self.plot_correlation(chart_frame)

    def plot_correlation(self, parent):
        """Построение графика корреляции температура ↔ PM2.5"""
        df = self.timeseries_data.dropna(subset=['temperature', 'pm25'])

        if df.empty:
            ttk.Label(parent, text="Недостаточно данных для корреляции").pack()
            return

        fig = Figure(figsize=(8, 5), dpi=100, facecolor=self.colors['bg_card'])
        ax = fig.add_subplot(111)
        fig.patch.set_facecolor(self.colors['bg_card'])
        ax.set_facecolor(self.colors['bg_card'])

        # Точечная диаграмма
        scatter = ax.scatter(
            df['temperature'],
            df['pm25'],
            c=df['humidity'],
            cmap='coolwarm',
            s=80,
            alpha=0.7,
            edgecolors='black',
            linewidth=1
        )

        # Линия тренда
        z = np.polyfit(df['temperature'], df['pm25'], 1)
        p = np.poly1d(z)
        ax.plot(
            df['temperature'],
            p(df['temperature']),
            "r--",
            linewidth=2,
            label=f'Тренд: {z[0]:.2f}x + {z[1]:.2f}'
        )

        # Оформление
        ax.set_xlabel('Температура (°C)', fontsize=11, color=self.colors['text_secondary'])
        ax.set_ylabel('PM2.5 (мкг/м³)', fontsize=11, color=self.colors['text_secondary'])
        ax.set_title('Влияние температуры на концентрацию PM2.5', fontsize=13, fontweight='bold')
        ax.grid(True, alpha=0.3, linestyle='--')
        ax.legend(fontsize=10)

        # Цветовая шкала
        cbar = fig.colorbar(scatter, ax=ax)
        cbar.set_label('Влажность (%)', rotation=270, labelpad=20, fontsize=10)

        # Встраиваем график
        canvas = FigureCanvasTkAgg(fig, master=parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def create_districts_tab(self):
        """Создание вкладки с детальной информацией по районам"""
        frame = ttk.Frame(self.districts_frame, style='Main.TFrame', padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            frame,
            text="🏘️ Детальная информация по районам",
            font=('Segoe UI', 18, 'bold'),
            foreground=self.colors['primary'],
            background=self.colors['bg_main']
        ).pack(pady=(0, 20))

        # Выбор района
        control_frame = ttk.Frame(frame, style='Main.TFrame')
        control_frame.pack(fill=tk.X, pady=(0, 20))

        ttk.Label(
            control_frame,
            text="Выберите район:",
            font=('Segoe UI', 11),
            background=self.colors['bg_main']
        ).pack(side=tk.LEFT, padx=(0, 10))

        self.district_var = tk.StringVar()
        if not self.latest_data.empty:
            districts = sorted(self.latest_data['district'].unique())
            self.district_var.set(districts[0])

            district_combo = ttk.Combobox(
                control_frame,
                textvariable=self.district_var,
                values=districts,
                state='readonly',
                width=25,
                font=('Segoe UI', 11)
            )
            district_combo.pack(side=tk.LEFT, padx=(0, 20))
            district_combo.bind('<<ComboboxSelected>>', self.update_district_details)

        ttk.Button(
            control_frame,
            text="🔄 Обновить",
            command=self.update_district_details,
            style='Accent.TButton'
        ).pack(side=tk.LEFT)

        # Фрейм для деталей района
        self.district_details_frame = ttk.Frame(frame, style='Card.TFrame', relief='solid', borderwidth=1)
        self.district_details_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        # Загрузка первого района
        if not self.latest_data.empty:
            self.update_district_details()

    def update_district_details(self, event=None):
        """Обновление детальной информации о выбранном районе"""
        # Очистка фрейма
        for widget in self.district_details_frame.winfo_children():
            widget.destroy()

        district_name = self.district_var.get()
        district_data = self.latest_data[self.latest_data['district'] == district_name]

        if district_data.empty:
            ttk.Label(
                self.district_details_frame,
                text="Нет данных для выбранного района",
                font=('Segoe UI', 12),
                foreground=self.colors['text_secondary'],
                background=self.colors['bg_card']
            ).pack(pady=20)
            return

        row = district_data.iloc[0]
        status, color = self.get_status_text(row['pm25'])

        # Заголовок с названием района
        header_frame = ttk.Frame(self.district_details_frame, style='Card.TFrame', padding=15)
        header_frame.pack(fill=tk.X)

        ttk.Label(
            header_frame,
            text=district_name,
            font=('Segoe UI', 20, 'bold'),
            foreground=self.colors['primary'],
            background=self.colors['bg_card']
        ).pack(side=tk.LEFT)

        status_label = ttk.Label(
            header_frame,
            text=status,
            style=f'Status.{color.capitalize()}.TLabel',
            padding=(10, 5)
        )
        status_label.pack(side=tk.RIGHT, padx=20)

        # Сетка метрик
        metrics_frame = ttk.Frame(self.district_details_frame, style='Card.TFrame', padding=20)
        metrics_frame.pack(fill=tk.BOTH, expand=True)

        metrics = [
            ("PM2.5", f"{row['pm25']:.1f} мкг/м³", self.get_status_color(row['pm25'])),
            ("NO₂", f"{row['no2']:.1f} мкг/м³", self.colors['info']),
            ("Температура", f"{row['temperature']:.1f} °C", self.colors['primary']),
            ("Влажность", f"{row['humidity']:.0f} %", self.colors['primary']),
            ("Давление", f"{row['pressure']:.0f} гПа", self.colors['primary']),
            ("Координаты", f"{row['lat']:.4f}, {row['lon']:.4f}", self.colors['text_secondary']),
        ]

        for i, (label, value, metric_color) in enumerate(metrics):
            row_frame = ttk.Frame(metrics_frame, style='Card.TFrame')
            row_frame.grid(row=i // 2, column=i % 2, sticky='ew', padx=10, pady=8)
            metrics_frame.columnconfigure(0, weight=1)
            metrics_frame.columnconfigure(1, weight=1)

            ttk.Label(
                row_frame,
                text=label,
                font=('Segoe UI', 11, 'bold'),
                foreground=self.colors['text_secondary'],
                background=self.colors['bg_card']
            ).pack(side=tk.LEFT)

            ttk.Label(
                row_frame,
                text=value,
                font=('Segoe UI', 13, 'bold'),
                foreground=metric_color,
                background=self.colors['bg_card']
            ).pack(side=tk.RIGHT, padx=(20, 0))

        # Примечание
        ttk.Label(
            self.district_details_frame,
            text="ℹ️ Данные обновлены: " + row['timestamp'].strftime('%d.%m.%Y %H:%M'),
            font=('Segoe UI', 9, 'italic'),
            foreground=self.colors['text_secondary'],
            background=self.colors['bg_card'],
            padding=15
        ).pack(fill=tk.X, side=tk.BOTTOM)

    def create_report_tab(self):
        """Создание вкладки с текстовым отчётом"""
        frame = ttk.Frame(self.report_frame, style='Main.TFrame', padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            frame,
            text="📄 Автоматический отчёт",
            font=('Segoe UI', 18, 'bold'),
            foreground=self.colors['primary'],
            background=self.colors['bg_main']
        ).pack(pady=(0, 20))

        # Кнопки действий
        buttons_frame = ttk.Frame(frame, style='Main.TFrame')
        buttons_frame.pack(fill=tk.X, pady=(0, 20))

        ttk.Button(
            buttons_frame,
            text="💾 Сохранить отчёт",
            command=self.save_report,
            style='Accent.TButton'
        ).pack(side=tk.LEFT, padx=(0, 10))

        ttk.Button(
            buttons_frame,
            text="📧 Отправить",
            command=self.send_report,
            state='disabled',  # Отключено для учебного проекта
            style='Secondary.TButton'
        ).pack(side=tk.LEFT)

        # Текстовый отчёт
        report_text = scrolledtext.ScrolledText(
            frame,
            wrap=tk.WORD,
            font=('Consolas', 10),
            bg=self.colors['bg_card'],
            fg=self.colors['text'],
            padx=15,
            pady=15,
            relief='solid',
            borderwidth=1
        )
        report_text.pack(fill=tk.BOTH, expand=True)

        # Генерация текста отчёта
        if not self.latest_data.empty:
            avg_pm25 = self.latest_data['pm25'].mean()
            worst = self.latest_data.loc[self.latest_data['pm25'].idxmax()]
            best = self.latest_data.loc[self.latest_data['pm25'].idxmin()]

            report = f"""ОТЧЁТ ПО КАЧЕСТВУ ВОЗДУХА МОСКВЫ
Дата генерации: {pd.Timestamp.now().strftime('%d.%m.%Y %H:%M:%S')}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📊 СТАТИСТИКА ЗАГРЯЗНЕНИЯ (PM2.5):
   • Средний уровень по городу: {avg_pm25:.1f} мкг/м³
   • Норматив ВОЗ: ≤ 15 мкг/м³
   • Статус: {'✅ В пределах нормы' if avg_pm25 <= 15 else '⚠️ Превышение норматива'}

📍 ХУДШИЙ РАЙОН:
   • {worst['district']} — {worst['pm25']:.1f} мкг/м³
   • Температура: {worst['temperature']:.1f}°C
   • Влажность: {worst['humidity']:.0f}%

📍 ЛУЧШИЙ РАЙОН:
   • {best['district']} — {best['pm25']:.1f} мкг/м³
   • Температура: {best['temperature']:.1f}°C
   • Влажность: {best['humidity']:.0f}%

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🔍 МЕТОДОЛОГИЯ:
   • Данные получены из 9 точек мониторинга по районам Москвы
   • Источник: метеорологическая модель Open-Meteo (API)
   • Все значения являются расчётными оценками, а не прямыми измерениями
   • Частота обновления: ежечасно

⚠️  ВАЖНО:
   Проект создан в учебных целях для демонстрации навыков работы с открытыми
   данными, визуализации и анализа. Данные не предназначены для принятия
   решений в области охраны здоровья.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

© Источник данных: Open-Meteo.com (лицензия CC BY 4.0)
   Нормативы: Всемирная организация здравоохранения (ВОЗ)
"""
            report_text.insert(tk.END, report)

        report_text.config(state=tk.DISABLED)  # Только для чтения

    def get_status_text(self, pm25_value):
        """Получить текст статуса и цвет по значению PM2.5"""
        if pd.isna(pm25_value):
            return "Нет данных", "gray"
        elif pm25_value <= 15:
            return "Норма", "green"
        elif pm25_value <= 35:
            return "Повышено", "yellow"
        else:
            return "Опасно", "red"

    def get_status_color(self, pm25_value):
        """Получить цвет по значению PM2.5"""
        if pd.isna(pm25_value):
            return self.colors['text_secondary']
        elif pm25_value <= 15:
            return self.colors['success']
        elif pm25_value <= 35:
            return self.colors['warning']
        else:
            return self.colors['danger']

    def open_html_file(self, filename):
        """Открыть HTML-файл с визуализацией в браузере"""
        filepath = os.path.abspath(os.path.join("output", filename))

        if os.path.exists(filepath):
            webbrowser.open(f"file://{filepath}")
            messagebox.showinfo("Успешно", f"Карта открыта в браузере:\n{filename}")
        else:
            messagebox.showerror("Ошибка", f"Файл не найден:\n{filepath}")

    def open_image_file(self, filename):
        """Открыть изображение с графиком"""
        filepath = os.path.abspath(os.path.join("output", filename))

        if os.path.exists(filepath):
            webbrowser.open(f"file://{filepath}")
        else:
            messagebox.showerror("Ошибка", f"Файл не найден:\n{filepath}")

    def save_report(self):
        """Сохранить текстовый отчёт"""
        filepath = os.path.abspath(os.path.join("output", "air_quality_report.txt"))

        if os.path.exists(filepath):
            messagebox.showinfo("Успешно", f"Отчёт сохранён:\n{filepath}")
        else:
            messagebox.showwarning("Внимание",
                                   "Файл отчёта не найден. Сначала сгенерируйте визуализации через visualizer.py")

    def send_report(self):
        """Заглушка для отправки отчёта"""
        messagebox.showinfo("Информация", "Функция отправки отчёта недоступна в учебной версии приложения")

    def refresh_data(self):
        """Обновить данные из БД"""
        self.latest_data = self.db.get_latest_measurements()
        self.timeseries_data = self.db.get_sensor_data(days=3)

        # Перезагрузить текущую вкладку
        current_tab = self.notebook.index(self.notebook.select())
        if current_tab == 0:
            self.load_dashboard()
        elif current_tab == 3:
            self.update_district_details()

        messagebox.showinfo("Успешно", "Данные обновлены!")

    def load_dashboard(self):
        """Загрузить данные для дашборда"""
        # Уже загружено в __init__, этот метод для будущего расширения
        pass


def main():
    root = tk.Tk()

    # Настройка стилей
    style = ttk.Style()
    style.configure('Accent.TButton', font=('Segoe UI', 11, 'bold'))
    style.configure('Secondary.TButton', font=('Segoe UI', 11))

    # Запуск приложения
    app = AirQualityApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
