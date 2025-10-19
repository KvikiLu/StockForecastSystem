"""
МОДУЛЬ LANGUAGE_MANAGER.PY
Ответственный за: управление переводами, смену языков интерфейса,
                  загрузку языковых файлов, поддержку multilingual
"""

import json
import os
from pathlib import Path
from typing import Dict, Any
import logging

class LanguageManager:
    """Менеджер мультиязычной поддержки"""
    
    def __init__(self, config_dir: str = "config"):
        self.config_dir = Path(config_dir)
        self.current_language = "ru"
        self.translations = {}
        self._load_translations()
    
    def _load_translations(self):
        """Загрузка переводов из JSON файлов"""
        languages_dir = self.config_dir / "languages"
        languages_dir.mkdir(parents=True, exist_ok=True)
        
        # Создание языковых файлов если они не существуют
        self._create_default_translation_files(languages_dir)
        
        # Загрузка переводов
        for lang_file in languages_dir.glob("*.json"):
            lang_code = lang_file.stem
            try:
                with open(lang_file, 'r', encoding='utf-8') as f:
                    self.translations[lang_code] = json.load(f)
                logging.info(f"Загружен язык: {lang_code}")
            except Exception as e:
                logging.error(f"Ошибка загрузки языка {lang_code}: {e}")
    
    def _create_default_translation_files(self, languages_dir: Path):
        """Создание файлов переводов по умолчанию"""
        
        # Русский язык
        ru_translations = {
            "app_title": "Интеллектуальная система прогнозирования акций",
            "menu_file": "Файл",
            "menu_export": "Экспорт",
            "menu_exit": "Выход",
            "menu_language": "Язык",
            "menu_help": "Помощь",
            "menu_view": "Вид",
            "menu_settings": "Настройки",
            "tab_dashboard": "Дашборд",
            "tab_analysis": "Анализ",
            "tab_models": "Модели",
            "tab_forecast": "Прогноз",
            "tab_settings": "Настройки",
            "company_selection": "Выбор компании",
            "search_placeholder": "Поиск по тикеру или названию...",
            "load_data": "Загрузить данные",
            "train_model": "Обучить модель",
            "generate_forecast": "Сгенерировать прогноз",
            "validation": "Валидация",
            "export_results": "Экспорт результатов",
            "import_data": "Импорт данных",
            "status_ready": "Система готова",
            "status_loading": "Загрузка...",
            "status_training": "Обучение модели...",
            "status_forecasting": "Генерация прогноза...",
            "status_exporting": "Экспорт данных...",
            "status_validating": "Валидация...",
            "error_no_company": "Выберите компанию",
            "error_no_data": "Данные не загружены",
            "error_model_not_found": "Модель не найдена",
            "error_loading_failed": "Ошибка загрузки",
            "success_training": "Модель успешно обучена",
            "success_forecast": "Прогноз успешно сгенерирован",
            "success_export": "Экспорт завершен успешно",
            "technical_analysis": "Технический анализ",
            "fundamental_analysis": "Фундаментальный анализ",
            "model_performance": "Производительность модели",
            "forecast_accuracy": "Точность прогноза",
            "data_quality": "Качество данных",
            "confidence_interval": "Доверительный интервал",
            "historical_data": "Исторические данные",
            "real_time_data": "Данные в реальном времени",
            "settings_general": "Общие настройки",
            "settings_data_sources": "Источники данных",
            "settings_model_params": "Параметры модели",
            "settings_ui": "Настройки интерфейса",
            "button_save": "Сохранить",
            "button_cancel": "Отмена",
            "button_apply": "Применить",
            "button_reset": "Сброс",
            "button_ok": "OK",
            "button_yes": "Да",
            "button_no": "Нет",
            "label_company": "Компания",
            "label_symbol": "Тикер",
            "label_price": "Цена",
            "label_volume": "Объем",
            "label_date": "Дата",
            "label_time": "Время",
            "label_period": "Период",
            "label_interval": "Интервал",
            "label_currency": "Валюта",
            "metric_mae": "Средняя абсолютная ошибка",
            "metric_mse": "Средняя квадратичная ошибка",
            "metric_rmse": "Среднеквадратичное отклонение",
            "metric_mape": "Средняя абсолютная процентная ошибка",
            "metric_accuracy": "Точность",
            "chart_price": "График цены",
            "chart_volume": "График объема",
            "chart_technical": "Технические индикаторы",
            "chart_forecast": "Прогноз",
            "report_summary": "Сводка",
            "report_detailed": "Детальный отчет",
            "report_export": "Экспорт отчета",
            "language_russian": "Русский",
            "language_english": "Английский",
            "theme_dark": "Темная",
            "theme_light": "Светлая",
            "theme_system": "Системная",
            "update_available": "Доступно обновление",
            "checking_updates": "Проверка обновлений...",
            "download_update": "Скачать обновление",
            "install_update": "Установить обновление",
            "restart_required": "Требуется перезагрузка",
            "about_program": "О программе",
            "system_status": "Статус системы",
            "help_documentation": "Документация",
            "help_support": "Поддержка",
            "help_feedback": "Обратная связь"
        }
        
        # Английский язык
        en_translations = {
            "app_title": "Intelligent Stock Forecasting System",
            "menu_file": "File",
            "menu_export": "Export",
            "menu_exit": "Exit",
            "menu_language": "Language",
            "menu_help": "Help",
            "menu_view": "View",
            "menu_settings": "Settings",
            "tab_dashboard": "Dashboard",
            "tab_analysis": "Analysis",
            "tab_models": "Models",
            "tab_forecast": "Forecast",
            "tab_settings": "Settings",
            "company_selection": "Company Selection",
            "search_placeholder": "Search by ticker or name...",
            "load_data": "Load Data",
            "train_model": "Train Model",
            "generate_forecast": "Generate Forecast",
            "validation": "Validation",
            "export_results": "Export Results",
            "import_data": "Import Data",
            "status_ready": "System ready",
            "status_loading": "Loading...",
            "status_training": "Training model...",
            "status_forecasting": "Generating forecast...",
            "status_exporting": "Exporting data...",
            "status_validating": "Validating...",
            "error_no_company": "Select a company",
            "error_no_data": "Data not loaded",
            "error_model_not_found": "Model not found",
            "error_loading_failed": "Loading failed",
            "success_training": "Model trained successfully",
            "success_forecast": "Forecast generated successfully",
            "success_export": "Export completed successfully",
            "technical_analysis": "Technical Analysis",
            "fundamental_analysis": "Fundamental Analysis",
            "model_performance": "Model Performance",
            "forecast_accuracy": "Forecast Accuracy",
            "data_quality": "Data Quality",
            "confidence_interval": "Confidence Interval",
            "historical_data": "Historical Data",
            "real_time_data": "Real-time Data",
            "settings_general": "General Settings",
            "settings_data_sources": "Data Sources",
            "settings_model_params": "Model Parameters",
            "settings_ui": "UI Settings",
            "button_save": "Save",
            "button_cancel": "Cancel",
            "button_apply": "Apply",
            "button_reset": "Reset",
            "button_ok": "OK",
            "button_yes": "Yes",
            "button_no": "No",
            "label_company": "Company",
            "label_symbol": "Symbol",
            "label_price": "Price",
            "label_volume": "Volume",
            "label_date": "Date",
            "label_time": "Time",
            "label_period": "Period",
            "label_interval": "Interval",
            "label_currency": "Currency",
            "metric_mae": "Mean Absolute Error",
            "metric_mse": "Mean Squared Error",
            "metric_rmse": "Root Mean Squared Error",
            "metric_mape": "Mean Absolute Percentage Error",
            "metric_accuracy": "Accuracy",
            "chart_price": "Price Chart",
            "chart_volume": "Volume Chart",
            "chart_technical": "Technical Indicators",
            "chart_forecast": "Forecast",
            "report_summary": "Summary",
            "report_detailed": "Detailed Report",
            "report_export": "Export Report",
            "language_russian": "Russian",
            "language_english": "English",
            "theme_dark": "Dark",
            "theme_light": "Light",
            "theme_system": "System",
            "update_available": "Update Available",
            "checking_updates": "Checking for updates...",
            "download_update": "Download Update",
            "install_update": "Install Update",
            "restart_required": "Restart Required",
            "about_program": "About Program",
            "system_status": "System Status",
            "help_documentation": "Documentation",
            "help_support": "Support",
            "help_feedback": "Feedback"
        }
        
        # Сохранение файлов переводов
        translation_files = {
            "ru": ru_translations,
            "en": en_translations
        }
        
        for lang_code, translations in translation_files.items():
            file_path = languages_dir / f"{lang_code}.json"
            if not file_path.exists():
                try:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        json.dump(translations, f, ensure_ascii=False, indent=2)
                    logging.info(f"Создан файл перевода: {file_path}")
                except Exception as e:
                    logging.error(f"Ошибка создания файла перевода {lang_code}: {e}")
    
    def set_language(self, language: str) -> bool:
        """Установка текущего языка"""
        if language in self.translations:
            old_language = self.current_language
            self.current_language = language
            logging.info(f"Язык изменен: {old_language} -> {language}")
            return True
        else:
            logging.warning(f"Попытка установить неподдерживаемый язык: {language}")
            return False
    
    def get_text(self, key: str, default: str = None) -> str:
        """Получение перевода по ключу"""
        translation = self.translations.get(self.current_language, {})
        result = translation.get(key, default)
        
        if result is None:
            # Если перевод не найден, попробовать английский как запасной вариант
            if self.current_language != "en":
                result = self.translations.get("en", {}).get(key, key)
            else:
                result = key
            
            logging.warning(f"Перевод не найден: key='{key}', language='{self.current_language}'")
        
        return result
    
    def get_available_languages(self) -> Dict[str, str]:
        """Получение списка доступных языков"""
        language_names = {
            "ru": self.get_text("language_russian", "Русский"),
            "en": self.get_text("language_english", "English")
        }
        return language_names
    
    def get_current_language_name(self) -> str:
        """Получение названия текущего языка"""
        language_names = self.get_available_languages()
        return language_names.get(self.current_language, self.current_language)
    
    def format_text(self, key: str, **kwargs) -> str:
        """Форматирование перевода с параметрами"""
        text = self.get_text(key)
        try:
            return text.format(**kwargs)
        except KeyError as e:
            logging.warning(f"Отсутствующий параметр в форматировании: {e}")
            return text
        except Exception as e:
            logging.error(f"Ошибка форматирования текста '{key}': {e}")
            return text
    
    def add_custom_translation(self, language: str, key: str, translation: str) -> bool:
        """Добавление пользовательского перевода"""
        if language not in self.translations:
            logging.warning(f"Язык {language} не загружен, невозможно добавить перевод")
            return False
        
        self.translations[language][key] = translation
        
        # Сохранение в файл
        try:
            lang_file = self.config_dir / "languages" / f"{language}.json"
            with open(lang_file, 'w', encoding='utf-8') as f:
                json.dump(self.translations[language], f, ensure_ascii=False, indent=2)
            logging.info(f"Пользовательский перевод добавлен: {language}.{key}")
            return True
        except Exception as e:
            logging.error(f"Ошибка сохранения пользовательского перевода: {e}")
            return False
    
    def reload_translations(self) -> bool:
        """Перезагрузка переводов из файлов"""
        try:
            old_translations = self.translations.copy()
            self.translations = {}
            self._load_translations()
            logging.info("Переводы успешно перезагружены")
            return True
        except Exception as e:
            logging.error(f"Ошибка перезагрузки переводов: {e}")
            self.translations = old_translations
            return False
    
    def get_translation_stats(self) -> Dict[str, Any]:
        """Получение статистики по переводам"""
        stats = {
            "current_language": self.current_language,
            "available_languages": list(self.translations.keys()),
            "translation_counts": {},
            "coverage_percentage": {}
        }
        
        total_keys = set()
        for lang in self.translations.values():
            total_keys.update(lang.keys())
        
        for lang_code, translations in self.translations.items():
            stats["translation_counts"][lang_code] = len(translations)
            if total_keys:
                stats["coverage_percentage"][lang_code] = (len(translations) / len(total_keys)) * 100
            else:
                stats["coverage_percentage"][lang_code] = 0
        
        return stats

