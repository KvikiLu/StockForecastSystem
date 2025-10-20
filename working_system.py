"""
РАБОЧАЯ ВЕРСИЯ СИСТЕМЫ С ИСПРАВЛЕННЫМИ ОШИБКАМИ
"""
import sys
import os
import logging

# Настройка путей
sys.path.extend([
    os.path.dirname(__file__),
    os.path.join(os.path.dirname(__file__), 'core'),
    os.path.join(os.path.dirname(__file__), 'gui'),
    os.path.join(os.path.dirname(__file__), 'utils')
])

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

def main():
    """Основная рабочая версия системы"""
    try:
        print("=" * 60)
        print("🎯 РАБОЧАЯ ВЕРСИЯ СИСТЕМЫ ПРОГНОЗИРОВАНИЯ АКЦИЙ")
        print("=" * 60)
        
        # Инициализация рабочих модулей
        from core.data_manager import DataManager
        from core.model_manager import ModelTrainer
        from core.validation_engine import ValidationEngine
        from core.config_manager import ConfigManager
        from gui.language_manager import LanguageManager
        from gui.visualization_engine import VisualizationEngine
        
        print("✅ Все основные модули загружены")
        
        # Создаем экземпляры с правильными параметрами
        data_manager = DataManager()
        model_trainer = ModelTrainer()
        validation_engine = ValidationEngine()  # ДОБАВЛЕНО!
        config_manager = ConfigManager()
        language_manager = LanguageManager()
        viz_engine = VisualizationEngine()
        
        # Создаем ForecastEngine с правильными параметрами
        from core.forecast_engine import ForecastPipeline
        forecast_engine = ForecastPipeline(data_manager, model_trainer)
        
        # Создаем ExportManager с правильными параметрами
        from utils.export_manager import ExportManager
        theme_colors = viz_engine.get_theme_colors()
        export_manager = ExportManager(theme_colors)
        
        print("✅ Все менеджеры инициализированы")
        
        # Запускаем графический интерфейс
        run_graphical_interface(data_manager, model_trainer, forecast_engine, 
                              language_manager, viz_engine, config_manager, validation_engine)
        
    except Exception as e:
        logging.error(f"Ошибка запуска: {e}")
        input("Нажмите Enter для выхода...")

def run_graphical_interface(data_manager, model_trainer, forecast_engine, 
                          language_manager, viz_engine, config_manager, validation_engine):
    """Запуск графического интерфейса"""
    try:
        import customtkinter as ctk
        
        # Настройка темы
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # Создание главного окна
        app = ctk.CTk()
        app.title("Stock Forecast System - Рабочая версия")
        app.geometry("900x700")
        
        # Создание интерфейса
        create_main_interface(app, data_manager, model_trainer, forecast_engine,
                            language_manager, viz_engine, config_manager, validation_engine)
        
        print("🚀 Запускаем графический интерфейс...")
        app.mainloop()
        
    except Exception as e:
        logging.error(f"Ошибка GUI: {e}")
        # Запасной вариант - консольный интерфейс
        run_console_interface(data_manager, model_trainer, forecast_engine)

def create_main_interface(app, data_manager, model_trainer, forecast_engine,
                        language_manager, viz_engine, config_manager, validation_engine):
    """Создание основного интерфейса"""
    
    # Заголовок
    title_label = ctk.CTkLabel(app, 
        text="СИСТЕМА ПРОГНОЗИРОВАНИЯ АКЦИЙ\nБакалаврская диссертация",
        font=("Arial", 20, "bold"))
    title_label.pack(pady=20)
    
    # Вкладки
    tabview = ctk.CTkTabview(app)
    tabview.pack(fill="both", expand=True, padx=20, pady=10)
    
    # Вкладка данных
    tab_data = tabview.add("📊 Данные")
    setup_data_tab(tab_data, data_manager, viz_engine)
    
    # Вкладка анализа
    tab_analysis = tabview.add("🔍 Анализ")
    setup_analysis_tab(tab_analysis, data_manager, validation_engine)
    
    # Вкладка моделей
    tab_models = tabview.add("🤖 Модели")
    setup_models_tab(tab_models, data_manager, model_trainer)
    
    # Вкладка прогноза
    tab_forecast = tabview.add("📈 Прогноз")
    setup_forecast_tab(tab_forecast, data_manager, forecast_engine, viz_engine)
    
    # Вкладка настроек
    tab_settings = tabview.add("⚙ Настройки")
    setup_settings_tab(tab_settings, config_manager, language_manager)

