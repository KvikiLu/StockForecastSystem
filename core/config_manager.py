"""
МОДУЛЬ CONFIG_MANAGER.PY
Ответственный за: управление настройками, загрузку конфигураций, валидацию параметров,
                  сохранение пользовательских предпочтений, управление API ключами
"""

import json
import yaml
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from enum import Enum
import os
import logging
from cryptography.fernet import Fernet
import hashlib

class DataSourceType(Enum):
    """Типы источников данных"""
    YAHOO_FINANCE = "yahoo"
    ALPHA_VANTAGE = "alpha_vantage"
    IEX_CLOUD = "iex_cloud"
    BINANCE = "binance"

class ModelType(Enum):
    """Типы моделей машинного обучения"""
    LSTM = "lstm"
    GRU = "gru"
    CNN_LSTM = "cnn_lstm"
    TRANSFORMER = "transformer"
    ENSEMBLE = "ensemble"

@dataclass
class DataSourceConfig:
    """Конфигурация источника данных"""
    name: str
    type: DataSourceType
    api_key: str = ""
    base_url: str = ""
    rate_limit: int = 5  # запросов в минуту
    enabled: bool = True
    priority: int = 1

@dataclass
class ModelTrainingConfig:
    """Конфигурация обучения модели"""
    model_type: ModelType
    lookback_days: int = 60
    forecast_days: int = 1
    epochs: int = 100
    batch_size: int = 32
    validation_split: float = 0.2
    early_stopping_patience: int = 15
    learning_rate: float = 0.001
    dropout_rate: float = 0.2
    lstm_units: List[int] = None
    
    def __post_init__(self):
        if self.lstm_units is None:
            self.lstm_units = [100, 100]

@dataclass
class FeatureConfig:
    """Конфигурация признаков"""
    technical_indicators: List[str] = None
    fundamental_indicators: List[str] = None
    market_indicators: List[str] = None
    news_sentiment: bool = False
    rolling_windows: List[int] = None
    
    def __post_init__(self):
        if self.technical_indicators is None:
            self.technical_indicators = ['SMA_20', 'SMA_50', 'RSI', 'MACD', 'BB_Upper', 'BB_Lower']
        if self.rolling_windows is None:
            self.rolling_windows = [5, 10, 20]

@dataclass
class UISettings:
    """Настройки пользовательского интерфейса"""
    language: str = "ru"
    theme: str = "dark"
    chart_animation: bool = True
    auto_refresh: bool = False
    refresh_interval: int = 300  # секунды
    default_company: str = "AAPL"
    show_technical_indicators: bool = True
    show_confidence_intervals: bool = True

@dataclass
class APIConfig:
    """Конфигурация API"""
    timeout: int = 30
    retry_attempts: int = 3
    cache_enabled: bool = True
    cache_ttl: int = 300  # секунды
    parallel_requests: int = 5

class EncryptionManager:
    """Менеджер шифрования для чувствительных данных"""
    
    def __init__(self, config_dir: Path):
        self.config_dir = config_dir
        self.key_file = config_dir / "encryption.key"
        self._ensure_encryption_key()
    
    def _ensure_encryption_key(self):
        """Создание или загрузка ключа шифрования"""
        if not self.key_file.exists():
            # Генерация нового ключа
            key = Fernet.generate_key()
            with open(self.key_file, 'wb') as f:
                f.write(key)
            # Установка прав доступа только для владельца
            self.key_file.chmod(0o600)
        
        # Загрузка ключа
        with open(self.key_file, 'rb') as f:
            self.key = f.read()
        self.cipher = Fernet(self.key)
    
    def encrypt(self, data: str) -> str:
        """Шифрование данных"""
        return self.cipher.encrypt(data.encode()).decode()
    
    def decrypt(self, encrypted_data: str) -> str:
        """Дешифрование данных"""
        return self.cipher.decrypt(encrypted_data.encode()).decode()

class ConfigValidator:
    """Класс для валидации конфигураций"""
    
    @staticmethod
    def validate_training_config(config: ModelTrainingConfig) -> List[str]:
        """Валидация конфигурации обучения"""
        errors = []
        
        if config.lookback_days < 10:
            errors.append("lookback_days должен быть не менее 10")
        
        if config.forecast_days < 1 or config.forecast_days > 30:
            errors.append("forecast_days должен быть между 1 и 30")
        
        if config.epochs < 1:
            errors.append("epochs должен быть положительным числом")
        
        if config.batch_size < 1:
            errors.append("batch_size должен быть положительным числом")
        
        if config.validation_split <= 0 or config.validation_split >= 1:
            errors.append("validation_split должен быть между 0 и 1")
        
        if config.learning_rate <= 0:
            errors.append("learning_rate должен быть положительным числом")
        
        return errors
    
    @staticmethod
    def validate_data_source_config(config: DataSourceConfig) -> List[str]:
        """Валидация конфигурации источника данных"""
        errors = []
        
        if not config.name:
            errors.append("Имя источника данных обязательно")
        
        if config.rate_limit < 1:
            errors.append("rate_limit должен быть положительным числом")
        
        if config.priority < 1:
            errors.append("priority должен быть положительным числом")
        
        return errors