# Утилиты для работы с языком
class LanguageUtils:
    """Вспомогательные утилиты для работы с языком"""
    
    @staticmethod
    def detect_system_language() -> str:
        """Определение системного языка"""
        import locale
        try:
            system_lang = locale.getdefaultlocale()[0]
            if system_lang:
                if 'ru' in system_lang.lower():
                    return 'ru'
                else:
                    return 'en'
        except:
            pass
        return 'en'
    
    @staticmethod
    def get_language_flag(language_code: str) -> str:
        """Получение флага для языка"""
        flags = {
            'ru': '🇷🇺',
            'en': '🇺🇸'
        }
        return flags.get(language_code, '🌐')
    
    @staticmethod
    def validate_translation_file(file_path: Path) -> bool:
        """Валидация файла переводов"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                translations = json.load(f)
            
            # Проверка базовой структуры
            if not isinstance(translations, dict):
                return False
            
            # Проверка что все значения - строки
            for key, value in translations.items():
                if not isinstance(key, str) or not isinstance(value, str):
                    return False
            
            return True
            
        except Exception as e:
            logging.error(f"Ошибка валидации файла переводов {file_path}: {e}")
            return False

# Тестовые примеры использования
if __name__ == "__main__":
    # Создание менеджера языка
    lang_manager = LanguageManager()
    
    print("=== ТЕСТ МЕНЕДЖЕРА ЯЗЫКА ===")
    print(f"Текущий язык: {lang_manager.get_current_language_name()}")
    print(f"Доступные языки: {lang_manager.get_available_languages()}")
    
    # Тест получения переводов
    test_keys = ["app_title", "menu_file", "button_save", "status_ready"]
    print("\n=== ТЕСТ ПЕРЕВОДОВ ===")
    for key in test_keys:
        translation = lang_manager.get_text(key)
        print(f"{key}: {translation}")
    
    # Тест смены языка
    print("\n=== ТЕСТ СМЕНЫ ЯЗЫКА ===")
    success = lang_manager.set_language("en")
    print(f"Смена на английский: {'Успешно' if success else 'Ошибка'}")
    
    for key in test_keys:
        translation = lang_manager.get_text(key)
        print(f"{key}: {translation}")
    
    # Статистика
    print("\n=== СТАТИСТИКА ===")
    stats = lang_manager.get_translation_stats()
    print(f"Количество языков: {len(stats['available_languages'])}")
    for lang, count in stats['translation_counts'].items():
        coverage = stats['coverage_percentage'][lang]
        print(f"Язык {lang}: {count} переводов ({coverage:.1f}% покрытие)")
    
    # Тест утилит
    print("\n=== ТЕСТ УТИЛИТ ===")
    system_lang = LanguageUtils.detect_system_language()
    print(f"Системный язык: {system_lang}")
    print(f"Флаг русского: {LanguageUtils.get_language_flag('ru')}")
    print(f"Флаг английского: {LanguageUtils.get_language_flag('en')}")