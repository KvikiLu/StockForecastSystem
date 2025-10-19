"""
МОДУЛЬ MODEL_MANAGER.PY
Исправленная версия без синтаксических ошибок
"""

import tensorflow as tf
import numpy as np
import pandas as pd
import json
import pickle
import os
from datetime import datetime
from pathlib import Path
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error
import logging

class ModelVersion:
    """Класс для управления версией модели"""
    
    def __init__(self, symbol, version_id):
        self.symbol = symbol
        self.version_id = version_id
        self.base_path = f"models/{symbol}/{version_id}"
        Path(self.base_path).mkdir(parents=True, exist_ok=True)
        
        self.metadata = {
            'symbol': symbol,
            'version_id': version_id,
            'created_date': datetime.now().isoformat(),
            'model_architecture': '',
            'training_period': '',
            'feature_set': [],
            'hyperparameters': {},
            'performance_metrics': {},
            'data_statistics': {}
        }
    
    def save_model(self, model, scaler, feature_config, training_history):
        """Сохранение полной версии модели"""
        try:
            # Сохранение весов Keras модели
            model.save(f"{self.base_path}/model_weights.h5")
            
            # Сохранение scaler
            with open(f"{self.base_path}/scaler.pkl", 'wb') as f:
                pickle.dump(scaler, f)
            
            # Сохранение конфигурации признаков
            with open(f"{self.base_path}/feature_config.json", 'w') as f:
                json.dump(feature_config, f, indent=2)
            
            # Обновление метаданных
            self.metadata.update({
                'model_architecture': model.to_json(),
                'last_updated': datetime.now().isoformat(),
                'training_history': training_history.history,
                'model_size': self._get_file_size(f"{self.base_path}/model_weights.h5")
            })
            
            self._save_metadata()
            return True
        except Exception as e:
            logging.error(f"Ошибка сохранения модели: {e}")
            return False
    
    def load_model(self):
        """Загрузка модели из файлов"""
        try:
            # Загрузка модели Keras
            model = tf.keras.models.load_model(f"{self.base_path}/model_weights.h5")
            
            # Загрузка scaler
            with open(f"{self.base_path}/scaler.pkl", 'rb') as f:
                scaler = pickle.load(f)
            
            # Загрузка конфигурации
            with open(f"{self.base_path}/feature_config.json", 'r') as f:
                feature_config = json.load(f)
            
            # Загрузка метаданных
            self._load_metadata()
            
            return model, scaler, feature_config, self.metadata
            
        except Exception as e:
            logging.error(f"Ошибка загрузки модели: {e}")
            return None, None, None, None
    
    def _save_metadata(self):
        """Сохранение метаданных модели"""
        try:
            with open(f"{self.base_path}/metadata.json", 'w') as f:
                json.dump(self.metadata, f, indent=2, default=str)
        except Exception as e:
            logging.error(f"Ошибка сохранения метаданных: {e}")
    
    def _load_metadata(self):
        """Загрузка метаданных модели"""
        try:
            with open(f"{self.base_path}/metadata.json", 'r') as f:
                self.metadata = json.load(f)
        except:
            self.metadata = {}
    
    def _get_file_size(self, filepath):
        """Получение размера файла в МБ"""
        try:
            return os.path.getsize(filepath) / (1024 * 1024)
        except:
            return 0

class ModelRegistry:
    """Реестр всех моделей"""
    
    def __init__(self):
        self.registry_path = "models/model_registry.json"
        self._init_registry()
    
    def _init_registry(self):
        """Инициализация реестра моделей"""
        if not os.path.exists(self.registry_path):
            registry = {
                'companies': {},
                'last_updated': datetime.now().isoformat()
            }
            self._save_registry(registry)
    
    def register_model(self, symbol, version_id, metadata):
        """Регистрация новой модели в реестре"""
        registry = self._load_registry()
        
        if symbol not in registry['companies']:
            registry['companies'][symbol] = {}
        
        registry['companies'][symbol][version_id] = metadata
        registry['last_updated'] = datetime.now().isoformat()
        
        self._save_registry(registry)
    
    def get_company_models(self, symbol):
        """Получение всех моделей для компании"""
        registry = self._load_registry()
        return registry['companies'].get(symbol, {})
    
    def get_latest_model(self, symbol):
        """Получение последней версии модели для компании"""
        models = self.get_company_models(symbol)
        if not models:
            return None, None
        
        # Находим модель с самой поздней датой создания
        latest_version = max(models.keys(), 
                           key=lambda x: models[x].get('created_date', ''))
        return latest_version, models[latest_version]
    
    def _load_registry(self):
        """Загрузка реестра"""
        try:
            with open(self.registry_path, 'r') as f:
                return json.load(f)
        except:
            return {'companies': {}}
    
    def _save_registry(self, registry):
        """Сохранение реестра"""
        with open(self.registry_path, 'w') as f:
            json.dump(registry, f, indent=2, default=str)

