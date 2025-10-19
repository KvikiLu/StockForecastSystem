"""
МОДУЛЬ FORECAST_ENGINE.PY
Ответственный за: выполнение прогнозов, расчет доверительных интервалов,
                  управление пайплайном предсказаний, анализ результатов
"""

import numpy as np
import pandas as pd
import tensorflow as tf
from datetime import datetime, timedelta
import warnings
from scipy import stats
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, List, Tuple, Optional
import logging

# Исправленные импорты для интеграции
from data_manager import DataManager
from model_manager import ModelTrainer, ModelVersion

warnings.filterwarnings('ignore')

class ForecastPipeline:
    """Класс для управления пайплайном прогнозирования"""
    
    def __init__(self, data_manager: DataManager, model_manager: ModelTrainer):
        self.data_manager = data_manager
        self.model_manager = model_manager
        self.active_models = {}
        self.forecast_cache = {}
        
    def load_model_for_forecasting(self, symbol: str, version_id: str = None) -> bool:
        """Загрузка модели для прогнозирования"""
        try:
            if version_id is None:
                # Загрузка последней версии
                version_id, metadata = self.model_manager.model_registry.get_latest_model(symbol)
                if version_id is None:
                    logging.warning(f"Модель для {symbol} не найдена в реестре")
                    return False
            
            model_version = ModelVersion(symbol, version_id)
            model, scaler, feature_config, metadata = model_version.load_model()
            
            if model is None:
                logging.error(f"Не удалось загрузить модель {version_id} для {symbol}")
                return False
            
            self.active_models[symbol] = {
                'model': model,
                'scaler': scaler,
                'feature_config': feature_config,
                'metadata': metadata,
                'version_id': version_id
            }
            
            logging.info(f"Модель {version_id} для {symbol} успешно загружена")
            return True
            
        except Exception as e:
            logging.error(f"Ошибка загрузки модели для {symbol}: {e}")
            return False
    
    def generate_forecast(self, symbol: str, days_ahead: int = 5, 
                         confidence_level: float = 0.95) -> Dict:
        """Генерация прогноза на указанное количество дней вперед"""
        
        if symbol not in self.active_models:
            if not self.load_model_for_forecasting(symbol):
                return {'error': f'Модель для {symbol} не загружена'}
        
        model_data = self.active_models[symbol]
        model = model_data['model']
        scaler = model_data['scaler']
        feature_config = model_data['feature_config']
        
        # Загрузка последних данных
        lookback_days = feature_config['lookback_days']
        historical_data = self.data_manager.load_historical_data(
            symbol, period=f"{lookback_days + 30}d"
        )
        
        if historical_data is None or len(historical_data) < lookback_days:
            return {'error': 'Недостаточно данных для прогноза'}
        
        # Подготовка последовательности для прогноза
        feature_columns = feature_config['columns']
        latest_data = historical_data[feature_columns].tail(lookback_days)
        scaled_sequence = scaler.transform(latest_data)
        
        # Генерация прогноза
        forecasts = []
        confidence_intervals = []
        current_sequence = scaled_sequence.copy()
        
        for day in range(days_ahead):
            # Прогноз на следующий день
            prediction = model.predict(
                current_sequence.reshape(1, lookback_days, -1), 
                verbose=0
            )[0, 0]
            
            # Расчет доверительного интервала (упрощенный)
            confidence = self._calculate_confidence_interval(
                prediction, confidence_level, model_data
            )
            
            forecasts.append(prediction)
            confidence_intervals.append(confidence)
            
            # Обновление последовательности для следующего прогноза
            new_row = current_sequence[-1].copy()
            close_idx = feature_columns.index('Close')
            new_row[close_idx] = prediction
            
            current_sequence = np.vstack([current_sequence[1:], new_row])
        
        # Обратное преобразование прогнозов
        forecasts_actual = self._inverse_transform_predictions(
            forecasts, scaler, feature_columns
        )
        
        confidence_intervals_actual = self._inverse_transform_confidence(
            confidence_intervals, scaler, feature_columns
        )
        
        # Формирование дат прогноза
        last_date = historical_data.index[-1]
        forecast_dates = [last_date + timedelta(days=i+1) for i in range(days_ahead)]
        
        # Расчет метрик производительности (упрощенно)
        metrics = self._calculate_forecast_metrics(model_data)
        
        # Сохранение в кэш
        forecast_id = f"{symbol}_{datetime.now().strftime('%Y%m%d_%H%M')}"
        self.forecast_cache[forecast_id] = {
            'symbol': symbol,
            'forecast_dates': forecast_dates,
            'predictions': forecasts_actual,
            'confidence_intervals': confidence_intervals_actual,
            'confidence_level': confidence_level,
            'model_version': model_data['version_id'],
            'generated_at': datetime.now(),
            'metrics': metrics
        }
        
        return self.forecast_cache[forecast_id]
    
    def _calculate_confidence_interval(self, prediction: float, 
                                     confidence_level: float,
                                     model_data: Dict) -> Tuple[float, float]:
        """Расчет доверительного интервала для прогноза"""
        # Упрощенная реализация - в реальности нужен более сложный подход
        # например, bootstrap или Bayesian methods
        
        historical_accuracy = model_data['metadata'].get('performance_metrics', {})
        mape = historical_accuracy.get('mape', 5.0)  # По умолчанию 5% ошибка
        
        # Преобразование MAPE в стандартное отклонение
        std_dev = prediction * (mape / 100)
        
        # Z-score для доверительного уровня
        if confidence_level == 0.95:
            z_score = 1.96
        elif confidence_level == 0.90:
            z_score = 1.645
        else:
            z_score = 2.576  # 0.99
            
        margin_of_error = z_score * std_dev
        
        return (prediction - margin_of_error, prediction + margin_of_error)
    
    def _inverse_transform_predictions(self, predictions: List[float],
                                     scaler, feature_columns: List[str]) -> List[float]:
        """Обратное преобразование прогнозов к оригинальной шкале"""
        close_idx = feature_columns.index('Close')
        
        actual_predictions = []
        for pred in predictions:
            dummy_array = np.zeros((1, len(feature_columns)))
            dummy_array[0, close_idx] = pred
            actual_pred = scaler.inverse_transform(dummy_array)[0, close_idx]
            actual_predictions.append(actual_pred)
            
        return actual_predictions
    
    def _inverse_transform_confidence(self, confidence_intervals: List[Tuple],
                                    scaler, feature_columns: List[str]) -> List[Tuple]:
        """Обратное преобразование доверительных интервалов"""
        close_idx = feature_columns.index('Close')
        
        actual_intervals = []
        for lower, upper in confidence_intervals:
            # Нижняя граница
            dummy_lower = np.zeros((1, len(feature_columns)))
            dummy_lower[0, close_idx] = lower
            actual_lower = scaler.inverse_transform(dummy_lower)[0, close_idx]
            
            # Верхняя граница
            dummy_upper = np.zeros((1, len(feature_columns)))
            dummy_upper[0, close_idx] = upper
            actual_upper = scaler.inverse_transform(dummy_upper)[0, close_idx]
            
            actual_intervals.append((actual_lower, actual_upper))
            
        return actual_intervals
    
    def _calculate_forecast_metrics(self, model_data: Dict) -> Dict:
        """Расчет метрик производительности модели"""
        metrics = model_data['metadata'].get('performance_metrics', {})
        
        # Добавление временных метрик
        metrics.update({
            'last_updated': datetime.now().isoformat(),
            'model_age_days': self._get_model_age_days(model_data['metadata'])
        })
        
        return metrics
    
    def _get_model_age_days(self, metadata: Dict) -> int:
        """Получение возраста модели в днях"""
        try:
            created_date_str = metadata.get('created_date', '')
            if created_date_str:
                created_date = datetime.fromisoformat(created_date_str.replace('Z', '+00:00'))
                return (datetime.now() - created_date).days
        except:
            pass
        return 0
    
    def evaluate_forecast_accuracy(self, symbol: str, days_back: int = 30) -> Dict:
        """Оценка точности прогнозов на исторических данных"""
        
        if symbol not in self.active_models:
            return {'error': f'Модель для {symbol} не загружена'}
        
        # Загрузка исторических данных
        historical_data = self.data_manager.load_historical_data(
            symbol, period=f"{days_back + 100}d"
        )
        
        if historical_data is None:
            return {'error': 'Недостаточно исторических данных'}
        
        evaluation_results = {
            'symbol': symbol,
            'evaluation_period': days_back,
            'predictions': [],
            'actual_values': [],
            'errors': [],
            'metrics': {}
        }
        
        # Прогнозирование для каждого дня в прошлом
        for i in range(days_back, 0, -1):
            test_data = historical_data[:-i]
            actual_value = historical_data['Close'].iloc[-i]
            
            # Генерация прогноза на 1 день вперед
            forecast_result = self._historical_forecast(test_data, symbol, days_ahead=1)
            
            if forecast_result and 'predictions' in forecast_result:
                predicted_value = forecast_result['predictions'][0]
                
                evaluation_results['predictions'].append(predicted_value)
                evaluation_results['actual_values'].append(actual_value)
                evaluation_results['errors'].append(actual_value - predicted_value)
        
        # Расчет метрик
        if evaluation_results['predictions']:
            actuals = np.array(evaluation_results['actual_values'])
            predictions = np.array(evaluation_results['predictions'])
            errors = np.array(evaluation_results['errors'])
            
            evaluation_results['metrics'] = {
                'mae': np.mean(np.abs(errors)),
                'mse': np.mean(errors ** 2),
                'rmse': np.sqrt(np.mean(errors ** 2)),
                'mape': np.mean(np.abs(errors / actuals)) * 100,
                'direction_accuracy': self._calculate_direction_accuracy(
                    actuals, predictions
                )
            }
        
        return evaluation_results
    
    def _historical_forecast(self, historical_data: pd.DataFrame,
                           symbol: str, days_ahead: int = 1) -> Optional[Dict]:
        """Вспомогательный метод для исторического прогнозирования"""
        try:
            model_data = self.active_models[symbol]
            model = model_data['model']
            scaler = model_data['scaler']
            feature_config = model_data['feature_config']
            
            feature_columns = feature_config['columns']
            lookback_days = feature_config['lookback_days']
            
            if len(historical_data) < lookback_days:
                return None
            
            latest_data = historical_data[feature_columns].tail(lookback_days)
            scaled_sequence = scaler.transform(latest_data)
            
            # Прогноз
            prediction = model.predict(
                scaled_sequence.reshape(1, lookback_days, -1), 
                verbose=0
            )[0, 0]
            
            # Обратное преобразование
            close_idx = feature_columns.index('Close')
            dummy_array = np.zeros((1, len(feature_columns)))
            dummy_array[0, close_idx] = prediction
            actual_prediction = scaler.inverse_transform(dummy_array)[0, close_idx]
            
            return {'predictions': [actual_prediction]}
            
        except Exception as e:
            logging.error(f"Ошибка исторического прогноза: {e}")
            return None
    
    def _calculate_direction_accuracy(self, actuals: np.ndarray, 
                                    predictions: np.ndarray) -> float:
        """Расчет точности направления движения цены"""
        if len(actuals) < 2:
            return 0.0
        
        actual_directions = np.diff(actuals) > 0
        predicted_directions = np.diff(predictions) > 0
        
        correct_directions = (actual_directions == predicted_directions)
        return np.mean(correct_directions) * 100
    
    def get_forecast_summary(self, symbol: str) -> Dict:
        """Получение сводки по последним прогнозам"""
        recent_forecasts = {}
        
        for forecast_id, forecast_data in self.forecast_cache.items():
            if forecast_data['symbol'] == symbol:
                recent_forecasts[forecast_id] = forecast_data
        
        if not recent_forecasts:
            return {'error': 'Нет доступных прогнозов'}
        
        # Сортировка по дате генерации
        latest_forecast_id = max(recent_forecasts.keys(), 
                               key=lambda x: recent_forecasts[x]['generated_at'])
        latest_forecast = recent_forecasts[latest_forecast_id]
        
        summary = {
            'symbol': symbol,
            'latest_forecast': latest_forecast,
            'total_forecasts': len(recent_forecasts),
            'average_confidence': np.mean([
                f['confidence_level'] for f in recent_forecasts.values()
            ]),
            'forecast_trend': self._analyze_forecast_trend(recent_forecasts)
        }
        
        return summary
    
    def _analyze_forecast_trend(self, forecasts: Dict) -> str:
        """Анализ тренда прогнозов"""
        if len(forecasts) < 2:
            return "недостаточно данных"
        
        # Анализ направления последних прогнозов
        latest_predictions = []
        for forecast in forecasts.values():
            if len(forecast['predictions']) > 0:
                latest_predictions.append(forecast['predictions'][0])
        
        if len(latest_predictions) < 2:
            return "недостаточно данных"
        
        trend = np.diff(latest_predictions)
        if np.all(trend > 0):
            return "восходящий"
        elif np.all(trend < 0):
            return "нисходящий"
        else:
            return "неопределенный"

# Тестовые примеры использования
if __name__ == "__main__":
    # Инициализация менеджеров
    data_manager = DataManager()
    model_manager = ModelTrainer()
    
    # Создание движка прогнозирования
    forecast_engine = ForecastPipeline(data_manager, model_manager)
    
    # Пример загрузки модели
    success = forecast_engine.load_model_for_forecasting("AAPL")
    print(f"Модель AAPL загружена: {success}")
    
    if success:
        # Генерация прогноза
        forecast = forecast_engine.generate_forecast("AAPL", days_ahead=5)
        if 'error' not in forecast:
            print("Прогноз успешно сгенерирован")
            print(f"Прогнозы: {forecast['predictions']}")
        else:
            print(f"Ошибка: {forecast['error']}")
        
        # Оценка точности
        evaluation = forecast_engine.evaluate_forecast_accuracy("AAPL")
        if 'metrics' in evaluation:
            print("Метрики точности:", evaluation['metrics'])