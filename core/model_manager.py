"""
МОДУЛЬ MODEL_MANAGER.PY
Улучшенная версия с автоматическим подбором признаков, проверкой данных и очисткой моделей
"""

import tensorflow as tf
import numpy as np
import pandas as pd
import json
import pickle
import os
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.feature_selection import SelectKBest, f_regression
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
            'selected_features': [],
            'hyperparameters': {},
            'performance_metrics': {},
            'data_statistics': {},
            'feature_importance': {}
        }
    
    def save_model(self, model, scaler, feature_config, training_history, feature_importance=None):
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
                'model_size': self._get_file_size(f"{self.base_path}/model_weights.h5"),
                'feature_importance': feature_importance or {}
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
    """Реестр всех моделей с функцией очистки"""
    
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
    
    def cleanup_old_models(self, symbol, keep_count=5, max_age_days=30):
        """Очистка старых моделей"""
        try:
            models = self.get_company_models(symbol)
            if len(models) <= keep_count:
                return 0
            
            # Сортируем модели по дате создания
            sorted_models = sorted(models.items(), 
                                 key=lambda x: x[1].get('created_date', ''), 
                                 reverse=True)
            
            deleted_count = 0
            current_time = datetime.now()
            
            for i, (version_id, metadata) in enumerate(sorted_models):
                # Удаляем модели старше max_age_days дней
                created_date_str = metadata.get('created_date', '')
                if created_date_str:
                    try:
                        created_date = datetime.fromisoformat(created_date_str.replace('Z', '+00:00'))
                        age_days = (current_time - created_date).days
                        
                        if age_days > max_age_days:
                            self._delete_model_files(symbol, version_id)
                            deleted_count += 1
                            continue
                    except:
                        pass
                
                # Удаляем модели сверх keep_count
                if i >= keep_count:
                    self._delete_model_files(symbol, version_id)
                    deleted_count += 1
            
            # Обновляем реестр после удаления
            if deleted_count > 0:
                self._update_registry_after_cleanup(symbol)
            
            logging.info(f"Удалено {deleted_count} старых моделей для {symbol}")
            return deleted_count
            
        except Exception as e:
            logging.error(f"Ошибка очистки моделей: {e}")
            return 0
    
    def _delete_model_files(self, symbol, version_id):
        """Удаление файлов модели"""
        try:
            model_path = f"models/{symbol}/{version_id}"
            if os.path.exists(model_path):
                shutil.rmtree(model_path)
                logging.info(f"Удалена модель: {symbol}/{version_id}")
        except Exception as e:
            logging.error(f"Ошибка удаления файлов модели: {e}")
    
    def _update_registry_after_cleanup(self, symbol):
        """Обновление реестра после очистки"""
        try:
            registry = self._load_registry()
            if symbol in registry['companies']:
                # Оставляем только существующие модели
                existing_models = {}
                for version_id in registry['companies'][symbol]:
                    model_path = f"models/{symbol}/{version_id}"
                    if os.path.exists(model_path):
                        existing_models[version_id] = registry['companies'][symbol][version_id]
                
                registry['companies'][symbol] = existing_models
                self._save_registry(registry)
        except Exception as e:
            logging.error(f"Ошибка обновления реестра: {e}")
    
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
    """Класс для обучения моделей с улучшенным подбором признаков и проверкой данных"""
    
    def __init__(self):
        self.model_registry = ModelRegistry()
        self.training_config = None
        logging.info("ModelTrainer инициализирован")
    
    def set_training_config(self, training_config):
        """Установка конфигурации обучения"""
        self.training_config = training_config
        logging.info("Конфигурация обучения установлена")
    
    def validate_training_data(self, data):
        """Проверка качества данных перед обучением"""
        issues = []
        
        # Проверка на NaN значения
        nan_count = data.isnull().sum().sum()
        if nan_count > 0:
            issues.append(f"Обнаружено {nan_count} NaN значений")
        
        # Проверка на бесконечные значения
        inf_count = np.isinf(data.select_dtypes(include=[np.number])).sum().sum()
        if inf_count > 0:
            issues.append(f"Обнаружено {inf_count} бесконечных значений")
        
        # Проверка на отрицательные цены
        price_columns = ['Open', 'High', 'Low', 'Close']
        for col in price_columns:
            if col in data.columns:
                negative_prices = (data[col] <= 0).sum()
                if negative_prices > 0:
                    issues.append(f"Обнаружено {negative_prices} отрицательных цен в {col}")
        
        # Проверка на аномальные объемы
        if 'Volume' in data.columns:
            zero_volumes = (data['Volume'] <= 0).sum()
            if zero_volumes > 0:
                issues.append(f"Обнаружено {zero_volumes} нулевых или отрицательных объемов")
        
        # Проверка на выбросы в ценах
        if 'Close' in data.columns:
            Q1 = data['Close'].quantile(0.25)
            Q3 = data['Close'].quantile(0.75)
            IQR = Q3 - Q1
            outliers = ((data['Close'] < (Q1 - 1.5 * IQR)) | (data['Close'] > (Q3 + 1.5 * IQR))).sum()
            if outliers > len(data) * 0.05:  # Более 5% выбросов
                issues.append(f"Обнаружено {outliers} выбросов в ценах ({outliers/len(data)*100:.1f}%)")
        
        return len(issues) == 0, issues
    
    def select_best_features(self, data, target_column='Close', k=8):
        """Автоматический подбор лучших признаков"""
        try:
            # Доступные признаки (исключая целевую переменную)
            feature_candidates = [
                'Open', 'High', 'Low', 'Volume', 
                'SMA_20', 'SMA_50', 'RSI', 'MACD', 
                'BB_Upper', 'BB_Lower', 'Volume_SMA'
            ]
            
            # Исключаем целевую переменную из кандидатов для feature selection
            available_features = [f for f in feature_candidates if f in data.columns and f != target_column]
            
            if len(available_features) < 2:
                logging.warning("Недостаточно признаков для отбора")
                return available_features, {}
            
            # Подготовка данных для feature selection
            X = data[available_features].fillna(method='ffill').fillna(method='bfill')
            y = data[target_column]
            
            # Удаляем строки с NaN в целевой переменной
            valid_mask = ~y.isnull()
            X = X[valid_mask]
            y = y[valid_mask]
            
            if len(X) < 10:
                logging.warning("Недостаточно данных для отбора признаков")
                return available_features, {}
            
            # Применяем SelectKBest для отбора признаков
            selector = SelectKBest(score_func=f_regression, k=min(k, len(available_features)))
            selector.fit(X, y)
            
            # Получаем оценки важности признаков
            feature_scores = dict(zip(available_features, selector.scores_))
            
            # Выбираем лучшие признаки
            selected_features = [available_features[i] for i in selector.get_support(indices=True)]
            
            logging.info(f"Отобрано {len(selected_features)} лучших признаков из {len(available_features)}")
            logging.info(f"Важность признаков: {feature_scores}")
            
            return selected_features, feature_scores
            
        except Exception as e:
            logging.error(f"Ошибка отбора признаков: {e}")
            # Возвращаем все доступные признаки в случае ошибки
            available_features = [f for f in feature_candidates if f in data.columns and f != target_column]
            return available_features, {}
    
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
    
    def prepare_training_data(self, data, lookback_days=60, use_feature_selection=True):
        """Подготовка данных для обучения с автоматическим подбором признаков"""
        
        # Проверка качества данных
        is_valid, issues = self.validate_training_data(data)
        if not is_valid:
            logging.warning(f"Проблемы с данными: {issues}")
        
        # Автоматический подбор признаков
        if use_feature_selection:
            selected_features, feature_importance = self.select_best_features(data)
        else:
            # Используем все доступные признаки
            feature_columns = ['Open', 'High', 'Low', 'Close', 'Volume', 
                             'SMA_20', 'SMA_50', 'RSI', 'Volume_SMA']
            selected_features = [col for col in feature_columns if col in data.columns]
            feature_importance = {}
        
        # ВАЖНО: добавляем 'Close' обратно в признаки, так как он нужен для обучения
        if 'Close' not in selected_features:
            selected_features.append('Close')
        
        logging.info(f"Используемые признаки: {selected_features}")
        
        feature_data = data[selected_features].values
        
        # Масштабирование
        scaler = MinMaxScaler()
        scaled_data = scaler.fit_transform(feature_data)
        
        # Создание последовательностей
        X, y = [], []
        for i in range(lookback_days, len(scaled_data)):
            X.append(scaled_data[i-lookback_days:i])
            # Прогнозируем цену закрытия
            close_idx = selected_features.index('Close')
            y.append(scaled_data[i, close_idx])
        
        X, y = np.array(X), np.array(y)
        
        # Разделение на train/validation
        split_idx = int(len(X) * 0.8)
        X_train, X_val = X[:split_idx], X[split_idx:]
        y_train, y_val = y[:split_idx], y[split_idx:]
        
        feature_config = {
            'columns': selected_features,
            'lookback_days': lookback_days,
            'scaler_params': {
                'data_min': scaler.data_min_.tolist(),
                'data_max': scaler.data_max_.tolist()
            },
            'feature_importance': feature_importance
        }
        
        return X_train, X_val, y_train, y_val, scaler, feature_config, feature_importance
    
    def train_model(self, symbol, data, lookback_days=60, epochs=50, use_feature_selection=True):
        """Обучение новой модели с улучшенной подготовкой данных"""
        try:
            # Использование конфигурации если установлена
            if self.training_config:
                lookback_days = self.training_config.get('lookback_days', lookback_days)
                epochs = self.training_config.get('epochs', epochs)
            
            # Очистка старых моделей перед обучением
            self.model_registry.cleanup_old_models(symbol)
            
            # Подготовка данных с автоматическим подбором признаков
            X_train, X_val, y_train, y_val, scaler, feature_config, feature_importance = \
                self.prepare_training_data(data, lookback_days, use_feature_selection)
            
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
            success = model_version.save_model(model, scaler, feature_config, history, feature_importance)
            if not success:
                return None, "Ошибка сохранения модели"
            
            # Регистрация в реестре
            self.model_registry.register_model(symbol, version_id, model_version.metadata)
            
            logging.info(f"Модель {version_id} для {symbol} успешно обучена")
            return model_version, history
            
        except Exception as e:
            logging.error(f"Ошибка обучения модели: {e}")
            return None, str(e)

# Тестовые примеры использования
if __name__ == "__main__":
    trainer = ModelTrainer()
    
    # Тест проверки данных
    test_data = pd.DataFrame({
        'Open': [100, 101, 102, np.nan, 104],
        'High': [105, 106, 107, 108, 109],
        'Low': [95, 96, 97, 98, 99],
        'Close': [102, 103, 104, 105, 106],
        'Volume': [1000000, 2000000, 3000000, 4000000, 5000000],
        'SMA_20': [101, 102, 103, 104, 105],
        'RSI': [50, 55, 60, 65, 70]
    })
    
    is_valid, issues = trainer.validate_training_data(test_data)
    print(f"Данные валидны: {is_valid}")
    if not is_valid:
        print("Проблемы:", issues)
    
    # Тест отбора признаков
    selected_features, importance = trainer.select_best_features(test_data.fillna(100))
    print(f"Выбранные признаки: {selected_features}")
    print(f"Важность: {importance}")
    
    print("✅ ModelManager улучшен и готов к работе!")