class ModelTrainer:
    """Класс для обучения моделей"""
    
    def __init__(self):
        self.model_registry = ModelRegistry()
        self.training_config = None
        logging.info("ModelTrainer инициализирован")
    
    def set_training_config(self, training_config):
        """Установка конфигурации обучения"""
        self.training_config = training_config
        logging.info("Конфигурация обучения установлена")
    
    def create_model_architecture(self, input_shape):
        """Создание архитектуры LSTM модели"""
        try:
            model = tf.keras.Sequential([
                tf.keras.layers.LSTM(100, return_sequences=True, input_shape=input_shape),
                tf.keras.layers.Dropout(0.2),
                tf.keras.layers.LSTM(100, return_sequences=False),
                tf.keras.layers.Dropout(0.2),
                tf.keras.layers.Dense(50, activation='relu'),
                tf.keras.layers.Dropout(0.3),
                tf.keras.layers.Dense(1)
            ])
            
            model.compile(
                optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
                loss='mse',
                metrics=['mae']
            )
            
            return model
        except Exception as e:
            logging.error(f"Ошибка создания модели: {e}")
            return None
    
    def prepare_training_data(self, data, lookback_days=60):
        """Подготовка данных для обучения"""
        
        # Выбор признаков
        feature_columns = ['Open', 'High', 'Low', 'Close', 'Volume', 
                          'SMA_20', 'SMA_50', 'RSI', 'Volume_SMA']
        
        # Используем только существующие колонки
        available_columns = [col for col in feature_columns if col in data.columns]
        feature_data = data[available_columns].values
        
        # Масштабирование
        scaler = MinMaxScaler()
        scaled_data = scaler.fit_transform(feature_data)
        
        # Создание последовательностей
        X, y = [], []
        for i in range(lookback_days, len(scaled_data)):
            X.append(scaled_data[i-lookback_days:i])
            # Прогнозируем цену закрытия
            close_idx = available_columns.index('Close')
            y.append(scaled_data[i, close_idx])
        
        X, y = np.array(X), np.array(y)
        
        # Разделение на train/validation
        split_idx = int(len(X) * 0.8)
        X_train, X_val = X[:split_idx], X[split_idx:]
        y_train, y_val = y[:split_idx], y[split_idx:]
        
        feature_config = {
            'columns': available_columns,
            'lookback_days': lookback_days,
            'scaler_params': {
                'data_min': scaler.data_min_.tolist(),
                'data_max': scaler.data_max_.tolist()
            }
        }
        
        return X_train, X_val, y_train, y_val, scaler, feature_config
    
    def train_model(self, symbol, data, lookback_days=60, epochs=50):
        """Обучение новой модели"""
        try:
            # Использование конфигурации если установлена
            if self.training_config:
                lookback_days = self.training_config.get('lookback_days', lookback_days)
                epochs = self.training_config.get('epochs', epochs)
            
            # Подготовка данных
            X_train, X_val, y_train, y_val, scaler, feature_config = \
                self.prepare_training_data(data, lookback_days)
            
            # Создание модели
            model = self.create_model_architecture((X_train.shape[1], X_train.shape[2]))
            if model is None:
                return None, "Не удалось создать модель"
            
            # Callbacks
            callbacks = [
                tf.keras.callbacks.EarlyStopping(
                    monitor='val_loss', patience=10, restore_best_weights=True
                )
            ]
            
            # Обучение
            history = model.fit(
                X_train, y_train,
                validation_data=(X_val, y_val),
                epochs=epochs,
                batch_size=32,
                callbacks=callbacks,
                verbose=1,
                shuffle=False
            )
            
            # Создание версии модели
            version_id = f"v{len(self.model_registry.get_company_models(symbol)) + 1}_{datetime.now().strftime('%Y%m%d_%H%M')}"
            model_version = ModelVersion(symbol, version_id)
            
            # Сохранение модели
            success = model_version.save_model(model, scaler, feature_config, history)
            if not success:
                return None, "Ошибка сохранения модели"
            
            # Регистрация в реестре
            self.model_registry.register_model(symbol, version_id, model_version.metadata)
            
            return model_version, history
            
        except Exception as e:
            logging.error(f"Ошибка обучения модели: {e}")
            return None, str(e)

# Тестовые примеры использования
if __name__ == "__main__":
    trainer = ModelTrainer()
    print("✅ ModelManager загружен успешно!")