"""
МОДУЛЬ VALIDATION_ENGINE.PY
Ответственный за: валидацию данных, мониторинг моделей, проверку качества прогнозов,
                  детектирование дрейфа данных, генерацию диагностических отчетов
"""

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import mean_absolute_error, mean_squared_error
from typing import Dict, List, Tuple, Optional, Any
import warnings
from datetime import datetime, timedelta
import json
from dataclasses import dataclass
from enum import Enum

warnings.filterwarnings('ignore')

class ValidationSeverity(Enum):
    """Уровни серьезности проблем валидации"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

@dataclass
class ValidationResult:
    """Результат валидации"""
    check_name: str
    severity: ValidationSeverity
    passed: bool
    message: str
    value: Any = None
    threshold: Any = None
    recommendation: str = ""

class DataValidator:
    """Класс для валидации финансовых данных"""
    
    def __init__(self):
        self.checks = [
            self.check_data_completeness,
            self.check_date_continuity,
            self.check_price_sanity,
            self.check_volume_sanity,
            self.check_outliers,
            self.check_stationarity,
            self.check_autocorrelation
        ]
    
    def validate_dataset(self, data: pd.DataFrame, symbol: str) -> List[ValidationResult]:
        """Комплексная валидация набора данных"""
        
        results = []
        
        for check_func in self.checks:
            try:
                result = check_func(data, symbol)
                if isinstance(result, list):
                    results.extend(result)
                else:
                    results.append(result)
            except Exception as e:
                results.append(ValidationResult(
                    check_name=check_func.__name__,
                    severity=ValidationSeverity.ERROR,
                    passed=False,
                    message=f"Ошибка при выполнении проверки: {str(e)}"
                ))
        
        return results
    
    def check_data_completeness(self, data: pd.DataFrame, symbol: str) -> List[ValidationResult]:
        """Проверка полноты данных"""
        results = []
        
        # Проверка наличия обязательных колонок
        required_columns = ['Open', 'High', 'Low', 'Close', 'Volume']
        missing_columns = [col for col in required_columns if col not in data.columns]
        
        if missing_columns:
            results.append(ValidationResult(
                check_name="completeness_required_columns",
                severity=ValidationSeverity.ERROR,
                passed=False,
                message=f"Отсутствуют обязательные колонки: {missing_columns}",
                recommendation="Загрузите данные с полным набором колонок OHLCV"
            ))
        else:
            results.append(ValidationResult(
                check_name="completeness_required_columns",
                severity=ValidationSeverity.INFO,
                passed=True,
                message="Все обязательные колонки присутствуют"
            ))
        
        # Проверка пропущенных значений
        missing_values = data[required_columns].isnull().sum()
        total_missing = missing_values.sum()
        missing_percentage = (total_missing / (len(data) * len(required_columns))) * 100
        
        if missing_percentage > 5:
            results.append(ValidationResult(
                check_name="completeness_missing_values",
                severity=ValidationSeverity.WARNING,
                passed=False,
                message=f"Обнаружено {total_missing} пропущенных значений ({missing_percentage:.1f}%)",
                value=missing_percentage,
                threshold=5.0,
                recommendation="Рассмотрите импутацию пропущенных значений"
            ))
        else:
            results.append(ValidationResult(
                check_name="completeness_missing_values",
                severity=ValidationSeverity.INFO,
                passed=True,
                message=f"Пропущенные значения в пределах нормы ({missing_percentage:.1f}%)",
                value=missing_percentage,
                threshold=5.0
            ))
        
        return results
    
    def check_date_continuity(self, data: pd.DataFrame, symbol: str) -> ValidationResult:
        """Проверка непрерывности временного ряда"""
        
        if not hasattr(data.index, 'diff'):
            return ValidationResult(
                check_name="date_continuity",
                severity=ValidationSeverity.WARNING,
                passed=False,
                message="Невозможно проверить непрерывность дат"
            )
        
        # Расчет разниц между последовательными датами
        date_diffs = data.index.to_series().diff().dt.days.dropna()
        
        if len(date_diffs) == 0:
            return ValidationResult(
                check_name="date_continuity",
                severity=ValidationSeverity.WARNING,
                passed=False,
                message="Недостаточно данных для проверки непрерывности"
            )
        
        # Проверка на пропуски более 3 дней (учитывая выходные)
        gaps = date_diffs[date_diffs > 3]
        gap_count = len(gaps)
        
        if gap_count > 0:
            max_gap = gaps.max()
            return ValidationResult(
                check_name="date_continuity",
                severity=ValidationSeverity.WARNING,
                passed=False,
                message=f"Обнаружено {gap_count} пропусков в данных (максимальный: {max_gap} дней)",
                value=gap_count,
                threshold=0,
                recommendation="Проверьте целостность исторических данных"
            )
        else:
            return ValidationResult(
                check_name="date_continuity",
                severity=ValidationSeverity.INFO,
                passed=True,
                message="Временной ряд непрерывен"
            )
    
    def check_price_sanity(self, data: pd.DataFrame, symbol: str) -> List[ValidationResult]:
        """Проверка корректности ценовых данных"""
        results = []
        
        price_checks = [
            ('Open', data['Open']),
            ('High', data['High']),
            ('Low', data['Low']),
            ('Close', data['Close'])
        ]
        
        for col_name, prices in price_checks:
            # Проверка на отрицательные цены
            negative_prices = (prices <= 0).sum()
            if negative_prices > 0:
                results.append(ValidationResult(
                    check_name=f"price_sanity_{col_name}",
                    severity=ValidationSeverity.ERROR,
                    passed=False,
                    message=f"Обнаружено {negative_prices} отрицательных цен в {col_name}",
                    value=negative_prices,
                    threshold=0,
                    recommendation="Исправьте или удалите записи с отрицательными ценами"
                ))
            else:
                results.append(ValidationResult(
                    check_name=f"price_sanity_{col_name}",
                    severity=ValidationSeverity.INFO,
                    passed=True,
                    message=f"Цены в {col_name} корректны"
                ))
            
            # Проверка High >= Low
            if col_name == 'High':
                invalid_high_low = (data['High'] < data['Low']).sum()
                if invalid_high_low > 0:
                    results.append(ValidationResult(
                        check_name="price_sanity_high_low",
                        severity=ValidationSeverity.ERROR,
                        passed=False,
                        message=f"Обнаружено {invalid_high_low} записей где High < Low",
                        value=invalid_high_low,
                        threshold=0,
                        recommendation="Исправьте некорректные ценовые данные"
                    ))
        
        return results
    
    def check_volume_sanity(self, data: pd.DataFrame, symbol: str) -> ValidationResult:
        """Проверка корректности данных об объемах"""
        
        volumes = data['Volume']
        
        # Проверка на отрицательные объемы
        negative_volumes = (volumes < 0).sum()
        
        if negative_volumes > 0:
            return ValidationResult(
                check_name="volume_sanity",
                severity=ValidationSeverity.ERROR,
                passed=False,
                message=f"Обнаружено {negative_volumes} отрицательных объемов",
                value=negative_volumes,
                threshold=0,
                recommendation="Исправьте записи с отрицательными объемами"
            )
        else:
            return ValidationResult(
                check_name="volume_sanity",
                severity=ValidationSeverity.INFO,
                passed=True,
                message="Данные об объемах корректны"
            )
    
    def check_outliers(self, data: pd.DataFrame, symbol: str) -> ValidationResult:
        """Проверка на выбросы в данных"""
        
        returns = data['Close'].pct_change().dropna()
        
        if len(returns) < 10:
            return ValidationResult(
                check_name="outliers_detection",
                severity=ValidationSeverity.WARNING,
                passed=True,
                message="Недостаточно данных для проверки выбросов"
            )
        
        # Использование z-score для обнаружения выбросов
        z_scores = np.abs(stats.zscore(returns))
        outlier_threshold = 3
        outliers = (z_scores > outlier_threshold).sum()
        outlier_percentage = (outliers / len(returns)) * 100
        
        if outlier_percentage > 5:
            return ValidationResult(
                check_name="outliers_detection",
                severity=ValidationSeverity.WARNING,
                passed=False,
                message=f"Обнаружено {outliers} выбросов ({outlier_percentage:.1f}%)",
                value=outlier_percentage,
                threshold=5.0,
                recommendation="Проанализируйте выбросы на предмет ошибок данных"
            )
        else:
            return ValidationResult(
                check_name="outliers_detection",
                severity=ValidationSeverity.INFO,
                passed=True,
                message=f"Выбросы в пределах нормы ({outlier_percentage:.1f}%)",
                value=outlier_percentage,
                threshold=5.0
            )
    
    def check_stationarity(self, data: pd.DataFrame, symbol: str) -> ValidationResult:
        """Проверка стационарности временного ряда"""
        
        from statsmodels.tsa.stattools import adfuller
        
        prices = data['Close']
        
        if len(prices) < 50:
            return ValidationResult(
                check_name="stationarity",
                severity=ValidationSeverity.WARNING,
                passed=True,
                message="Недостаточно данных для проверки стационарности"
            )
        
        try:
            # Тест Дики-Фуллера
            adf_result = adfuller(prices.dropna())
            p_value = adf_result[1]
            
            if p_value > 0.05:
                return ValidationResult(
                    check_name="stationarity",
                    severity=ValidationSeverity.WARNING,
                    passed=False,
                    message=f"Ряд нестационарен (p-value: {p_value:.3f})",
                    value=p_value,
                    threshold=0.05,
                    recommendation="Рассмотрите дифференцирование ряда"
                )
            else:
                return ValidationResult(
                    check_name="stationarity",
                    severity=ValidationSeverity.INFO,
                    passed=True,
                    message=f"Ряд стационарен (p-value: {p_value:.3f})",
                    value=p_value,
                    threshold=0.05
                )
                
        except Exception as e:
            return ValidationResult(
                check_name="stationarity",
                severity=ValidationSeverity.WARNING,
                passed=True,
                message=f"Не удалось проверить стационарность: {str(e)}"
            )
    
    def check_autocorrelation(self, data: pd.DataFrame, symbol: str) -> ValidationResult:
        """Проверка автокорреляции"""
        
        from statsmodels.tsa.stattools import acf
        
        returns = data['Close'].pct_change().dropna()
        
        if len(returns) < 30:
            return ValidationResult(
                check_name="autocorrelation",
                severity=ValidationSeverity.WARNING,
                passed=True,
                message="Недостаточно данных для проверки автокорреляции"
            )
        
        try:
            # Автокорреляция с лагом 1
            autocorr = acf(returns, nlags=1, fft=False)[1]
            
            if abs(autocorr) > 0.1:
                return ValidationResult(
                    check_name="autocorrelation",
                    severity=ValidationSeverity.INFO,
                    passed=True,
                    message=f"Обнаружена автокорреляция (lag-1: {autocorr:.3f})",
                    value=autocorr,
                    threshold=0.1,
                    recommendation="Автокорреляция может быть полезной для прогнозирования"
                )
            else:
                return ValidationResult(
                    check_name="autocorrelation",
                    severity=ValidationSeverity.INFO,
                    passed=True,
                    message=f"Автокорреляция незначительна (lag-1: {autocorr:.3f})",
                    value=autocorr,
                    threshold=0.1
                )
                
        except Exception as e:
            return ValidationResult(
                check_name="autocorrelation",
                severity=ValidationSeverity.WARNING,
                passed=True,
                message=f"Не удалось проверить автокорреляцию: {str(e)}"
            )

class ModelValidator:
    """Класс для валидации моделей машинного обучения"""
    
    def validate_model_performance(self, model_metadata: Dict, 
                                 current_data: pd.DataFrame) -> List[ValidationResult]:
        """Валидация производительности модели на новых данных"""
        
        results = []
        
        # Проверка возраста модели
        model_age = self._check_model_age(model_metadata)
        results.append(model_age)
        
        # Проверка дрейфа данных
        data_drift = self._check_data_drift(model_metadata, current_data)
        results.append(data_drift)
        
        # Проверка деградации производительности
        performance_check = self._check_performance_degradation(model_metadata)
        results.append(performance_check)
        
        return results
    
    def _check_model_age(self, model_metadata: Dict) -> ValidationResult:
        """Проверка возраста модели"""
        
        created_date_str = model_metadata.get('created_date', '')
        if not created_date_str:
            return ValidationResult(
                check_name="model_age",
                severity=ValidationSeverity.WARNING,
                passed=True,
                message="Не удалось определить дату создания модели"
            )
        
        try:
            created_date = datetime.fromisoformat(created_date_str.replace('Z', '+00:00'))
            model_age_days = (datetime.now() - created_date).days
            
            if model_age_days > 90:
                return ValidationResult(
                    check_name="model_age",
                    severity=ValidationSeverity.WARNING,
                    passed=False,
                    message=f"Модель устарела ({model_age_days} дней)",
                    value=model_age_days,
                    threshold=90,
                    recommendation="Рассмотрите переобучение модели на свежих данных"
                )
            else:
                return ValidationResult(
                    check_name="model_age",
                    severity=ValidationSeverity.INFO,
                    passed=True,
                    message=f"Модель актуальна ({model_age_days} дней)",
                    value=model_age_days,
                    threshold=90
                )
                
        except Exception as e:
            return ValidationResult(
                check_name="model_age",
                severity=ValidationSeverity.WARNING,
                passed=True,
                message=f"Ошибка проверки возраста модели: {str(e)}"
            )
    
    def _check_data_drift(self, model_metadata: Dict, current_data: pd.DataFrame) -> ValidationResult:
        """Проверка дрейфа данных"""
        
        # Здесь должна быть реализация сравнения статистик текущих данных
        # с данными, на которых обучалась модель
        # Упрощенная реализация:
        
        training_stats = model_metadata.get('data_statistics', {})
        if not training_stats:
            return ValidationResult(
                check_name="data_drift",
                severity=ValidationSeverity.INFO,
                passed=True,
                message="Недостаточно данных для проверки дрейфа"
            )
        
        # Простая проверка на основе среднего значения цены закрытия
        current_mean = current_data['Close'].mean()
        training_mean = training_stats.get('close_mean', current_mean)
        
        drift_ratio = abs(current_mean - training_mean) / training_mean
        
        if drift_ratio > 0.2:  # 20% дрейф
            return ValidationResult(
                check_name="data_drift",
                severity=ValidationSeverity.WARNING,
                passed=False,
                message=f"Обнаружен дрейф данных ({drift_ratio:.1%})",
                value=drift_ratio,
                threshold=0.2,
                recommendation="Модель может требовать переобучения"
            )
        else:
            return ValidationResult(
                check_name="data_drift",
                severity=ValidationSeverity.INFO,
                passed=True,
                message=f"Дрейф данных в пределах нормы ({drift_ratio:.1%})",
                value=drift_ratio,
                threshold=0.2
            )
    
    def _check_performance_degradation(self, model_metadata: Dict) -> ValidationResult:
        """Проверка деградации производительности"""
        
        performance_metrics = model_metadata.get('performance_metrics', {})
        if not performance_metrics:
            return ValidationResult(
                check_name="performance_degradation",
                severity=ValidationSeverity.INFO,
                passed=True,
                message="Недостаточно метрик для проверки производительности"
            )
        
        # Проверка MAPE (пример метрики)
        mape = performance_metrics.get('mape', 10.0)
        
        if mape > 5.0:
            return ValidationResult(
                check_name="performance_degradation",
                severity=ValidationSeverity.WARNING,
                passed=False,
                message=f"Высокая ошибка прогноза (MAPE: {mape:.1f}%)",
                value=mape,
                threshold=5.0,
                recommendation="Рассмотрите оптимизацию модели"
            )
        else:
            return ValidationResult(
                check_name="performance_degradation",
                severity=ValidationSeverity.INFO,
                passed=True,
                message=f"Производительность модели удовлетворительная (MAPE: {mape:.1f}%)",
                value=mape,
                threshold=5.0
            )

class ForecastValidator:
    """Класс для валидации прогнозов"""
    
    def validate_forecast_quality(self, forecast_data: Dict, 
                                historical_data: pd.DataFrame) -> List[ValidationResult]:
        """Валидация качества прогноза"""
        
        results = []
        
        # Проверка доверительных интервалов
        ci_check = self._check_confidence_intervals(forecast_data)
        results.append(ci_check)
        
        # Проверка согласованности прогноза
        consistency_check = self._check_forecast_consistency(forecast_data)
        results.append(consistency_check)
        
        # Проверка волатильности прогноза
        volatility_check = self._check_forecast_volatility(forecast_data, historical_data)
        results.append(volatility_check)
        
        return results
    
    def _check_confidence_intervals(self, forecast_data: Dict) -> ValidationResult:
        """Проверка корректности доверительных интервалов"""
        
        predictions = forecast_data.get('predictions', [])
        confidence_intervals = forecast_data.get('confidence_intervals', [])
        
        if not predictions or not confidence_intervals:
            return ValidationResult(
                check_name="confidence_intervals",
                severity=ValidationSeverity.WARNING,
                passed=True,
                message="Недостаточно данных для проверки доверительных интервалов"
            )
        
        # Проверка, что все прогнозы находятся внутри своих доверительных интервалов
        invalid_intervals = 0
        for pred, (lower, upper) in zip(predictions, confidence_intervals):
            if not (lower <= pred <= upper):
                invalid_intervals += 1
        
        if invalid_intervals > 0:
            return ValidationResult(
                check_name="confidence_intervals",
                severity=ValidationSeverity.ERROR,
                passed=False,
                message=f"Обнаружено {invalid_intervals} некорректных доверительных интервалов",
                value=invalid_intervals,
                threshold=0,
                recommendation="Проверьте расчет доверительных интервалов"
            )
        else:
            return ValidationResult(
                check_name="confidence_intervals",
                severity=ValidationSeverity.INFO,
                passed=True,
                message="Доверительные интервалы корректны"
            )
    
    def _check_forecast_consistency(self, forecast_data: Dict) -> ValidationResult:
        """Проверка согласованности прогноза"""
        
        predictions = forecast_data.get('predictions', [])
        
        if len(predictions) < 2:
            return ValidationResult(
                check_name="forecast_consistency",
                severity=ValidationSeverity.INFO,
                passed=True,
                message="Недостаточно точек для проверки согласованности"
            )
        
        # Проверка на резкие скачки в прогнозе
        changes = np.diff(predictions)
        avg_change = np.mean(np.abs(changes))
        max_change = np.max(np.abs(changes))
        
        if max_change > 3 * avg_change and avg_change > 0:
            return ValidationResult(
                check_name="forecast_consistency",
                severity=ValidationSeverity.WARNING,
                passed=False,
                message="Обнаружены резкие скачки в прогнозе",
                value=max_change/avg_change,
                threshold=3.0,
                recommendation="Проверьте стабильность модели"
            )
        else:
            return ValidationResult(
                check_name="forecast_consistency",
                severity=ValidationSeverity.INFO,
                passed=True,
                message="Прогноз согласован"
            )
    
    def _check_forecast_volatility(self, forecast_data: Dict, 
                                 historical_data: pd.DataFrame) -> ValidationResult:
        """Проверка волатильности прогноза относительно исторических данных"""
        
        predictions = forecast_data.get('predictions', [])
        
        if len(predictions) < 2 or len(historical_data) < 20:
            return ValidationResult(
                check_name="forecast_volatility",
                severity=ValidationSeverity.INFO,
                passed=True,
                message="Недостаточно данных для проверки волатильности"
            )
        
        # Волатильность прогноза
        forecast_volatility = np.std(np.diff(predictions)) / np.mean(predictions)
        
        # Историческая волатильность (последние 20 дней)
        historical_returns = historical_data['Close'].pct_change().dropna().tail(20)
        historical_volatility = historical_returns.std()
        
        volatility_ratio = forecast_volatility / historical_volatility
        
        if volatility_ratio > 2.0:
            return ValidationResult(
                check_name="forecast_volatility",
                severity=ValidationSeverity.WARNING,
                passed=False,
                message=f"Волатильность прогноза превышает историческую в {volatility_ratio:.1f} раз",
                value=volatility_ratio,
                threshold=2.0,
                recommendation="Прогноз может быть слишком волатильным"
            )
        else:
            return ValidationResult(
                check_name="forecast_volatility",
                severity=ValidationSeverity.INFO,
                passed=True,
                message=f"Волатильность прогноза в пределах нормы",
                value=volatility_ratio,
                threshold=2.0
            )

class ValidationEngine:
    """Основной класс движка валидации"""
    
    def __init__(self):
        self.data_validator = DataValidator()
        self.model_validator = ModelValidator()
        self.forecast_validator = ForecastValidator()
    
    def generate_validation_report(self, data: pd.DataFrame, model_metadata: Dict,
                                forecast_data: Dict, symbol: str) -> Dict:
        """Генерация комплексного отчета валидации"""
        
        report = {
            'symbol': symbol,
            'validation_timestamp': datetime.now().isoformat(),
            'summary': {
                'total_checks': 0,
                'passed_checks': 0,
                'warnings': 0,
                'errors': 0
            },
            'data_validation': [],
            'model_validation': [],
            'forecast_validation': []
        }
        
        # Валидация данных
        data_results = self.data_validator.validate_dataset(data, symbol)
        report['data_validation'] = [result.__dict__ for result in data_results]
        
        # Валидация модели
        model_results = self.model_validator.validate_model_performance(model_metadata, data)
        report['model_validation'] = [result.__dict__ for result in model_results]
        
        # Валидация прогноза
        forecast_results = self.forecast_validator.validate_forecast_quality(forecast_data, data)
        report['forecast_validation'] = [result.__dict__ for result in forecast_results]
        
        # Подсчет статистики
        all_results = data_results + model_results + forecast_results
        report['summary']['total_checks'] = len(all_results)
        report['summary']['passed_checks'] = sum(1 for r in all_results if r.passed)
        report['summary']['warnings'] = sum(1 for r in all_results if r.severity == ValidationSeverity.WARNING and not r.passed)
        report['summary']['errors'] = sum(1 for r in all_results if r.severity in [ValidationSeverity.ERROR, ValidationSeverity.CRITICAL] and not r.passed)
        
        # Общая оценка
        if report['summary']['errors'] > 0:
            report['overall_status'] = 'CRITICAL'
        elif report['summary']['warnings'] > 0:
            report['overall_status'] = 'WARNING'
        else:
            report['overall_status'] = 'OK'
        
        return report
    
    def is_data_sufficient_for_training(self, data: pd.DataFrame) -> Tuple[bool, List[str]]:
        """Проверка достаточности данных для обучения"""
        
        issues = []
        
        # Минимальное количество записей
        if len(data) < 100:
            issues.append(f"Недостаточно данных: {len(data)} записей (требуется минимум 100)")
        
        # Минимальный временной период
        if len(data) > 1:
            date_range = data.index.max() - data.index.min()
            if date_range.days < 30:
                issues.append(f"Недостаточный временной период: {date_range.days} дней (требуется минимум 30)")
        
        # Проверка на пропуски
        missing_pct = data[['Open', 'High', 'Low', 'Close', 'Volume']].isnull().sum().sum() / (len(data) * 5)
        if missing_pct > 0.1:  # 10% пропусков
            issues.append(f"Слишком много пропусков: {missing_pct:.1%}")
        
        return len(issues) == 0, issues

# Тестовые примеры использования
if __name__ == "__main__":
    # Создание тестовых данных
    dates = pd.date_range('2023-01-01', periods=100, freq='D')
    test_data = pd.DataFrame({
        'Open': np.random.normal(100, 5, 100).cumsum(),
        'High': np.random.normal(105, 5, 100).cumsum(),
        'Low': np.random.normal(95, 5, 100).cumsum(),
        'Close': np.random.normal(100, 5, 100).cumsum(),
        'Volume': np.random.randint(1000000, 5000000, 100)
    }, index=dates)
    
    # Добавление некоторых проблем для тестирования
    test_data.loc[test_data.index[10], 'Close'] = -100  # Отрицательная цена
    test_data.loc[test_data.index[20:25], 'Volume'] = np.nan  # Пропуски
    
    test_model_metadata = {
        'created_date': '2023-12-01T00:00:00',
        'performance_metrics': {'mape': 6.5},
        'data_statistics': {'close_mean': 100}
    }
    
    test_forecast = {
        'predictions': [150, 152, 155, 153, 158],
        'confidence_intervals': [(148, 152), (150, 154), (152, 158), (150, 156), (155, 161)]
    }
    
    # Запуск валидации
    validation_engine = ValidationEngine()
    
    # Проверка достаточности данных
    is_sufficient, issues = validation_engine.is_data_sufficient_for_training(test_data)
    print(f"Данные достаточны для обучения: {is_sufficient}")
    if not is_sufficient:
        print("Проблемы:", issues)
    
    # Полный отчет валидации
    report = validation_engine.generate_validation_report(
        test_data, test_model_metadata, test_forecast, "TEST"
    )
    
    print(f"\nОбщий статус: {report['overall_status']}")
    print(f"Пройдено проверок: {report['summary']['passed_checks']}/{report['summary']['total_checks']}")
    print(f"Предупреждения: {report['summary']['warnings']}, Ошибки: {report['summary']['errors']}")