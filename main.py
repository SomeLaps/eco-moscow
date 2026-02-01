#!/usr/bin/env python3
"""
ЭкоМониторинг Москвы — единая точка входа
Запускает: парсер → визуализацию → GUI
"""

import os
import sys
import subprocess
from datetime import datetime
from pathlib import Path

# Добавляем корневую папку проекта в путь поиска модулей
PROJECT_ROOT = Path(__file__).parent.absolute()
sys.path.insert(0, str(PROJECT_ROOT))

# Теперь можно импортировать модули из src/
try:
    from src.database import Database
except ImportError as e:
    print(f"Критическая ошибка импорта: {e}")
    print(f"Текущий путь поиска модулей: {sys.path}")
    sys.exit(1)


def check_database_exists():
    """Проверить, существует ли база данных и есть ли в ней свежие данные"""
    db = Database()
    try:
        # Проверка подключения
        if not db.test_connection():
            return False, "Нет подключения к БД"

        # Проверка наличия данных за последние 24 часа
        result = db.fetch_all("""
            SELECT COUNT(*) as cnt FROM measurements 
            WHERE timestamp > NOW() - INTERVAL '24 hours'
        """)

        if result and result[0]['cnt'] > 0:
            # Получаем время последнего измерения
            last_ts = db.fetch_all("""
                SELECT MAX(timestamp) as last_ts FROM measurements
            """)
            if last_ts and last_ts[0]['last_ts']:
                last_timestamp = last_ts[0]['last_ts']
                # Обработка разных типов временных меток (с/без tzinfo)
                if hasattr(last_timestamp, 'replace') and last_timestamp.tzinfo is not None:
                    last_timestamp = last_timestamp.replace(tzinfo=None)
                hours_passed = (datetime.now() - last_timestamp).total_seconds() / 3600
                return True, f"Данные актуальны (обновлены {hours_passed:.1f}ч назад)"
            return True, "Данные найдены"
        else:
            return False, "Нет свежих данных в БД (требуется обновление)"

    except Exception as ex:
        return False, f"Ошибка проверки БД: {ex}"


def run_script(script_name, description, timeout=120):
    """
    Универсальная функция запуска скриптов с корректной обработкой кодировок на Windows

    Args:
        script_name: имя файла скрипта (без пути)
        description: описание для вывода
        timeout: таймаут в секундах
    """
    print(f"\n{description}...")
    try:
        script_path = PROJECT_ROOT / "src" / script_name

        # Ключевое исправление: явная установка кодировки для Windows
        result = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=timeout,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},  # ← КРИТИЧЕСКИ ВАЖНО ДЛЯ WINDOWS
            encoding='utf-8',  # ← Явная кодировка
            errors='ignore'  # ← Игнорировать проблемные символы
        )

        if result.returncode == 0:
            print(f"{description.split('...')[0]} завершён успешно")

            # Показать последние 3 непустые строки вывода
            output_lines = [i for i in result.stdout.strip().split('\n') if i.strip()]
            if output_lines:
                for line in output_lines[-3:]:
                    print(f"   {line}")
            return True
        else:
            print(f"Ошибка {script_name} (код {result.returncode}):")
            # Показать последние 5 строк ошибок (без проблемных символов)
            error_lines = result.stderr.strip().split('\n')[-5:]
            for line in error_lines:
                if line.strip():
                    # Очистка от проблемных символов для безопасного вывода
                    clean_line = ''.join(c for c in line if c.isprintable() or c in '\n\r\t')
                    print(f"   {clean_line}")
            return False

    except subprocess.TimeoutExpired:
        print(f"Таймаут {script_name} (более {timeout} секунд)")
        return False
    except UnicodeDecodeError as er:
        # Дополнительная защита от ошибок кодировки
        print(f"Ошибка кодировки (игнорируется): {er}")
        return True  # Считаем успешным, так как скрипт мог завершиться нормально
    except Exception as ex:
        print(f"Неожиданная ошибка: {ex}")
        return False


def run_parser():
    """Запустить парсер данных"""
    return run_script("parser.py", "Запуск парсера данных с Open-Meteo", timeout=120)


def run_visualizer():
    """Запустить генерацию визуализаций"""
    # Создаём папку output заранее для избежания ошибок
    (PROJECT_ROOT / "output").mkdir(exist_ok=True)
    return run_script("visualizer.py", "Генерация визуализаций", timeout=60)


def run_gui():
    """Запустить GUI приложение"""
    print("\nЗапуск графического интерфейса...")
    print("=" * 60)
    print("Закройте окно приложения для завершения работы")
    print("=" * 60)

    try:
        app_path = PROJECT_ROOT / "src" / "app.py"
        # Для GUI не перехватываем вывод — нужен прямой доступ к окну
        subprocess.run(
            [sys.executable, str(app_path)],
            cwd=PROJECT_ROOT,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"}
        )
        return True
    except KeyboardInterrupt:
        print("\nПриложение закрыто пользователем")
        return True
    except Exception as ex:
        print(f"Ошибка запуска GUI: {ex}")
        return False


def main():
    print("=" * 60)
    print("ЭкоМониторинг Москвы — Автоматический запуск")
    print("=" * 60)
    print(f"Дата: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}")
    print(f"ОС: {sys.platform}")
    print(f"Кодировка по умолчанию: {sys.getdefaultencoding()}")
    print(f"Корневая папка проекта: {PROJECT_ROOT}")
    print()

    # Проверка .env
    env_path = PROJECT_ROOT / ".env"
    if not env_path.exists():
        print("Файл .env не найден!")
        print("Создайте .env на основе .env.example")
        print("Или заполните параметры подключения вручную")
        sys.exit(1)
    else:
        print(f" Найден файл .env")

    # Проверка БД и данных
    db_exists, status = check_database_exists()
    print(f"Статус базы данных: {status}")

    # Решение: запускать парсер или нет
    need_parsing = not db_exists

    if db_exists:
        # Проверяем, прошло ли больше 24 часов с последнего обновления
        db = Database()
        try:
            last_update = db.fetch_all("""
                SELECT MAX(timestamp) as last_ts FROM measurements
            """)
            if last_update and last_update[0]['last_ts']:
                last_timestamp = last_update[0]['last_ts']
                if hasattr(last_timestamp, 'replace') and last_timestamp.tzinfo is not None:
                    last_timestamp = last_timestamp.replace(tzinfo=None)
                hours_passed = (datetime.now() - last_timestamp).total_seconds() / 3600

                if hours_passed > 24:
                    print(f"   → Последнее обновление {hours_passed:.1f}ч назад. Требуется обновление данных")
                    need_parsing = True
                else:
                    print(f"   → Данные актуальны (обновлены {hours_passed:.1f}ч назад)")
        except Exception as ex:
            print(f"Ошибка проверки времени обновления: {ex}")
            need_parsing = True

    # Автоматический парсинг при необходимости
    if need_parsing:
        if not run_parser():
            print("\nНе удалось загрузить данные. Работа приложения невозможна.")
            sys.exit(1)
    else:
        print("\nПропускаем парсинг — данные актуальны")

    # Генерация визуализаций
    if not run_visualizer():
        print("\nВизуализации не созданы, но приложение запустится")
    else:
        print(f"\nВизуализации сохранены в: {PROJECT_ROOT / 'output'}")

    # Запуск GUI
    print()
    run_gui()

    print("\n" + "=" * 60)
    print("Работа приложения завершена")
    print("=" * 60)


if __name__ == "__main__":
    main()
