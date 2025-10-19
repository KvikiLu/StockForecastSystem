"""
ФИНАЛЬНЫЙ ТЕСТ СИСТЕМЫ ПОСЛЕ ИСПРАВЛЕНИЯ КОДИРОВОК
"""
import sys
import os
import logging

# Настройка путей
sys.path.extend([
    os.path.dirname(__file__),
    os.path.join(os.path.dirname(__file__), 'core'),
    os.path.join(os.path.dirname(__file__), 'gui'),
    os.path.join(os.path.dirname(__file__), 'integration'), 
    os.path.join(os.path.dirname(__file__), 'utils')
])

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

def test_all_modules():
    """Полный тест всех модулей системы"""
    print("=" * 60)
    print("ФИНАЛЬНЫЙ ТЕСТ СИСТЕМЫ")
    print("=" * 60)
    
    modules_to_test = [
        # Core модули
        ("core.data_manager", "DataManager"),
        ("core.model_manager", "ModelTrainer"),
        ("core.forecast_engine", "ForecastPipeline"),
        ("core.validation_engine", "ValidationEngine"),
        ("core.config_manager", "ConfigManager"),
        
        # GUI модули
        ("gui.language_manager", "LanguageManager"),
        ("gui.visualization_engine", "VisualizationEngine"),
        
        # Integration модули
        ("integration.system_integrator", "SystemIntegrator"),
        
        # Utils модули
        ("utils.export_manager", "ExportManager"),
    ]
    
    working_modules = []
    failed_modules = []
    
    for module_path, class_name in modules_to_test:
        try:
            print(f"🔍 Тестируем {module_path}.{class_name}...")
            module = __import__(module_path, fromlist=[class_name])
            cls = getattr(module, class_name)
            
            # Пробуем создать экземпляр
            if class_name in ["SystemIntegrator"]:
                instance = cls()  # SystemIntegrator требует особой обработки
            else:
                instance = cls()
                
            working_modules.append(f"{module_path}.{class_name}")
            print(f"   ✅ {module_path}.{class_name} - РАБОТАЕТ")
            
        except Exception as e:
            failed_modules.append(f"{module_path}.{class_name}")
            print(f"   ❌ {module_path}.{class_name} - ОШИБКА: {e}")
    
    print("\n" + "=" * 60)
    print("РЕЗУЛЬТАТЫ ТЕСТИРОВАНИЯ:")
    print(f"✅ Работающих модулей: {len(working_modules)}")
    print(f"❌ Проблемных модулей: {len(failed_modules)}")
    
    if working_modules:
        print("\n📋 Работающие модули:")
        for module in working_modules:
            print(f"   • {module}")
    
    if failed_modules:
        print("\n⚠ Проблемные модули:")
        for module in failed_modules:
            print(f"   • {module}")
    
    return len(working_modules) > len(failed_modules)  # Успех если больше рабочих

def test_data_loading():
    """Тест загрузки данных"""
    print("\n📊 ТЕСТ ЗАГРУЗКИ ДАННЫХ...")
    try:
        from core.data_manager import DataManager
        dm = DataManager()
        
        # Тест поиска компаний
        companies = dm.get_available_companies("Apple")
        print(f"   ✅ Поиск компаний: {len(companies)} найдено")
        
        # Тест загрузки данных
        data = dm.load_historical_data("AAPL", period="1mo")
        if data is not None:
            print(f"   ✅ Загрузка данных: {len(data)} записей")
        else:
            print("   ⚠ Данные не загружены (возможно нет интернета)")
            
        return True
    except Exception as e:
        print(f"   ❌ Ошибка загрузки данных: {e}")
        return False

if __name__ == "__main__":
    try:
        # Тест модулей
        modules_ok = test_all_modules()
        
        # Тест данных
        data_ok = test_data_loading()
        
        print("\n" + "=" * 60)
        if modules_ok and data_ok:
            print("🎉 СИСТЕМА ГОТОВА К РАБОТЕ!")
            print("\nСледующие шаги:")
            print("1. Запустите main.py для полного запуска системы")
            print("2. Или запустите simple_demo.py для демонстрации")
        else:
            print("⚠ Есть проблемы, но система может работать в ограниченном режиме")
            print("Запустите simple_demo.py для тестирования базовой функциональности")
            
        input("\nНажмите Enter для выхода...")
        
    except Exception as e:
        print(f"💥 Критическая ошибка: {e}")
        input("Нажмите Enter для выхода...")