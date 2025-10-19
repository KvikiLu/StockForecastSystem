"""
МОДУЛЬ SYSTEM_INTEGRATOR.PY
Ответственный за: интеграцию всех модулей, управление workflows, обработку ошибок,
                  координацию данных, обеспечение согласованности системы
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
from datetime import datetime
import threading
import queue
from enum import Enum
import json

# Импорт всех модулей системы
from data_manager import DataManager
from model_manager import ModelTrainer, ModelRegistry
from forecast_engine import ForecastPipeline
from visualization_engine import VisualizationEngine
from export_manager import ExportManager
from validation_engine import ValidationEngine
from config_manager import ConfigManager
from main_window import MainWindow, LanguageManager

class SystemStatus(Enum):
    """Статусы работы системы"""
    INITIALIZING = "initializing"
    READY = "ready"
    LOADING_DATA = "loading_data"
    TRAINING_MODEL = "training_model"
    GENERATING_FORECAST = "generating_forecast"
    EXPORTING = "exporting"
    ERROR = "error"
    MAINTENANCE = "maintenance"

class WorkflowType(Enum):
    """Типы рабочих процессов"""
    DATA_ANALYSIS = "data_analysis"
    MODEL_TRAINING = "model_training"
    FORECAST_GENERATION = "forecast_generation"
    FULL_ANALYSIS = "full_analysis"
    MODEL_VALIDATION = "model_validation"

class SystemEvent:
    """Класс для системных событий"""
    
    def __init__(self, event_type: str, data: Any = None, timestamp: datetime = None):
        self.event_type = event_type
        self.data = data
        self.timestamp = timestamp or datetime.now()
        self.event_id = f"{event_type}_{self.timestamp.strftime('%Y%m%d_%H%M%S_%f')}"

class SystemIntegrator:
    """Основной класс интегратора системы"""
    
    def __init__(self, config_dir: str = "config"):
        # Инициализация состояния системы
        self.status = SystemStatus.INITIALIZING
        self.current_symbol = None
        self.active_workflow = None
        self.event_queue = queue.Queue()
        self.workflow_thread = None
        self.stop_workflow = threading.Event()
        
        # Инициализация модулей
        self._initialize_modules(config_dir)
        
        # Настройка связей между модулями
        self._setup_module_integration()
        
        # Запуск мониторинга
        self._start_system_monitoring()
        
        self.status = SystemStatus.READY
        self._log_system_event("system_initialized", "Система успешно инициализирована")
    
    def _initialize_modules(self, config_dir: str):
        """Инициализация всех модулей системы"""
        try:
            # Менеджер конфигурации (первым, т.к. нужен другим модулям)
            self.config_manager = ConfigManager(config_dir)
            self._log_system_event("module_initialized", "ConfigManager инициализирован")
            
            # Менеджер данных
            self.data_manager = DataManager()
            self._log_system_event("module_initialized", "DataManager инициализирован")
            
            # Менеджер моделей
            self.model_manager = ModelTrainer()
            self._log_system_event("module_initialized", "ModelManager инициализирован")
            
            # Движок прогнозирования
            self.forecast_engine = ForecastPipeline(self.data_manager, self.model_manager)
            self._log_system_event("module_initialized", "ForecastEngine инициализирован")
            
            # Движок визуализации
            self.viz_engine = VisualizationEngine()
            self._log_system_event("module_initialized", "VisualizationEngine инициализирован")
            
            # Менеджер экспорта
            theme_colors = self.viz_engine.get_theme_colors()
            self.export_manager = ExportManager(theme_colors)
            self._log_system_event("module_initialized", "ExportManager инициализирован")
            
            # Движок валидации
            self.validation_engine = ValidationEngine()
            self._log_system_event("module_initialized", "ValidationEngine инициализирован")
            
            # Менеджер языка (для GUI)
            self.language_manager = LanguageManager()
            self._log_system_event("module_initialized", "LanguageManager инициализирован")
            
        except Exception as e:
            self.status = SystemStatus.ERROR
            self._log_system_event("initialization_error", f"Ошибка инициализации модулей: {str(e)}")
            raise
    
    def _setup_module_integration(self):
        """Настройка интеграции между модулями"""
        try:
            # Передача конфигураций в модули
            self._apply_system_configurations()
            
            # Настройка callback'ов и обработчиков событий
            self._setup_event_handlers()
            
            self._log_system_event("integration_complete", "Интеграция модулей завершена")
            
        except Exception as e:
            self._log_system_event("integration_error", f"Ошибка интеграции модулей: {str(e)}")
            raise
    
    def _apply_system_configurations(self):
        """Применение конфигураций системы к модулям"""
        # Конфигурация источников данных
        data_sources_config = self.config_manager.get_data_sources_config()
        for source_config in data_sources_config:
            if source_config.enabled:
                self.data_manager.set_data_source(source_config.type.value)
        
        # Конфигурация API
        api_config = self.config_manager.get_api_config()
        # Здесь можно передать API конфигурацию в соответствующие модули
        
        self._log_system_event("config_applied", "Конфигурации применены к модулям")
    
    def _setup_event_handlers(self):
        """Настройка обработчиков событий между модулями"""
        # В будущем здесь можно добавить систему подписок на события
        pass
    
    def _start_system_monitoring(self):
        """Запуск мониторинга системы"""
        self.monitor_thread = threading.Thread(target=self._system_monitor, daemon=True)
        self.monitor_thread.start()
        self._log_system_event("monitoring_started", "Мониторинг системы запущен")
    
    def _system_monitor(self):
        """Мониторинг состояния системы"""
        while True:
            try:
                # Проверка состояния модулей
                self._check_module_health()
                
                # Обработка событий из очереди
                self._process_pending_events()
                
                # Пауза между проверками
                threading.Event().wait(5)
                
            except Exception as e:
                self._log_system_event("monitor_error", f"Ошибка мониторинга: {str(e)}")
    
    def _check_module_health(self):
        """Проверка работоспособности модулей"""
        health_status = {
            'data_manager': self._check_module_health_status(self.data_manager),
            'model_manager': self._check_module_health_status(self.model_manager),
            'forecast_engine': self._check_module_health_status(self.forecast_engine),
            'config_manager': self._check_module_health_status(self.config_manager)
        }
        
        if not all(health_status.values()):
            self.status = SystemStatus.ERROR
            failed_modules = [k for k, v in health_status.items() if not v]
            self._log_system_event("module_health_check_failed", 
                                 f"Проблемы с модулями: {failed_modules}")
    
    def _check_module_health_status(self, module) -> bool:
        """Проверка здоровья отдельного модуля"""
        try:
            # Базовая проверка - модуль должен иметь атрибуты и методы
            return hasattr(module, '__class__') and module is not None
        except:
            return False
    
    def _process_pending_events(self):
        """Обработка ожидающих событий"""
        try:
            while not self.event_queue.empty():
                event = self.event_queue.get_nowait()
                self._handle_system_event(event)
        except queue.Empty:
            pass
    
    def _handle_system_event(self, event: SystemEvent):
        """Обработка системного события"""
        handlers = {
            'data_loaded': self._on_data_loaded,
            'model_trained': self._on_model_trained,
            'forecast_generated': self._on_forecast_generated,
            'validation_completed': self._on_validation_completed,
            'export_completed': self._on_export_completed,
            'error_occurred': self._on_error_occurred
        }
        
        handler = handlers.get(event.event_type)
        if handler:
            handler(event)
    
    def _log_system_event(self, event_type: str, message: str, data: Any = None):
        """Логирование системного события"""
        event = SystemEvent(event_type, {'message': message, 'data': data})
        self.event_queue.put(event)
        
        # Также логируем в файл
        log_message = f"[{event.timestamp}] {event_type}: {message}"
        if data:
            log_message += f" | Data: {data}"
        
        logging.info(log_message)
    
    def execute_workflow(self, workflow_type: WorkflowType, symbol: str, 
                        **kwargs) -> Dict[str, Any]:
        """Выполнение рабочего процесса"""
        if self.status != SystemStatus.READY:
            return {'success': False, 'error': 'Система не готова'}
        
        self.current_symbol = symbol
        self.active_workflow = workflow_type
        self.status = SystemStatus.LOADING_DATA
        
        self._log_system_event("workflow_started", 
                             f"Запущен workflow: {workflow_type.value} для {symbol}")
        
        # Запуск workflow в отдельном потоке
        self.stop_workflow.clear()
        self.workflow_thread = threading.Thread(
            target=self._execute_workflow_thread,
            args=(workflow_type, symbol, kwargs),
            daemon=True
        )
        self.workflow_thread.start()
        
        return {'success': True, 'workflow_id': f"{workflow_type.value}_{symbol}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"}
    
    def _execute_workflow_thread(self, workflow_type: WorkflowType, symbol: str, kwargs: Dict):
        """Выполнение workflow в отдельном потоке"""
        try:
            if workflow_type == WorkflowType.DATA_ANALYSIS:
                result = self._workflow_data_analysis(symbol, **kwargs)
            elif workflow_type == WorkflowType.MODEL_TRAINING:
                result = self._workflow_model_training(symbol, **kwargs)
            elif workflow_type == WorkflowType.FORECAST_GENERATION:
                result = self._workflow_forecast_generation(symbol, **kwargs)
            elif workflow_type == WorkflowType.FULL_ANALYSIS:
                result = self._workflow_full_analysis(symbol, **kwargs)
            elif workflow_type == WorkflowType.MODEL_VALIDATION:
                result = self._workflow_model_validation(symbol, **kwargs)
            else:
                result = {'success': False, 'error': 'Неизвестный тип workflow'}
            
            # Отправка результата
            self._log_system_event("workflow_completed", 
                                 f"Workflow {workflow_type.value} завершен", result)
            
        except Exception as e:
            error_result = {'success': False, 'error': str(e)}
            self._log_system_event("workflow_error", 
                                 f"Ошибка в workflow {workflow_type.value}", error_result)
        
        finally:
            self.status = SystemStatus.READY
            self.active_workflow = None
    
    def _workflow_data_analysis(self, symbol: str, **kwargs) -> Dict[str, Any]:
        """Workflow анализа данных"""
        self.status = SystemStatus.LOADING_DATA
        
        # Загрузка данных
        data = self.data_manager.load_historical_data(symbol, period="2y")
        if data is None or data.empty:
            return {'success': False, 'error': 'Не удалось загрузить данные'}
        
        # Валидация данных
        validation_results = self.validation_engine.validate_dataset(data, symbol)
        
        # Визуализация данных
        technical_plot = self.viz_engine.forecast_viz.create_technical_analysis_plot(data)
        quality_plot = self.viz_engine.quality_viz.create_data_quality_report(data, {})
        
        return {
            'success': True,
            'symbol': symbol,
            'data_points': len(data),
            'validation_results': [r.__dict__ for r in validation_results],
            'plots': {
                'technical_analysis': technical_plot,
                'data_quality': quality_plot
            },
            'data_summary': {
                'period': f"{data.index.min().strftime('%Y-%m-%d')} to {data.index.max().strftime('%Y-%m-%d')}",
                'price_range': f"${data['Close'].min():.2f} - ${data['Close'].max():.2f}",
                'volume_avg': f"{data['Volume'].mean():.0f}"
            }
        }
    
    def _workflow_model_training(self, symbol: str, **kwargs) -> Dict[str, Any]:
        """Workflow обучения модели"""
        self.status = SystemStatus.LOADING_DATA
        
        # Загрузка данных
        data = self.data_manager.load_historical_data(symbol, period="2y")
        if data is None:
            return {'success': False, 'error': 'Не удалось загрузить данные'}
        
        # Проверка достаточности данных
        is_sufficient, issues = self.validation_engine.is_data_sufficient_for_training(data)
        if not is_sufficient:
            return {'success': False, 'error': 'Недостаточно данных', 'issues': issues}
        
        self.status = SystemStatus.TRAINING_MODEL
        
        # Обучение модели
        model_version, training_history = self.model_manager.train_model(
            symbol, data, 
            lookback_days=kwargs.get('lookback_days', 60),
            epochs=kwargs.get('epochs', 100)
        )
        
        # Визуализация процесса обучения
        training_plot = self.viz_engine.training_viz.create_training_history_plot(
            training_history.history
        )
        
        return {
            'success': True,
            'symbol': symbol,
            'model_version': model_version.version_id,
            'training_history': training_history.history,
            'training_plot': training_plot,
            'model_metadata': model_version.metadata
        }
    
    def _workflow_forecast_generation(self, symbol: str, **kwargs) -> Dict[str, Any]:
        """Workflow генерации прогноза"""
        days_forecast = kwargs.get('days_forecast', 5)
        confidence_level = kwargs.get('confidence_level', 0.95)
        
        self.status = SystemStatus.GENERATING_FORECAST
        
        # Загрузка данных для контекста
        data = self.data_manager.load_historical_data(symbol, period="1y")
        
        # Загрузка или обучение модели
        model_loaded = self.forecast_engine.load_model_for_forecasting(symbol)
        if not model_loaded:
            # Попытка обучить модель, если она не загружена
            training_result = self._workflow_model_training(symbol)
            if not training_result['success']:
                return training_result
        
        # Генерация прогноза
        forecast = self.forecast_engine.generate_forecast(
            symbol, days_forecast, confidence_level
        )
        
        if 'error' in forecast:
            return {'success': False, 'error': forecast['error']}
        
        # Валидация прогноза
        forecast_validation = self.validation_engine.forecast_validator.validate_forecast_quality(
            forecast, data
        )
        
        # Визуализация прогноза
        forecast_plot = self.viz_engine.forecast_viz.create_forecast_plot(data, forecast)
        
        # Создание дашборда производительности
        performance_plot = self.viz_engine.forecast_viz.create_performance_dashboard({
            'metrics': forecast.get('metrics', {})
        })
        
        return {
            'success': True,
            'symbol': symbol,
            'forecast': forecast,
            'validation': [r.__dict__ for r in forecast_validation],
            'plots': {
                'forecast': forecast_plot,
                'performance': performance_plot
            },
            'forecast_summary': {
                'period': f"{days_forecast} дней",
                'confidence': f"{confidence_level * 100}%",
                'trend': self.forecast_engine._analyze_forecast_trend({forecast['symbol']: forecast})
            }
        }
    
    def _workflow_full_analysis(self, symbol: str, **kwargs) -> Dict[str, Any]:
        """Полный анализ: данные + обучение + прогноз"""
        results = {}
        
        # Анализ данных
        data_analysis = self._workflow_data_analysis(symbol)
        results['data_analysis'] = data_analysis
        
        if not data_analysis['success']:
            return {'success': False, 'error': 'Ошибка анализа данных', 'details': data_analysis}
        
        # Обучение модели (если нужно)
        existing_models = self.model_manager.model_registry.get_company_models(symbol)
        if not existing_models:
            model_training = self._workflow_model_training(symbol)
            results['model_training'] = model_training
            if not model_training['success']:
                return {'success': False, 'error': 'Ошибка обучения модели', 'details': model_training}
        
        # Генерация прогноза
        forecast_generation = self._workflow_forecast_generation(symbol, **kwargs)
        results['forecast_generation'] = forecast_generation
        
        if not forecast_generation['success']:
            return {'success': False, 'error': 'Ошибка генерации прогноза', 'details': forecast_generation}
        
        return {
            'success': True,
            'symbol': symbol,
            'results': results,
            'summary': {
                'data_points': data_analysis['data_points'],
                'model_versions': len(existing_models),
                'forecast_days': kwargs.get('days_forecast', 5)
            }
        }
    
    def _workflow_model_validation(self, symbol: str, **kwargs) -> Dict[str, Any]:
        """Workflow валидации модели"""
        # Загрузка данных
        data = self.data_manager.load_historical_data(symbol, period="1y")
        
        # Получение метаданных модели
        latest_version, metadata = self.model_manager.model_registry.get_latest_model(symbol)
        if not latest_version:
            return {'success': False, 'error': 'Модель не найдена'}
        
        # Комплексная валидация
        validation_report = self.validation_engine.generate_validation_report(
            data, metadata, {}, symbol
        )
        
        return {
            'success': True,
            'symbol': symbol,
            'model_version': latest_version,
            'validation_report': validation_report,
            'health_status': 'healthy' if validation_report['overall_status'] == 'OK' else 'needs_attention'
        }
    
    # Обработчики событий
    def _on_data_loaded(self, event: SystemEvent):
        """Обработчик загрузки данных"""
        pass
    
    def _on_model_trained(self, event: SystemEvent):
        """Обработчик обучения модели"""
        pass
    
    def _on_forecast_generated(self, event: SystemEvent):
        """Обработчик генерации прогноза"""
        pass
    
    def _on_validation_completed(self, event: SystemEvent):
        """Обработчик завершения валидации"""
        pass
    
    def _on_export_completed(self, event: SystemEvent):
        """Обработчик завершения экспорта"""
        pass
    
    def _on_error_occurred(self, event: SystemEvent):
        """Обработчик ошибок"""
        self.status = SystemStatus.ERROR
    
    def get_system_status(self) -> Dict[str, Any]:
        """Получение статуса системы"""
        return {
            'status': self.status.value,
            'current_symbol': self.current_symbol,
            'active_workflow': self.active_workflow.value if self.active_workflow else None,
            'modules_health': {
                'data_manager': self._check_module_health_status(self.data_manager),
                'model_manager': self._check_module_health_status(self.model_manager),
                'forecast_engine': self._check_module_health_status(self.forecast_engine),
                'config_manager': self._check_module_health_status(self.config_manager)
            },
            'timestamp': datetime.now().isoformat()
        }
    
    def stop_current_workflow(self) -> bool:
        """Остановка текущего workflow"""
        if self.workflow_thread and self.workflow_thread.is_alive():
            self.stop_workflow.set()
            self.workflow_thread.join(timeout=5.0)
            self.status = SystemStatus.READY
            self.active_workflow = None
            return True
        return False
    
    def shutdown(self):
        """Корректное завершение работы системы"""
        self._log_system_event("system_shutdown", "Завершение работы системы")
        
        # Остановка текущих процессов
        self.stop_current_workflow()
        
        # Остановка мониторинга
        self.stop_workflow.set()
        
        self.status = SystemStatus.MAINTENANCE

# Тестовые примеры использования
if __name__ == "__main__":
    # Инициализация системы
    print("=== ИНИЦИАЛИЗАЦИЯ СИСТЕМЫ ===")
    system = SystemIntegrator()
    
    # Проверка статуса
    status = system.get_system_status()
    print(f"Статус системы: {status['status']}")
    print(f"Здоровье модулей: {status['modules_health']}")
    
    # Выполнение тестового workflow
    print("\n=== ВЫПОЛНЕНИЕ ТЕСТОВОГО WORKFLOW ===")
    result = system.execute_workflow(
        WorkflowType.DATA_ANALYSIS, 
        "AAPL"
    )
    
    print(f"Workflow запущен: {result['success']}")
    if 'workflow_id' in result:
        print(f"ID workflow: {result['workflow_id']}")
    
    # Мониторинг выполнения
    import time
    time.sleep(2)
    
    current_status = system.get_system_status()
    print(f"Текущий статус: {current_status['status']}")
    print(f"Активный workflow: {current_status['active_workflow']}")
    
    # Завершение работы
    print("\n=== ЗАВЕРШЕНИЕ РАБОТЫ ===")
    system.shutdown()
    print("Система завершила работу")