class ConfigManager:
    """Основной класс менеджера конфигурации"""
    
    def __init__(self, config_dir: str = "config"):
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(exist_ok=True)
        
        self.encryption_manager = EncryptionManager(self.config_dir)
        self.validator = ConfigValidator()
        
        # Файлы конфигурации
        self.files = {
            'data_sources': self.config_dir / "data_sources.yaml",
            'model_training': self.config_dir / "model_training.yaml",
            'features': self.config_dir / "features.yaml",
            'ui_settings': self.config_dir / "ui_settings.yaml",
            'api_config': self.config_dir / "api_config.yaml",
            'user_preferences': self.config_dir / "user_preferences.json"
        }
        
        # Загрузка конфигураций по умолчанию
        self._load_or_create_default_configs()
    
    def _load_or_create_default_configs(self):
        """Загрузка или создание конфигураций по умолчанию"""
        
        # Конфигурация источников данных
        if not self.files['data_sources'].exists():
            default_sources = [
                {
                    'name': 'Yahoo Finance',
                    'type': 'yahoo',
                    'api_key': '',
                    'base_url': 'https://query1.finance.yahoo.com/v8/finance/',
                    'rate_limit': 10,
                    'enabled': True,
                    'priority': 1
                },
                {
                    'name': 'Alpha Vantage',
                    'type': 'alpha_vantage',
                    'api_key': '',
                    'base_url': 'https://www.alphavantage.co/query',
                    'rate_limit': 5,
                    'enabled': False,
                    'priority': 2
                }
            ]
            self._save_yaml_config(self.files['data_sources'], default_sources)
        
        # Конфигурация обучения моделей
        if not self.files['model_training'].exists():
            default_training = {
                'model_type': 'lstm',
                'lookback_days': 60,
                'forecast_days': 1,
                'epochs': 100,
                'batch_size': 32,
                'validation_split': 0.2,
                'early_stopping_patience': 15,
                'learning_rate': 0.001,
                'dropout_rate': 0.2,
                'lstm_units': [100, 100]
            }
            self._save_yaml_config(self.files['model_training'], default_training)
        
        # Конфигурация признаков
        if not self.files['features'].exists():
            default_features = {
                'technical_indicators': ['SMA_20', 'SMA_50', 'RSI', 'MACD', 'BB_Upper', 'BB_Lower'],
                'fundamental_indicators': ['P/E', 'P/B', 'Dividend_Yield'],
                'market_indicators': ['VIX', 'SP500'],
                'news_sentiment': False,
                'rolling_windows': [5, 10, 20]
            }
            self._save_yaml_config(self.files['features'], default_features)
        
        # Настройки UI
        if not self.files['ui_settings'].exists():
            default_ui = {
                'language': 'ru',
                'theme': 'dark',
                'chart_animation': True,
                'auto_refresh': False,
                'refresh_interval': 300,
                'default_company': 'AAPL',
                'show_technical_indicators': True,
                'show_confidence_intervals': True
            }
            self._save_yaml_config(self.files['ui_settings'], default_ui)
        
        # Конфигурация API
        if not self.files['api_config'].exists():
            default_api = {
                'timeout': 30,
                'retry_attempts': 3,
                'cache_enabled': True,
                'cache_ttl': 300,
                'parallel_requests': 5
            }
            self._save_yaml_config(self.files['api_config'], default_api)
    
    def _save_yaml_config(self, filepath: Path, config: Dict):
        """Сохранение конфигурации в YAML файл"""
        with open(filepath, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True)
    
    def _load_yaml_config(self, filepath: Path) -> Dict:
        """Загрузка конфигурации из YAML файла"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        except Exception as e:
            logging.error(f"Ошибка загрузки конфигурации из {filepath}: {e}")
            return {}
    
    def get_data_sources_config(self) -> List[DataSourceConfig]:
        """Получение конфигурации источников данных"""
        config_data = self._load_yaml_config(self.files['data_sources'])
        sources = []
        
        for source_config in config_data:
            try:
                # Дешифрование API ключа если он зашифрован
                api_key = source_config.get('api_key', '')
                if api_key and api_key.startswith('encrypted:'):
                    api_key = self.encryption_manager.decrypt(api_key[10:])
                
                source = DataSourceConfig(
                    name=source_config['name'],
                    type=DataSourceType(source_config['type']),
                    api_key=api_key,
                    base_url=source_config.get('base_url', ''),
                    rate_limit=source_config.get('rate_limit', 5),
                    enabled=source_config.get('enabled', True),
                    priority=source_config.get('priority', 1)
                )
                sources.append(source)
            except Exception as e:
                logging.error(f"Ошибка загрузки конфигурации источника: {e}")
        
        return sources
    
    def get_model_training_config(self) -> ModelTrainingConfig:
        """Получение конфигурации обучения моделей"""
        config_data = self._load_yaml_config(self.files['model_training'])
        
        return ModelTrainingConfig(
            model_type=ModelType(config_data.get('model_type', 'lstm')),
            lookback_days=config_data.get('lookback_days', 60),
            forecast_days=config_data.get('forecast_days', 1),
            epochs=config_data.get('epochs', 100),
            batch_size=config_data.get('batch_size', 32),
            validation_split=config_data.get('validation_split', 0.2),
            early_stopping_patience=config_data.get('early_stopping_patience', 15),
            learning_rate=config_data.get('learning_rate', 0.001),
            dropout_rate=config_data.get('dropout_rate', 0.2),
            lstm_units=config_data.get('lstm_units', [100, 100])
        )
    
    def get_feature_config(self) -> FeatureConfig:
        """Получение конфигурации признаков"""
        config_data = self._load_yaml_config(self.files['features'])
        
        return FeatureConfig(
            technical_indicators=config_data.get('technical_indicators', []),
            fundamental_indicators=config_data.get('fundamental_indicators', []),
            market_indicators=config_data.get('market_indicators', []),
            news_sentiment=config_data.get('news_sentiment', False),
            rolling_windows=config_data.get('rolling_windows', [5, 10, 20])
        )
    
    def get_ui_settings(self) -> UISettings:
        """Получение настроек пользовательского интерфейса"""
        config_data = self._load_yaml_config(self.files['ui_settings'])
        
        return UISettings(
            language=config_data.get('language', 'ru'),
            theme=config_data.get('theme', 'dark'),
            chart_animation=config_data.get('chart_animation', True),
            auto_refresh=config_data.get('auto_refresh', False),
            refresh_interval=config_data.get('refresh_interval', 300),
            default_company=config_data.get('default_company', 'AAPL'),
            show_technical_indicators=config_data.get('show_technical_indicators', True),
            show_confidence_intervals=config_data.get('show_confidence_intervals', True)
        )
    
    def get_api_config(self) -> APIConfig:
        """Получение конфигурации API"""
        config_data = self._load_yaml_config(self.files['api_config'])
        
        return APIConfig(
            timeout=config_data.get('timeout', 30),
            retry_attempts=config_data.get('retry_attempts', 3),
            cache_enabled=config_data.get('cache_enabled', True),
            cache_ttl=config_data.get('cache_ttl', 300),
            parallel_requests=config_data.get('parallel_requests', 5)
        )
    
    def update_data_source_config(self, source_name: str, updates: Dict) -> bool:
        """Обновление конфигурации источника данных"""
        try:
            config_data = self._load_yaml_config(self.files['data_sources'])
            
            for source_config in config_data:
                if source_config['name'] == source_name:
                    # Шифрование API ключа если он предоставлен
                    if 'api_key' in updates and updates['api_key']:
                        encrypted_key = 'encrypted:' + self.encryption_manager.encrypt(updates['api_key'])
                        updates['api_key'] = encrypted_key
                    
                    source_config.update(updates)
                    break
            
            self._save_yaml_config(self.files['data_sources'], config_data)
            return True
            
        except Exception as e:
            logging.error(f"Ошибка обновления конфигурации источника: {e}")
            return False
    
    def update_ui_settings(self, updates: Dict) -> bool:
        """Обновление настроек пользовательского интерфейса"""
        try:
            current_settings = self.get_ui_settings()
            updated_settings = {**asdict(current_settings), **updates}
            self._save_yaml_config(self.files['ui_settings'], updated_settings)
            return True
        except Exception as e:
            logging.error(f"Ошибка обновления настроек UI: {e}")
            return False
    
    def update_model_training_config(self, updates: Dict) -> bool:
        """Обновление конфигурации обучения моделей"""
        try:
            current_config = self.get_model_training_config()
            updated_config = {**asdict(current_config), **updates}
            
            # Валидация обновленной конфигурации
            validation_errors = self.validator.validate_training_config(
                ModelTrainingConfig(**updated_config)
            )
            
            if validation_errors:
                logging.error(f"Ошибки валидации конфигурации: {validation_errors}")
                return False
            
            self._save_yaml_config(self.files['model_training'], updated_config)
            return True
            
        except Exception as e:
            logging.error(f"Ошибка обновления конфигурации обучения: {e}")
            return False
    
    def get_user_preferences(self) -> Dict:
        """Получение пользовательских предпочтений"""
        try:
            with open(self.files['user_preferences'], 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            return {}
        except Exception as e:
            logging.error(f"Ошибка загрузки пользовательских предпочтений: {e}")
            return {}
    
    def save_user_preferences(self, preferences: Dict) -> bool:
        """Сохранение пользовательских предпочтений"""
        try:
            with open(self.files['user_preferences'], 'w', encoding='utf-8') as f:
                json.dump(preferences, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            logging.error(f"Ошибка сохранения пользовательских предпочтений: {e}")
            return False
    
    def export_config(self, export_path: Path) -> bool:
        """Экспорт всей конфигурации"""
        try:
            export_data = {
                'data_sources': self._load_yaml_config(self.files['data_sources']),
                'model_training': self._load_yaml_config(self.files['model_training']),
                'features': self._load_yaml_config(self.files['features']),
                'ui_settings': self._load_yaml_config(self.files['ui_settings']),
                'api_config': self._load_yaml_config(self.files['api_config']),
                'user_preferences': self.get_user_preferences(),
                'export_timestamp': datetime.now().isoformat()
            }
            
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            return True
            
        except Exception as e:
            logging.error(f"Ошибка экспорта конфигурации: {e}")
            return False
    
    def import_config(self, import_path: Path) -> bool:
        """Импорт конфигурации"""
        try:
            with open(import_path, 'r', encoding='utf-8') as f:
                import_data = json.load(f)
            
            # Валидация импортируемых данных
            required_sections = ['data_sources', 'model_training', 'ui_settings']
            if not all(section in import_data for section in required_sections):
                raise ValueError("Некорректный формат файла конфигурации")
            
            # Сохранение импортируемых конфигураций
            self._save_yaml_config(self.files['data_sources'], import_data['data_sources'])
            self._save_yaml_config(self.files['model_training'], import_data['model_training'])
            self._save_yaml_config(self.files['ui_settings'], import_data['ui_settings'])
            
            if 'features' in import_data:
                self._save_yaml_config(self.files['features'], import_data['features'])
            
            if 'api_config' in import_data:
                self._save_yaml_config(self.files['api_config'], import_data['api_config'])
            
            if 'user_preferences' in import_data:
                self.save_user_preferences(import_data['user_preferences'])
            
            return True
            
        except Exception as e:
            logging.error(f"Ошибка импорта конфигурации: {e}")
            return False
    
    def reset_to_defaults(self) -> bool:
        """Сброс конфигурации к значениям по умолчанию"""
        try:
            # Удаление существующих конфигурационных файлов
            for filepath in self.files.values():
                if filepath.exists():
                    filepath.unlink()
            
            # Пересоздание конфигураций по умолчанию
            self._load_or_create_default_configs()
            return True
            
        except Exception as e:
            logging.error(f"Ошибка сброса конфигурации: {e}")
            return False

# Тестовые примеры использования
if __name__ == "__main__":
    # Создание менеджера конфигурации
    config_manager = ConfigManager()
    
    # Получение конфигураций
    data_sources = config_manager.get_data_sources_config()
    training_config = config_manager.get_model_training_config()
    ui_settings = config_manager.get_ui_settings()
    api_config = config_manager.get_api_config()
    
    print("=== КОНФИГУРАЦИЯ СИСТЕМЫ ===")
    print(f"Активные источники данных: {len([s for s in data_sources if s.enabled])}")
    print(f"Тип модели: {training_config.model_type.value}")
    print(f"Язык интерфейса: {ui_settings.language}")
    print(f"Тема: {ui_settings.theme}")
    
    # Обновление настроек
    success = config_manager.update_ui_settings({'language': 'en', 'theme': 'dark'})
    print(f"Обновление настроек UI: {'Успешно' if success else 'Ошибка'}")
    
    # Экспорт конфигурации
    export_success = config_manager.export_config(Path("config_export.json"))
    print(f"Экспорт конфигурации: {'Успешно' if export_success else 'Ошибка'}")