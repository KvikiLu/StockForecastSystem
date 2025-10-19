"""
ГЛАВНЫЙ ФАЙЛ ПРОГРАММЫ
Магистерская диссертация: Интеллектуальная система прогнозирования акций
"""

import sys
import os
import logging
from pathlib import Path

# Добавление путей к модулям
sys.path.append(os.path.join(os.path.dirname(__file__), 'core'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'gui'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'integration'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('stock_forecast_system.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

def main():
    """Основная функция программы"""
    try:
        print("=" * 60)
        print("ИНТЕЛЛЕКТУАЛЬНАЯ СИСТЕМА ПРОГНОЗИРОВАНИЯ АКЦИЙ")
        print("Магистерская диссертация")
        print("=" * 60)
        
        # Проверка зависимостей
        check_dependencies()
        
        # Запуск графического интерфейса
        from gui.main_window import MainWindow
        app = MainWindow()
        app.run()
        
    except Exception as e:
        logging.error(f"Критическая ошибка при запуске: {e}")
        input("Нажмите Enter для выхода...")
        sys.exit(1)

def check_dependencies():
    """Проверка установленных зависимостей"""
    required_packages = {
        'customtkinter': 'customtkinter',
        'tensorflow': 'tensorflow',
        'pandas': 'pandas',
        'yfinance': 'yfinance',
        'plotly': 'plotly'
    }
    
    missing_packages = []
    for package, import_name in required_packages.items():
        try:
            __import__(import_name)
            print(f"✅ {package}")
        except ImportError:
            missing_packages.append(package)
            print(f"❌ {package}")
    
    if missing_packages:
        print(f"\n⚠ Отсутствуют пакеты: {', '.join(missing_packages)}")
        print("Установите их командой: pip install -r requirements.txt")
        response = input("Продолжить без них? (y/n): ")
        if response.lower() != 'y':
            sys.exit(1)

if __name__ == "__main__":
    main()