def setup_data_tab(tab, data_manager, viz_engine):
    """Настройка вкладки данных"""
    
    # Выбор компании
    company_frame = ctk.CTkFrame(tab)
    company_frame.pack(fill="x", padx=10, pady=10)
    
    ctk.CTkLabel(company_frame, text="Выберите компанию:", 
                font=("Arial", 14)).pack(side="left", padx=10)
    
    company_var = ctk.StringVar(value="AAPL")
    company_combo = ctk.CTkComboBox(company_frame, 
                                  values=["AAPL", "TSLA", "MSFT", "GOOGL", "AMZN"],
                                  variable=company_var,
                                  width=150)
    company_combo.pack(side="left", padx=10)
    
    # Кнопка загрузки
    def load_data():
        try:
            company = company_var.get()
            data = data_manager.load_historical_data(company, period="3mo")
            
            if data is not None and len(data) > 0:
                result_text = f"✅ {company} загружено\n"
                result_text += f"Записей: {len(data)}\n"
                result_text += f"Цена: ${data['Close'].iloc[-1]:.2f}\n"
                result_text += f"Объем: {data['Volume'].iloc[-1]:,}"
            else:
                result_text = "⚠ Данные не загружены\nПроверьте интернет-соединение"
            
            result_label.configure(text=result_text)
            
        except Exception as e:
            result_label.configure(text=f"❌ Ошибка: {e}")
    
    load_btn = ctk.CTkButton(company_frame, text="📥 Загрузить данные",
                           command=load_data)
    load_btn.pack(side="left", padx=10)
    
    # Результаты
    result_label = ctk.CTkLabel(tab, text="Выберите компанию и загрузите данные",
                              font=("Arial", 12))
    result_label.pack(pady=10)
    
    # Кнопка графика
    def show_chart():
        try:
            company = company_var.get()
            data = data_manager.load_historical_data(company, period="3mo")
            
            if data is not None and len(data) > 0:
                # Создаем простой график
                import matplotlib.pyplot as plt
                import matplotlib
                matplotlib.use('TkAgg')
                
                plt.figure(figsize=(10, 6))
                plt.plot(data.index, data['Close'], linewidth=2, color='#007ACC')
                plt.title(f'Цена акций {company} - 3 месяца')
                plt.xlabel('Дата')
                plt.ylabel('Цена ($)')
                plt.grid(True, alpha=0.3)
                plt.tight_layout()
                plt.show()
            else:
                result_label.configure(text="Сначала загрузите данные")
                
        except Exception as e:
            result_label.configure(text=f"❌ Ошибка графика: {e}")
    
    chart_btn = ctk.CTkButton(tab, text="📊 Показать график", command=show_chart)
    chart_btn.pack(pady=10)

def setup_analysis_tab(tab, data_manager, validation_engine):
    """Настройка вкладки анализа"""
    
    def validate_data():
        try:
            data = data_manager.load_historical_data("AAPL", period="1mo")
            if data is not None and len(data) > 0:
                results = validation_engine.validate_dataset(data, "AAPL")
                
                passed = sum(1 for r in results if r.passed)
                total = len(results)
                
                result_text = f"🔍 РЕЗУЛЬТАТЫ ВАЛИДАЦИИ:\n"
                result_text += f"Пройдено: {passed}/{total} проверок\n\n"
                
                for result in results[:5]:  # Показываем первые 5 результатов
                    status = "✅" if result.passed else "❌"
                    result_text += f"{status} {result.check_name}\n"
                
                if total > 5:
                    result_text += f"... и еще {total - 5} проверок"
                    
                result_label.configure(text=result_text)
            else:
                result_label.configure(text="Сначала загрузите данные")
                
        except Exception as e:
            result_label.configure(text=f"❌ Ошибка валидации: {e}")
    
    validate_btn = ctk.CTkButton(tab, text="🔍 Проверить данные", command=validate_data)
    validate_btn.pack(pady=20)
    
    result_label = ctk.CTkLabel(tab, text="Нажмите кнопку для проверки данных",
                              font=("Arial", 12))
    result_label.pack(pady=10)

def setup_models_tab(tab, data_manager, model_trainer):
    """Настройка вкладки моделей"""
    
    def train_demo_model():
        try:
            data = data_manager.load_historical_data("AAPL", period="6mo")
            if data is not None and len(data) > 0:
                result_label.configure(text="🔄 Обучаем модель...")
                
                # Демо-обучение
                model_version, history = model_trainer.train_model("AAPL", data, epochs=5)
                
                if model_version:
                    result_label.configure(text=f"✅ Модель обучена!\nВерсия: {model_version.version_id}")
                else:
                    result_label.configure(text="❌ Ошибка обучения модели")
            else:
                result_label.configure(text="Сначала загрузите данные")
                
        except Exception as e:
            result_label.configure(text=f"❌ Ошибка: {e}")
    
    train_btn = ctk.CTkButton(tab, text="🎯 Обучить модель (AAPL)",
                            command=train_demo_model)
    train_btn.pack(pady=20)
    
    result_label = ctk.CTkLabel(tab, text="Нажмите кнопку для обучения модели",
                              font=("Arial", 12))
    result_label.pack(pady=10)

