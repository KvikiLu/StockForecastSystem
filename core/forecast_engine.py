"""
МОДУЛЬ FORECAST_ENGINE.PY
Улучшенная версия с лучшими доверительными интервалами, фильтрацией прогнозов и ensemble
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
import json
import os
from pathlib import Path

# Исправленные импорты для интеграции
from data_manager import DataManager
from model_manager import ModelTrainer, ModelVersion

warnings.filterwarnings('ignore')

class ForecastPipeline:
    """Класс для управления пайплайном прогнозирования с улучшениями"""
    
    def __init__(self, data_manager: DataManager, model_manager: ModelTrainer):
        self.data_manager = data_manager
        self.model_manager = model_manager
        self.active_models = {}
        self.forecast_cache = {}
        self.historical_errors = {}  # Храним исторические ошибки для каждого символа
        self.ensemble_models = {}    # Храним несколько моделей для ensemble
        
    def load_model_for_forecasting(self, symbol: str, version_id: str = None) -> bool:
        """Загрузка модели для прогнозирования с поддержкой ensemble"""
        try:
            # Загружаем несколько последних моделей для ensemble
            company_models = self.model_manager.model_registry.get_company_models(symbol)
            if not company_models:
                logging.warning(f"Модели для {symbol} не найдены в реестре")
                return False
            
            # Сортируем модели по дате создания (новые первыми)
            sorted_models = sorted(company_models.items(), 
                                 key=lambda x: x[1].get('created_date', ''), 
                                 reverse=True)
            
            loaded_models = []
            models_to_load = min(3, len(sorted_models))  # Загружаем до 3 последних моделей
            
            for i in range(models_to_load):
                version_id, metadata = sorted_models[i]
                try:
                    model_version = ModelVersion(symbol, version_id)
                    model, scaler, feature_config, metadata = model_version.load_model()
                    
                    if model is not None:
                        model_data = {
                            'model': model,
                            'scaler': scaler,
                            'feature_config': feature_config,
                            'metadata': metadata,
                            'version_id': version_id
                        }
                        loaded_models.append(model_data)
                        logging.info(f"Загружена модель {version_id} для ensemble")
                except Exception as e:
                    logging.warning(f"Не удалось загрузить модель {version_id}: {e}")
            
            if not loaded_models:
                logging.error(f"Не удалось загрузить ни одну модель для {symbol}")
                return False
            
            self.ensemble_models[symbol] = loaded_models
            self.active_models[symbol] = loaded_models[0]  # Основная модель - последняя
            
            # Инициализируем исторические ошибки если их нет
            if symbol not in self.historical_errors:
                self.historical_errors[symbol] = {
                    'errors': [],
                    'mae': 0.0,
                    'std': 0.0,
                    'last_updated': datetime.now()
                }
            
            logging.info(f"Загружено {len(loaded_models)} моделей для {symbol} (ensemble)")
            return True
            
        except Exception as e:
            logging.error(f"Ошибка загрузки моделей для {symbol}: {e}")
            return False
    
    def calculate_historical_errors(self, symbol: str, days_back: int = 30) -> bool:
        """Расчет исторических ошибок модели на валидационных данных"""
        try:
            if symbol not in self.active_models:
                if not self.load_model_for_forecasting(symbol):
                    return False
            
            # Загрузка исторических данных
            historical_data = self.data_manager.load_historical_data(
                symbol, period=f"{days_back + 100}d"
            )
            
            if historical_data is None or len(historical_data) < 100:
                logging.warning(f"Недостаточно данных для расчета ошибок {symbol}")
                return False
            
            model_data = self.active_models[symbol]
            model = model_data['model']
            scaler = model_data['scaler']
            feature_config = model_data['feature_config']
            
            feature_columns = feature_config['columns']
            lookback_days = feature_config['lookback_days']
            
            errors = []
            
            # Прогнозирование на исторических данных и расчет ошибок
            for i in range(lookback_days + days_back, len(historical_data)):
                # Берем окно данных для прогноза
                window_data = historical_data[feature_columns].iloc[i-lookback_days:i]
                actual_value = historical_data['Close'].iloc[i]
                
                # Подготовка данных
                scaled_sequence = scaler.transform(window_data)
                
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
                
                # Расчет ошибки
                error = actual_value - actual_prediction
                errors.append(error)
            
            if errors:
                # Обновляем исторические ошибки
                self.historical_errors[symbol] = {
                    'errors': errors,
                    'mae': np.mean(np.abs(errors)),
                    'std': np.std(errors),
                    'last_updated': datetime.now(),
                    'error_count': len(errors)
                }
                
                logging.info(f"Рассчитаны исторические ошибки для {symbol}: MAE={self.historical_errors[symbol]['mae']:.2f}, STD={self.historical_errors[symbol]['std']:.2f}")
                return True
            
            return False
            
        except Exception as e:
            logging.error(f"Ошибка расчета исторических ошибок для {symbol}: {e}")
            return False
    
    def _calculate_improved_confidence_interval(self, prediction: float, 
                                              confidence_level: float,
                                              model_data: Dict,
                                              symbol: str) -> Tuple[float, float]:
        """Улучшенный расчет доверительного интервала на основе исторических ошибок"""
        
        # Если есть исторические ошибки, используем их
        if symbol in self.historical_errors and self.historical_errors[symbol]['errors']:
            error_data = self.historical_errors[symbol]
            std_dev = error_data['std']
            
            # Учитываем также метрики из метаданных модели
            historical_accuracy = model_data['metadata'].get('performance_metrics', {})
            model_mape = historical_accuracy.get('mape', 5.0)
            model_std = prediction * (model_mape / 100)
            
            # Комбинируем стандартные отклонения
            combined_std = np.sqrt(std_dev**2 + model_std**2)
        else:
            # Fallback на старый метод
            historical_accuracy = model_data['metadata'].get('performance_metrics', {})
            mape = historical_accuracy.get('mape', 5.0)
            combined_std = prediction * (mape / 100)
        
        # Z-score для доверительного уровня
        z_scores = {
            0.90: 1.645,
            0.95: 1.96,
            0.99: 2.576
        }
        
        z_score = z_scores.get(confidence_level, 1.96)
        margin_of_error = z_score * combined_std
        
        return (prediction - margin_of_error, prediction + margin_of_error)
    
    def _filter_absurd_predictions(self, predictions: List[float], 
                                 historical_data: pd.DataFrame,
                                 symbol: str) -> List[float]:
        """Фильтрация абсурдных прогнозов"""
        if not predictions or len(historical_data) == 0:
            return predictions
        
        filtered_predictions = []
        last_actual_price = historical_data['Close'].iloc[-1]
        
        for i, pred in enumerate(predictions):
            # Проверка на отрицательную цену
            if pred <= 0:
                logging.warning(f"Обнаружен отрицательный прогноз: {pred}. Заменяем на последнюю цену.")
                filtered_predictions.append(last_actual_price)
                continue
            
            # Проверка на резкие скачки (>50% изменения за один день)
            if i == 0:
                reference_price = last_actual_price
            else:
                reference_price = filtered_predictions[-1]
            
            price_change = abs(pred - reference_price) / reference_price
            
            if price_change > 0.5:  # Более 50% изменения
                logging.warning(f"Обнаружен резкий скачок цены: {price_change:.1%}. Сглаживаем прогноз.")
                # Сглаживаем: берем среднее между прогнозом и предыдущим значением
                smoothed_pred = (pred + reference_price) / 2
                filtered_predictions.append(smoothed_pred)
            else:
                filtered_predictions.append(pred)
        
        return filtered_predictions
    
    def _ensemble_forecast(self, symbol: str, scaled_sequence: np.ndarray, 
                          lookback_days: int) -> float:
        """Ensemble прогнозирование с использованием нескольких моделей"""
        if symbol not in self.ensemble_models or len(self.ensemble_models[symbol]) < 2:
            # Если нет ensemble, используем основную модель
            model_data = self.active_models[symbol]
            prediction = model_data['model'].predict(
                scaled_sequence.reshape(1, lookback_days, -1), 
                verbose=0
            )[0, 0]
            return prediction
        
        predictions = []
        weights = []
        
        for i, model_data in enumerate(self.ensemble_models[symbol]):
            try:
                model = model_data['model']
                prediction = model.predict(
                    scaled_sequence.reshape(1, lookback_days, -1), 
                    verbose=0
                )[0, 0]
                
                # Вес модели основан на ее возрасте и точности
                metadata = model_data['metadata']
                performance = metadata.get('performance_metrics', {})
                mape = performance.get('mape', 10.0)
                
                # Более новые и точные модели получают больший вес
                age_weight = 1.0 / (i + 1)  # Новые модели имеют больший вес
                accuracy_weight = 1.0 / (mape + 0.1)  # Более точные модели имеют больший вес
                
                weight = age_weight * accuracy_weight
                
                predictions.append(prediction)
                weights.append(weight)
                
            except Exception as e:
                logging.warning(f"Ошибка в ensemble модели {i}: {e}")
                continue
        
        if not predictions:
            logging.error("Все модели ensemble failed")
            return 0.0
        
        # Взвешенное среднее прогнозов
        weights = np.array(weights)
        weights = weights / np.sum(weights)  # Нормализуем веса
        
        ensemble_prediction = np.average(predictions, weights=weights)
        
        logging.info(f"Ensemble прогноз: {len(predictions)} моделей, веса: {weights}")
        return ensemble_prediction
    
    def generate_forecast(self, symbol: str, days_ahead: int = 5, 
                         confidence_level: float = 0.95) -> Dict:
        """Генерация улучшенного прогноза с фильтрацией и ensemble"""
        
        if symbol not in self.active_models:
            if not self.load_model_for_forecasting(symbol):
                return {'error': f'Модель для {symbol} не загружена'}
        
        # Обновляем исторические ошибки если они устарели
        if (symbol not in self.historical_errors or 
            (datetime.now() - self.historical_errors[symbol]['last_updated']).days > 1):
            self.calculate_historical_errors(symbol)
        
        model_data = self.active_models[symbol]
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
        scaled_sequence = model_data['scaler'].transform(latest_data)
        
        # Генерация прогноза с ensemble
        forecasts = []
        confidence_intervals = []
        current_sequence = scaled_sequence.copy()
        
        for day in range(days_ahead):
            # Ensemble прогноз на следующий день
            prediction = self._ensemble_forecast(symbol, current_sequence, lookback_days)
            
            # Расчет улучшенного доверительного интервала
            confidence = self._calculate_improved_confidence_interval(
                prediction, confidence_level, model_data, symbol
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
            forecasts, model_data['scaler'], feature_columns
        )
        
        confidence_intervals_actual = self._inverse_transform_confidence(
            confidence_intervals, model_data['scaler'], feature_columns
        )
        
        # Фильтрация абсурдных прогнозов
        filtered_forecasts = self._filter_absurd_predictions(
            forecasts_actual, historical_data, symbol
        )
        
        # Формирование дат прогноза
        last_date = historical_data.index[-1]
        forecast_dates = [last_date + timedelta(days=i+1) for i in range(days_ahead)]
        
        # Расчет метрик производительности
        metrics = self._calculate_forecast_metrics(model_data, symbol)
        
        # Сохранение в кэш
        forecast_id = f"{symbol}_{datetime.now().strftime('%Y%m%d_%H%M')}"
        self.forecast_cache[forecast_id] = {
            'symbol': symbol,
            'forecast_dates': forecast_dates,
            'predictions': filtered_forecasts,
            'confidence_intervals': confidence_intervals_actual,
            'confidence_level': confidence_level,
            'model_version': model_data['version_id'],
            'ensemble_models_used': len(self.ensemble_models.get(symbol, [])),
            'generated_at': datetime.now(),
            'metrics': metrics,
            'historical_mae': self.historical_errors.get(symbol, {}).get('mae', 0),
            'filtered_predictions': True if filtered_forecasts != forecasts_actual else False
        }
        
        logging.info(f"Сгенерирован улучшенный прогноз для {symbol}: {len(filtered_forecasts)} дней, ensemble: {self.forecast_cache[forecast_id]['ensemble_models_used']} моделей")
        return self.forecast_cache[forecast_id]
    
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
    
    def _calculate_forecast_metrics(self, model_data: Dict, symbol: str) -> Dict:
        """Расчет метрик производительности модели с историческими ошибками"""
        metrics = model_data['metadata'].get('performance_metrics', {})
        
        # Добавляем информацию об исторических ошибках
        if symbol in self.historical_errors:
            error_data = self.historical_errors[symbol]
            metrics.update({
                'historical_mae': error_data['mae'],
                'historical_std': error_data['std'],
                'historical_error_count': error_data.get('error_count', 0),
                'errors_last_updated': error_data['last_updated'].isoformat()
            })
        
        # Добавление временных метрик
        metrics.update({
            'last_updated': datetime.now().isoformat(),
            'model_age_days': self._get_model_age_days(model_data['metadata']),
            'ensemble_models_count': len(self.ensemble_models.get(symbol, []))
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
        """Оценка точности прогнозов на исторических данных с улучшенными метриками"""
        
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
        
        # Расчет улучшенных метрик
        if evaluation_results['predictions']:
            actuals = np.array(evaluation_results['actual_values'])
            predictions = np.array(evaluation_results['predictions'])
            errors = np.array(evaluation_results['errors'])
            
            evaluation_results['metrics'] = {
                'mae': np.mean(np.abs(errors)),
                'mse': np.mean(errors ** 2),
                'rmse': np.sqrt(np.mean(errors ** 2)),
                'mape': np.mean(np.abs(errors / actuals)) * 100,
                'direction_accuracy': self._calculate_direction_accuracy(actuals, predictions),
                'max_error': np.max(np.abs(errors)),
                'std_error': np.std(errors),
                'confidence_interval_coverage': self._calculate_ci_coverage(actuals, predictions, errors)
            }
            
            # Обновляем исторические ошибки
            self.historical_errors[symbol] = {
                'errors': errors.tolist(),
                'mae': evaluation_results['metrics']['mae'],
                'std': evaluation_results['metrics']['std_error'],
                'last_updated': datetime.now(),
                'error_count': len(errors)
            }
        
        return evaluation_results
    
    def _calculate_ci_coverage(self, actuals: np.ndarray, predictions: np.ndarray, 
                             errors: np.ndarray) -> float:
        """Расчет покрытия доверительных интервалов"""
        if len(actuals) < 2:
            return 0.0
        
        # Эмпирическое 95% доверительный интервал
        std_errors = np.std(errors)
        lower_bounds = predictions - 1.96 * std_errors
        upper_bounds = predictions + 1.96 * std_errors
        
        # Процент точек, попавших в интервал
        in_interval = (actuals >= lower_bounds) & (actuals <= upper_bounds)
        coverage = np.mean(in_interval) * 100
        
        return coverage
    
    def _historical_forecast(self, historical_data: pd.DataFrame,
                           symbol: str, days_ahead: int = 1) -> Optional[Dict]:
        """Вспомогательный метод для исторического прогнозирования"""
        try:
            model_data = self.active_models[symbol]
            feature_config = model_data['feature_config']
            
            feature_columns = feature_config['columns']
            lookback_days = feature_config['lookback_days']
            
            if len(historical_data) < lookback_days:
                return None
            
            latest_data = historical_data[feature_columns].tail(lookback_days)
            scaled_sequence = model_data['scaler'].transform(latest_data)
            
            # Ensemble прогноз
            prediction = self._ensemble_forecast(symbol, scaled_sequence, lookback_days)
            
            # Обратное преобразование
            close_idx = feature_columns.index('Close')
            dummy_array = np.zeros((1, len(feature_columns)))
            dummy_array[0, close_idx] = prediction
            actual_prediction = model_data['scaler'].inverse_transform(dummy_array)[0, close_idx]
            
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
        """Получение сводки по последним прогнозам с информацией об ensemble"""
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
            'forecast_trend': self._analyze_forecast_trend(recent_forecasts),
            'ensemble_models_available': len(self.ensemble_models.get(symbol, [])),
            'historical_mae': self.historical_errors.get(symbol, {}).get('mae', 0)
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
        # Расчет исторических ошибок
        forecast_engine.calculate_historical_errors("AAPL")
        
        # Генерация прогноза
        forecast = forecast_engine.generate_forecast("AAPL", days_ahead=5)
        if 'error' not in forecast:
            print("Улучшенный прогноз успешно сгенерирован")
            print(f"Прогнозы: {forecast['predictions']}")
            print(f"Ensemble моделей: {forecast['ensemble_models_used']}")
            print(f"Исторический MAE: {forecast['historical_mae']:.2f}")
        else:
            print(f"Ошибка: {forecast['error']}")
        
        # Оценка точности
        evaluation = forecast_engine.evaluate_forecast_accuracy("AAPL")
        if 'metrics' in evaluation:
            print("Улучшенные метрики точности:", evaluation['metrics'])