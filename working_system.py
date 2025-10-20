"""
РАБОЧАЯ ВЕРСИЯ СИСТЕМЫ С ИСПРАВЛЕННЫМИ ОШИБКАМИ И ДОБАВЛЕННЫМИ ВОЗМОЖНОСТЯМИ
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
                              language_manager, viz_engine, config_manager, validation_engine, export_manager)
        
    except Exception as e:
        logging.error(f"Ошибка запуска: {e}")
        input("Нажмите Enter для выхода...")

def run_graphical_interface(data_manager, model_trainer, forecast_engine, 
                          language_manager, viz_engine, config_manager, validation_engine, export_manager):
    """Запуск графического интерфейса"""
    try:
        import customtkinter as ctk
        
        # Настройка темы
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # Создание главного окна
        app = ctk.CTk()
        app.title("Stock Forecast System - Рабочая версия")
        app.geometry("1000x800")
        
        # Создание интерфейса
        create_main_interface(app, data_manager, model_trainer, forecast_engine,
                            language_manager, viz_engine, config_manager, validation_engine, export_manager)
        
        print("🚀 Запускаем графический интерфейс...")
        app.mainloop()
        
    except Exception as e:
        logging.error(f"Ошибка GUI: {e}")
        # Запасной вариант - консольный интерфейс
        run_console_interface(data_manager, model_trainer, forecast_engine)

def create_main_interface(app, data_manager, model_trainer, forecast_engine,
                        language_manager, viz_engine, config_manager, validation_engine, export_manager):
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
    setup_analysis_tab(tab_analysis, data_manager, validation_engine, viz_engine)
    
    # Вкладка моделей
    tab_models = tabview.add("🤖 Модели")
    setup_models_tab(tab_models, data_manager, model_trainer)
    
    # Вкладка прогноза
    tab_forecast = tabview.add("📈 Прогноз")
    setup_forecast_tab(tab_forecast, data_manager, forecast_engine, viz_engine, export_manager)
    
    # Вкладка настроек
    tab_settings = tabview.add("⚙ Настройки")
    setup_settings_tab(tab_settings, config_manager, language_manager, viz_engine)

def setup_data_tab(tab, data_manager, viz_engine):
    """Настройка вкладки данных с управлением кэшем"""
    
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
    
    # Фрейм управления кэшем визуализации
    cache_frame = ctk.CTkFrame(tab)
    cache_frame.pack(fill="x", padx=10, pady=10)
    
    ctk.CTkLabel(cache_frame, text="Управление кэшем графиков:", 
                font=("Arial", 12, "bold")).pack(anchor="w", padx=10, pady=5)
    
    cache_controls_frame = ctk.CTkFrame(cache_frame)
    cache_controls_frame.pack(fill="x", padx=10, pady=5)
    
    def clear_cache():
        try:
            cleared_count = viz_engine.clear_cache()
            cache_result_label.configure(text=f"✅ Очищено {cleared_count} файлов кэша")
        except Exception as e:
            cache_result_label.configure(text=f"❌ Ошибка очистки кэша: {e}")
    
    def show_cache_stats():
        try:
            stats = viz_engine.get_cache_stats()
            stats_text = f"📊 Статистика кэша:\n"
            stats_text += f"• Файлов: {stats['total_files']}\n"
            stats_text += f"• Размер: {stats['total_size_mb']:.2f} MB\n"
            stats_text += f"• Старых файлов: {stats['old_files_count']}"
            cache_result_label.configure(text=stats_text)
        except Exception as e:
            cache_result_label.configure(text=f"❌ Ошибка получения статистики: {e}")
    
    clear_btn = ctk.CTkButton(cache_controls_frame, text="🧹 Очистить кэш",
                            command=clear_cache, width=120)
    clear_btn.pack(side="left", padx=5)
    
    stats_btn = ctk.CTkButton(cache_controls_frame, text="📊 Статистика кэша",
                            command=show_cache_stats, width=120)
    stats_btn.pack(side="left", padx=5)
    
    cache_result_label = ctk.CTkLabel(cache_frame, text="Нажмите для управления кэшем графиков",
                                    font=("Arial", 11), justify="left")
    cache_result_label.pack(pady=5)
    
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

def setup_analysis_tab(tab, data_manager, validation_engine, viz_engine):
    """Настройка вкладки анализа с реальной валидацией на русском языке и экспортом графиков"""
    
    def translate_check_name(check_name):
        """Перевод названий проверок на русский язык"""
        translations = {
            'completeness_required_columns': 'Наличие обязательных колонок',
            'completeness_missing_values': 'Пропущенные значения',
            'date_continuity': 'Непрерывность временного ряда',
            'price_sanity_Open': 'Корректность цен Open',
            'price_sanity_High': 'Корректность цен High', 
            'price_sanity_Low': 'Корректность цен Low',
            'price_sanity_Close': 'Корректность цен Close',
            'price_sanity_high_low': 'Соответствие High >= Low',
            'volume_sanity': 'Корректность объемов',
            'outliers_detection': 'Обнаружение выбросов',
            'stationarity': 'Стационарность ряда',
            'autocorrelation': 'Автокорреляция',
            'model_age': 'Возраст модели',
            'data_drift': 'Дрейф данных',
            'performance_degradation': 'Деградация производительности',
            'confidence_intervals': 'Доверительные интервалы',
            'forecast_consistency': 'Согласованность прогноза',
            'forecast_volatility': 'Волатильность прогноза'
        }
        return translations.get(check_name, check_name)
    
    def translate_message(message):
        """Перевод сообщений на русский язык"""
        translations = {
            'All required columns present': 'Все обязательные колонки присутствуют',
            'Missing required columns': 'Отсутствуют обязательные колонки',
            'Missing values within normal range': 'Пропущенные значения в пределах нормы',
            'Too many missing values': 'Слишком много пропущенных значений',
            'Time series is continuous': 'Временной ряд непрерывен',
            'Data gaps detected': 'Обнаружены пропуски в данных',
            'Prices are correct': 'Цены корректны',
            'Negative prices found': 'Обнаружены отрицательные цены',
            'Volume data is correct': 'Данные об объемах корректны',
            'Negative volumes found': 'Обнаружены отрицательные объемы',
            'Outliers within normal range': 'Выбросы в пределах нормы',
            'Extreme outliers detected': 'Обнаружены экстремальные выбросы',
            'Series is stationary': 'Ряд стационарен',
            'Series is not stationary': 'Ряд нестационарен',
            'Autocorrelation detected': 'Обнаружена автокорреляция',
            'Autocorrelation is insignificant': 'Автокорреляция незначительна',
            'Model is up to date': 'Модель актуальна',
            'Model is outdated': 'Модель устарела',
            'Data drift within normal range': 'Дрейф данных в пределах нормы',
            'Data drift detected': 'Обнаружен дрейф данных',
            'Model performance is satisfactory': 'Производительность модели удовлетворительная',
            'High prediction error': 'Высокая ошибка прогноза',
            'Confidence intervals are correct': 'Доверительные интервалы корректны',
            'Invalid confidence intervals': 'Некорректные доверительные интервалы',
            'Forecast is consistent': 'Прогноз согласован',
            'Sudden jumps in forecast detected': 'Обнаружены резкие скачки в прогнозе',
            'Forecast volatility is normal': 'Волатильность прогноза в пределах нормы',
            'Forecast volatility exceeds historical': 'Волатильность прогноза превышает историческую'
        }
        
        # Заменяем части сообщений
        for eng, rus in translations.items():
            if eng in message:
                message = message.replace(eng, rus)
        return message
    
    def translate_severity(severity):
        """Перевод уровня серьезности"""
        translations = {
            'info': 'информация',
            'warning': 'предупреждение', 
            'error': 'ошибка',
            'critical': 'критическая'
        }
        return translations.get(severity, severity)
    
    def validate_data():
        try:
            # Загружаем данные для валидации
            data = data_manager.load_historical_data("AAPL", period="3mo")
            if data is not None and len(data) > 0:
                result_label.configure(text="🔄 Выполняется валидация данных...")
                
                # Создаем тестовые метаданные модели для валидации
                test_model_metadata = {
                    'created_date': '2024-01-01T00:00:00',
                    'performance_metrics': {'mape': 3.5},
                    'data_statistics': {'close_mean': data['Close'].mean()}
                }
                
                # Создаем тестовый прогноз для валидации
                test_forecast = {
                    'predictions': [data['Close'].iloc[-1] * 1.01, data['Close'].iloc[-1] * 1.02],
                    'confidence_intervals': [
                        (data['Close'].iloc[-1] * 0.99, data['Close'].iloc[-1] * 1.03),
                        (data['Close'].iloc[-1] * 1.00, data['Close'].iloc[-1] * 1.04)
                    ]
                }
                
                # Выполняем полную валидацию
                report = validation_engine.generate_validation_report(
                    data, 
                    test_model_metadata,
                    test_forecast,
                    "AAPL"
                )
                
                # Формируем понятный результат на русском
                summary = report['summary']
                
                # Переводим общий статус
                status_translation = {
                    'OK': '✅ ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ',
                    'WARNING': '⚠️ ЕСТЬ ПРЕДУПРЕЖДЕНИЯ', 
                    'CRITICAL': '❌ КРИТИЧЕСКИЕ ОШИБКИ'
                }
                
                result_text = f"🔍 ПОЛНЫЙ ОТЧЕТ ВАЛИДАЦИИ:\n"
                result_text += f"📊 Общий статус: {status_translation.get(report['overall_status'], report['overall_status'])}\n"
                result_text += f"✅ Пройдено проверок: {summary['passed_checks']}/{summary['total_checks']}\n"
                result_text += f"⚠️ Предупреждения: {summary['warnings']}\n"
                result_text += f"❌ Ошибки: {summary['errors']}\n\n"
                
                # Детали по валидации данных
                data_results = report['data_validation']
                result_text += "📈 ВАЛИДАЦИЯ ДАННЫХ:\n"
                
                for result in data_results:
                    status = "✅" if result['passed'] else "❌"
                    severity = translate_severity(result['severity'])
                    check_name = translate_check_name(result['check_name'])
                    message = translate_message(result['message'])
                    
                    if result['severity'] == 'error' and not result['passed']:
                        result_text += f"{status} ❗{check_name}: {message}\n"
                    elif result['severity'] == 'warning' and not result['passed']:
                        result_text += f"{status} ⚠️ {check_name}: {message}\n"
                    elif result['passed']:
                        result_text += f"{status} {check_name}: {message}\n"
                
                # Добавляем информацию о модели если есть
                model_results = report['model_validation']
                if model_results:
                    result_text += "\n🤖 ВАЛИДАЦИЯ МОДЕЛИ:\n"
                    for result in model_results[:3]:  # Показываем первые 3
                        status = "✅" if result['passed'] else "❌"
                        check_name = translate_check_name(result['check_name'])
                        message = translate_message(result['message'])
                        result_text += f"{status} {check_name}: {message}\n"
                
                # Добавляем информацию о прогнозе если есть
                forecast_results = report['forecast_validation']
                if forecast_results:
                    result_text += "\n📊 ВАЛИДАЦИЯ ПРОГНОЗА:\n"
                    for result in forecast_results[:2]:  # Показываем первые 2
                        status = "✅" if result['passed'] else "❌"
                        check_name = translate_check_name(result['check_name'])
                        message = translate_message(result['message'])
                        result_text += f"{status} {check_name}: {message}\n"
                
                result_label.configure(text=result_text)
                
            else:
                result_label.configure(text="❌ Данные не загружены для валидации")
                
        except Exception as e:
            result_label.configure(text=f"❌ Ошибка валидации: {str(e)}")
            import traceback
            print("DEBUG Validation error:", traceback.format_exc())
    
    # Создаем прокручиваемую область для результатов
    scroll_frame = ctk.CTkScrollableFrame(tab, height=400)
    scroll_frame.pack(fill="both", expand=True, padx=20, pady=10)
    
    # Фрейм для кнопок валидации
    validation_frame = ctk.CTkFrame(tab)
    validation_frame.pack(fill="x", padx=20, pady=5)
    
    validate_btn = ctk.CTkButton(validation_frame, text="🔍 Выполнить полную валидацию", 
                               command=validate_data, font=("Arial", 14),
                               fg_color="#007ACC", hover_color="#005A9E")
    validate_btn.pack(side="left", padx=5, pady=5)
    
    # Фрейм для экспорта графиков
    export_frame = ctk.CTkFrame(tab)
    export_frame.pack(fill="x", padx=20, pady=5)
    
    ctk.CTkLabel(export_frame, text="Экспорт графиков анализа:", 
                font=("Arial", 12, "bold")).pack(anchor="w", padx=10, pady=5)
    
    export_controls_frame = ctk.CTkFrame(export_frame)
    export_controls_frame.pack(fill="x", padx=10, pady=5)
    
    def export_validation_chart():
        try:
            data = data_manager.load_historical_data("AAPL", period="3mo")
            if data is not None and len(data) > 0:
                result = viz_engine.export_analysis_chart(
                    data, 
                    "AAPL", 
                    "validation_analysis",
                    "Статистический анализ данных AAPL"
                )
                if result['success']:
                    export_result_label.configure(text=f"✅ График экспортирован: {result['filepath']}")
                else:
                    export_result_label.configure(text=f"❌ Ошибка экспорта: {result['message']}")
            else:
                export_result_label.configure(text="❌ Сначала загрузите данные для анализа")
        except Exception as e:
            export_result_label.configure(text=f"❌ Ошибка экспорта графика: {e}")
    
    def export_correlation_matrix():
        try:
            data = data_manager.load_historical_data("AAPL", period="3mo")
            if data is not None and len(data) > 0:
                result = viz_engine.export_correlation_heatmap(
                    data,
                    "AAPL",
                    "Матрица корреляции AAPL"
                )
                if result['success']:
                    export_result_label.configure(text=f"✅ Матрица корреляции экспортирована: {result['filepath']}")
                else:
                    export_result_label.configure(text=f"❌ Ошибка экспорта: {result['message']}")
            else:
                export_result_label.configure(text="❌ Сначала загрузите данные для анализа")
        except Exception as e:
            export_result_label.configure(text=f"❌ Ошибка экспорта матрицы: {e}")
    
    export_chart_btn = ctk.CTkButton(export_controls_frame, text="📈 Экспорт анализа",
                                   command=export_validation_chart, width=140)
    export_chart_btn.pack(side="left", padx=5)
    
    export_corr_btn = ctk.CTkButton(export_controls_frame, text="🔗 Экспорт корреляции",
                                  command=export_correlation_matrix, width=140)
    export_corr_btn.pack(side="left", padx=5)
    
    export_result_label = ctk.CTkLabel(export_frame, text="Экспортируйте графики анализа данных",
                                     font=("Arial", 11))
    export_result_label.pack(pady=5)
    
    result_label = ctk.CTkLabel(scroll_frame, 
                              text="Нажмите кнопку для выполнения полной валидации данных, моделей и прогнозов\n\n"
                                   "Будут проверены:\n"
                                   "• Качество и полнота данных\n" 
                                   "• Корректность цен и объемов\n"
                                   "• Стационарность временного ряда\n"
                                   "• Наличие выбросов\n"
                                   "• Состояние моделей машинного обучения\n"
                                   "• Качество прогнозов",
                              font=("Arial", 12), 
                              justify="left")
    result_label.pack(pady=10, padx=10, anchor="w")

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

def setup_forecast_tab(tab, data_manager, forecast_engine, viz_engine, export_manager):
    """Настройка вкладки прогноза с экспортом"""
    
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
                
                # Сохраняем прогноз для экспорта
                global current_forecast, current_historical_data
                current_forecast = forecast
                current_historical_data = data
                
        except Exception as e:
            result_label.configure(text=f"❌ Ошибка: {e}")
    
    def export_forecast_plot():
        try:
            if 'current_forecast' not in globals() or 'current_historical_data' not in globals():
                export_result_label.configure(text="❌ Сначала сгенерируйте прогноз")
                return
            
            result = viz_engine.export_forecast_plot(
                current_historical_data,
                current_forecast,
                "AAPL",
                "Прогноз цен AAPL"
            )
            
            if result['success']:
                export_result_label.configure(text=f"✅ График прогноза экспортирован: {result['filepath']}")
            else:
                export_result_label.configure(text=f"❌ Ошибка экспорта: {result['message']}")
                
        except Exception as e:
            export_result_label.configure(text=f"❌ Ошибка экспорта графика: {e}")
    
    def export_forecast_report():
        try:
            if 'current_forecast' not in globals() or 'current_historical_data' not in globals():
                export_result_label.configure(text="❌ Сначала сгенерируйте прогноз")
                return
            
            # Тестовые данные компании
            company_info = {
                'name': 'Apple Inc.',
                'sector': 'Technology',
                'industry': 'Consumer Electronics',
                'marketCap': 3000000000000,
                'currency': 'USD'
            }
            
            result = export_manager.export_forecast(
                current_forecast,
                current_historical_data,
                company_info,
                'pdf'
            )
            
            if result['success']:
                export_result_label.configure(text=f"✅ Отчет экспортирован: {result['filepath']}")
            else:
                export_result_label.configure(text=f"❌ Ошибка экспорта: {result['message']}")
                
        except Exception as e:
            export_result_label.configure(text=f"❌ Ошибка экспорта отчета: {e}")
    
    # Глобальные переменные для хранения текущего прогноза
    global current_forecast, current_historical_data
    current_forecast = None
    current_historical_data = None
    
    # Фрейм для генерации прогноза
    forecast_frame = ctk.CTkFrame(tab)
    forecast_frame.pack(fill="x", padx=20, pady=10)
    
    forecast_btn = ctk.CTkButton(forecast_frame, text="🔮 Сгенерировать прогноз",
                               command=generate_forecast, font=("Arial", 14))
    forecast_btn.pack(pady=10)
    
    result_label = ctk.CTkLabel(forecast_frame, text="Нажмите кнопку для генерации прогноза",
                              font=("Arial", 12))
    result_label.pack(pady=10)
    
    # Фрейм для экспорта
    export_frame = ctk.CTkFrame(tab)
    export_frame.pack(fill="x", padx=20, pady=10)
    
    ctk.CTkLabel(export_frame, text="Экспорт результатов:", 
                font=("Arial", 12, "bold")).pack(anchor="w", padx=10, pady=5)
    
    export_controls_frame = ctk.CTkFrame(export_frame)
    export_controls_frame.pack(fill="x", padx=10, pady=5)
    
    export_plot_btn = ctk.CTkButton(export_controls_frame, text="📊 Экспорт графика",
                                  command=export_forecast_plot, width=140)
    export_plot_btn.pack(side="left", padx=5)
    
    export_report_btn = ctk.CTkButton(export_controls_frame, text="📄 Экспорт отчета",
                                    command=export_forecast_report, width=140)
    export_report_btn.pack(side="left", padx=5)
    
    export_result_label = ctk.CTkLabel(export_frame, text="Сгенерируйте прогноз для экспорта",
                                     font=("Arial", 11))
    export_result_label.pack(pady=5)

def setup_settings_tab(tab, config_manager, language_manager, viz_engine):
    """Настройка вкладки настроек со статистикой визуализации"""
    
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
    
    # Статистика визуализации
    viz_stats_frame = ctk.CTkFrame(tab)
    viz_stats_frame.pack(fill="x", padx=20, pady=10)
    
    ctk.CTkLabel(viz_stats_frame, text="Статистика визуализации:", 
                font=("Arial", 12, "bold")).pack(anchor="w", padx=10, pady=5)
    
    def update_viz_stats():
        try:
            stats = viz_engine.get_visualization_stats()
            stats_text = f"📈 СТАТИСТИКА ВИЗУАЛИЗАЦИИ:\n\n"
            stats_text += f"• Сгенерировано графиков: {stats.get('charts_generated', 0)}\n"
            stats_text += f"• Экспортировано файлов: {stats.get('exports_count', 0)}\n"
            stats_text += f"• Использовано тем: {stats.get('themes_used', 0)}\n"
            stats_text += f"• Размер кэша: {stats.get('cache_size_mb', 0):.2f} MB\n"
            stats_text += f"• Активных графиков: {stats.get('active_charts', 0)}"
            
            viz_stats_label.configure(text=stats_text)
        except Exception as e:
            viz_stats_label.configure(text=f"❌ Ошибка получения статистики: {e}")
    
    refresh_stats_btn = ctk.CTkButton(viz_stats_frame, text="🔄 Обновить статистику",
                                    command=update_viz_stats, width=140)
    refresh_stats_btn.pack(anchor="w", padx=10, pady=5)
    
    viz_stats_label = ctk.CTkLabel(viz_stats_frame, 
                                 text="Нажмите кнопку для обновления статистики",
                                 font=("Arial", 11), justify="left")
    viz_stats_label.pack(pady=5, padx=10, anchor="w")
    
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
  • ExportManager - экспорт отчетов

🎯 Доступные функции:
  • Загрузка реальных данных
  • Обучение моделей машинного обучения
  • Визуализация графиков
  • Многоязычный интерфейс
  • Экспорт отчетов и графиков
  • Управление кэшем визуализации
  • Статистика системы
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