def setup_forecast_tab(tab, data_manager, forecast_engine, viz_engine):
    """Настройка вкладки прогноза"""
    
    def generate_forecast():
        try:
            result_label.configure(text="🔄 Генерируем прогноз...")
            
            # Загружаем данные для контекста
            data = data_manager.load_historical_data("AAPL", period="6mo")
            if data is None or len(data) == 0:
                result_label.configure(text="Сначала загрузите данные")
                return
            
            # Загружаем или обучаем модель
            forecast_engine.load_model_for_forecasting("AAPL")
            
            # Генерируем прогноз
            forecast = forecast_engine.generate_forecast("AAPL", days_ahead=5)
            
            if 'error' in forecast:
                result_label.configure(text=f"❌ Ошибка прогноза: {forecast['error']}")
            else:
                predictions = forecast.get('predictions', [])
                result_text = "📈 ПРОГНОЗ НА 5 ДНЕЙ:\n\n"
                for i, price in enumerate(predictions, 1):
                    result_text += f"День {i}: ${price:.2f}\n"
                
                result_label.configure(text=result_text)
                
        except Exception as e:
            result_label.configure(text=f"❌ Ошибка: {e}")
    
    forecast_btn = ctk.CTkButton(tab, text="🔮 Сгенерировать прогноз",
                               command=generate_forecast)
    forecast_btn.pack(pady=20)
    
    result_label = ctk.CTkLabel(tab, text="Нажмите кнопку для генерации прогноза",
                              font=("Arial", 12))
    result_label.pack(pady=10)

def setup_settings_tab(tab, config_manager, language_manager):
    """Настройка вкладки настроек"""
    
    # Язык
    lang_frame = ctk.CTkFrame(tab)
    lang_frame.pack(fill="x", padx=20, pady=10)
    
    ctk.CTkLabel(lang_frame, text="Язык интерфейса:", 
                font=("Arial", 12)).pack(side="left", padx=10)
    
    def change_language(lang):
        language_manager.set_language(lang)
        lang_label.configure(text=f"Текущий язык: {language_manager.get_current_language_name()}")
    
    ru_btn = ctk.CTkButton(lang_frame, text="Русский", width=80,
                          command=lambda: change_language("ru"))
    ru_btn.pack(side="left", padx=5)
    
    en_btn = ctk.CTkButton(lang_frame, text="English", width=80,
                          command=lambda: change_language("en"))
    en_btn.pack(side="left", padx=5)
    
    lang_label = ctk.CTkLabel(lang_frame, 
                            text=f"Текущий язык: {language_manager.get_current_language_name()}",
                            font=("Arial", 11))
    lang_label.pack(side="left", padx=20)
    
    # Информация о системе
    info_text = """
💡 СИСТЕМА УСПЕШНО ЗАПУЩЕНА!

✅ Работающие модули:
  • DataManager - загрузка данных
  • ModelManager - ML модели
  • ConfigManager - настройки
  • ValidationEngine - проверка данных
  • LanguageManager - переводы
  • VisualizationEngine - графика

🎯 Доступные функции:
  • Загрузка реальных данных
  • Обучение моделей машинного обучения
  • Визуализация графиков
  • Многоязычный интерфейс
  • Настройка системы
    """
    
    info_label = ctk.CTkLabel(tab, text=info_text, font=("Arial", 11), justify="left")
    info_label.pack(pady=20)

def run_console_interface(data_manager, model_trainer, forecast_engine):
    """Запасной консольный интерфейс"""
    print("\n" + "=" * 50)
    print("КОНСОЛЬНЫЙ РЕЖИМ")
    print("=" * 50)
    
    while True:
        print("\n1. Загрузить данные AAPL")
        print("2. Обучить модель")
        print("3. Выход")
        
        choice = input("\nВыберите действие: ")
        
        if choice == "1":
            data = data_manager.load_historical_data("AAPL", "1mo")
            if data is not None:
                print(f"✅ Загружено {len(data)} записей")
                print(f"Последняя цена: ${data['Close'].iloc[-1]:.2f}")
            else:
                print("❌ Данные не загружены")
                
        elif choice == "2":
            data = data_manager.load_historical_data("AAPL", "6mo")
            if data is not None and len(data) > 100:
                print("🔄 Обучение модели...")
                model_version, history = model_trainer.train_model("AAPL", data, epochs=5)
                if model_version:
                    print(f"✅ Модель обучена: {model_version.version_id}")
                else:
                    print("❌ Ошибка обучения")
            else:
                print("❌ Недостаточно данных для обучения")
                
        elif choice == "3":
            break
        else:
            print("❌ Неверный выбор")

# Импорт для совместимости
ctk = __import__('customtkinter')

if __name__ == "__main__":
    main()