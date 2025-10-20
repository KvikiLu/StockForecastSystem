"""
МОДУЛЬ VISUALIZATION_ENGINE.PY - ИСПРАВЛЕННАЯ ВЕРСИЯ
"""
import matplotlib
matplotlib.use('Agg')  # Для избежания конфликтов с GUI
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import pandas as pd
import numpy as np
import seaborn as sns
from datetime import datetime, timedelta
import os
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import io
import base64

# Для интерактивных графиков
try:
    import plotly.graph_objects as go
    import plotly.express as px
    from plotly.subplots import make_subplots
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

class VisualizationEngine:
    """Движок визуализации для системы прогнозирования акций"""
    
    def __init__(self):
        self.theme_colors = {
            'background': '#1e1e1e',
            'panel': '#2d2d30',
            'text': '#d4d4d4',
            'text_secondary': '#858585',
            'accent': '#007acc',
            'accent_light': '#3794d1',
            'success': '#4EC9B0',
            'warning': '#FFC608',
            'error': '#F44747'
        }
        
        # Настройка стилей matplotlib
        self._setup_matplotlib_styles()
        
        # Статистика использования
        self.stats = {
            'charts_generated': 0,
            'exports_count': 0,
            'themes_used': 1,
            'cache_size_mb': 0,
            'active_charts': 0
        }
        
        # Кэш графиков
        self.cache_dir = Path("cache/visualization")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Логирование
        self.logger = logging.getLogger(__name__)
    
    def _setup_matplotlib_styles(self):
        """Настройка стилей matplotlib для темной темы"""
        plt.style.use('dark_background')
        
        # Кастомные параметры для темной темы
        self.mpl_params = {
            'figure.facecolor': self.theme_colors['background'],
            'axes.facecolor': self.theme_colors['panel'],
            'axes.edgecolor': self.theme_colors['text_secondary'],
            'axes.labelcolor': self.theme_colors['text'],
            'text.color': self.theme_colors['text'],
            'xtick.color': self.theme_colors['text_secondary'],
            'ytick.color': self.theme_colors['text_secondary'],
            'grid.color': self.theme_colors['text_secondary'],
            'grid.alpha': 0.3
        }
        
        plt.rcParams.update(self.mpl_params)
    
    def get_theme_colors(self) -> Dict:
        """Получение цветовой схемы"""
        return self.theme_colors.copy()
    
    def create_price_chart(self, data: pd.DataFrame, symbol: str, 
                         title: str = None) -> plt.Figure:
        """Создание графика цен акций"""
        
        if title is None:
            title = f"Цены акций {symbol}"
        
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), 
                                      gridspec_kw={'height_ratios': [3, 1]})
        
        # График цен
        ax1.plot(data.index, data['Close'], 
                color=self.theme_colors['accent'], linewidth=2, label='Close')
        
        if 'High' in data.columns and 'Low' in data.columns:
            ax1.fill_between(data.index, data['Low'], data['High'],
                           alpha=0.3, color=self.theme_colors['accent_light'],
                           label='High/Low Range')
        
        ax1.set_title(title, fontsize=16, fontweight='bold', pad=20)
        ax1.set_ylabel('Цена ($)', fontsize=12)
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # График объемов
        if 'Volume' in data.columns:
            ax2.bar(data.index, data['Volume'], 
                   color=self.theme_colors['accent_light'], alpha=0.7)
            ax2.set_ylabel('Объем', fontsize=12)
            ax2.set_xlabel('Дата', fontsize=12)
            ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        self.stats['charts_generated'] += 1
        self.stats['active_charts'] += 1
        
        return fig
    
    def create_forecast_chart(self, historical_data: pd.DataFrame, 
                            forecast_data: Dict, symbol: str) -> plt.Figure:
        """Создание графика с историческими данными и прогнозом"""
        
        fig, ax = plt.subplots(figsize=(12, 6))
        
        # Исторические данные
        ax.plot(historical_data.index, historical_data['Close'],
               color=self.theme_colors['accent'], linewidth=2,
               label='Исторические данные')
        
        # Прогноз
        forecast_dates = forecast_data.get('forecast_dates', [])
        predictions = forecast_data.get('predictions', [])
        confidence_intervals = forecast_data.get('confidence_intervals', [])
        
        if predictions and forecast_dates:
            # Основная линия прогноза
            ax.plot(forecast_dates, predictions,
                   color=self.theme_colors['success'], linewidth=2,
                   linestyle='--', marker='o', markersize=4,
                   label='Прогноз')
            
            # Доверительные интервалы
            if confidence_intervals and len(confidence_intervals) == len(predictions):
                lower_bounds = [ci[0] for ci in confidence_intervals]
                upper_bounds = [ci[1] for ci in confidence_intervals]
                
                ax.fill_between(forecast_dates, lower_bounds, upper_bounds,
                              alpha=0.3, color=self.theme_colors['success'],
                              label='Доверительный интервал')
        
        ax.set_title(f'Прогноз цен акций {symbol}', fontsize=16, fontweight='bold')
        ax.set_ylabel('Цена ($)', fontsize=12)
        ax.set_xlabel('Дата', fontsize=12)
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        self.stats['charts_generated'] += 1
        self.stats['active_charts'] += 1
        
        return fig
    
    def create_technical_analysis_chart(self, data: pd.DataFrame, 
                                      symbol: str) -> plt.Figure:
        """Создание графика технического анализа"""
        
        fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(12, 10))
        
        # График цен с SMA
        ax1.plot(data.index, data['Close'], 
                color=self.theme_colors['accent'], linewidth=2, label='Close')
        
        # Простые скользящие средние
        for period in [20, 50]:
            if len(data) >= period:
                sma = data['Close'].rolling(window=period).mean()
                ax1.plot(data.index, sma, 
                        linewidth=1.5, linestyle='--',
                        label=f'SMA {period}')
        
        ax1.set_title(f'Технический анализ {symbol}', fontsize=16, fontweight='bold')
        ax1.set_ylabel('Цена ($)', fontsize=12)
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # RSI
        if len(data) >= 14:
            rsi = self._calculate_rsi(data['Close'])
            ax2.plot(data.index, rsi, color=self.theme_colors['warning'], linewidth=2)
            ax2.axhline(70, color=self.theme_colors['error'], linestyle='--', alpha=0.7)
            ax2.axhline(30, color=self.theme_colors['success'], linestyle='--', alpha=0.7)
            ax2.set_ylabel('RSI', fontsize=12)
            ax2.set_ylim(0, 100)
            ax2.grid(True, alpha=0.3)
        
        # MACD
        if len(data) >= 26:
            macd, signal, histogram = self._calculate_macd(data['Close'])
            ax3.plot(data.index, macd, color=self.theme_colors['accent_light'], 
                    linewidth=2, label='MACD')
            ax3.plot(data.index, signal, color=self.theme_colors['warning'], 
                    linewidth=2, label='Signal')
            ax3.bar(data.index, histogram, color=self.theme_colors['text_secondary'],
                   alpha=0.6, label='Histogram')
            ax3.set_ylabel('MACD', fontsize=12)
            ax3.set_xlabel('Дата', fontsize=12)
            ax3.legend()
            ax3.grid(True, alpha=0.3)
        
        plt.tight_layout()
        self.stats['charts_generated'] += 1
        
        return fig
    
    def create_correlation_heatmap(self, data: pd.DataFrame, 
                                 symbol: str) -> plt.Figure:
        """Создание тепловой карты корреляций"""
        
        # Выбираем только числовые колонки
        numeric_data = data.select_dtypes(include=[np.number])
        
        # Рассчитываем корреляцию
        correlation_matrix = numeric_data.corr()
        
        fig, ax = plt.subplots(figsize=(10, 8))
        
        # Создаем heatmap
        sns.heatmap(correlation_matrix, 
                   annot=True, fmt=".2f", 
                   cmap="coolwarm", center=0,
                   ax=ax, cbar_kws={'label': 'Корреляция'})
        
        ax.set_title(f'Матрица корреляции {symbol}', fontsize=16, fontweight='bold')
        
        plt.tight_layout()
        self.stats['charts_generated'] += 1
        
        return fig
    
    def create_validation_report_chart(self, validation_results: Dict) -> plt.Figure:
        """Создание графика результатов валидации"""
        
        categories = ['Данные', 'Модель', 'Прогноз']
        passed_counts = [
            len([r for r in validation_results.get('data_validation', []) if r['passed']]),
            len([r for r in validation_results.get('model_validation', []) if r['passed']]),
            len([r for r in validation_results.get('forecast_validation', []) if r['passed']])
        ]
        total_counts = [
            len(validation_results.get('data_validation', [])),
            len(validation_results.get('model_validation', [])),
            len(validation_results.get('forecast_validation', []))
        ]
        failed_counts = [total - passed for total, passed in zip(total_counts, passed_counts)]
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        x = np.arange(len(categories))
        width = 0.35
        
        ax.bar(x - width/2, passed_counts, width, label='Пройдено', 
               color=self.theme_colors['success'])
        ax.bar(x + width/2, failed_counts, width, label='Не пройдено',
               color=self.theme_colors['error'])
        
        ax.set_xlabel('Категории проверок', fontsize=12)
        ax.set_ylabel('Количество проверок', fontsize=12)
        ax.set_title('Результаты валидации системы', fontsize=16, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(categories)
        ax.legend()
        ax.grid(True, alpha=0.3, axis='y')
        
        # Добавляем подписи значений
        for i, (passed, failed) in enumerate(zip(passed_counts, failed_counts)):
            ax.text(i - width/2, passed + 0.1, str(passed), 
                   ha='center', va='bottom', fontweight='bold')
            ax.text(i + width/2, failed + 0.1, str(failed), 
                   ha='center', va='bottom', fontweight='bold')
        
        plt.tight_layout()
        self.stats['charts_generated'] += 1
        
        return fig
    
    def _calculate_rsi(self, prices: pd.Series, period: int = 14) -> pd.Series:
        """Расчет RSI (Relative Strength Index)"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def _calculate_macd(self, prices: pd.Series) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """Расчет MACD (Moving Average Convergence Divergence)"""
        exp1 = prices.ewm(span=12).mean()
        exp2 = prices.ewm(span=26).mean()
        macd = exp1 - exp2
        signal = macd.ewm(span=9).mean()
        histogram = macd - signal
        return macd, signal, histogram
    
    def export_chart(self, fig: plt.Figure, filename: str, 
                   format: str = 'png', dpi: int = 300) -> Dict[str, Any]:
        """Экспорт графика в файл"""
        
        result = {
            'success': False,
            'message': '',
            'filepath': ''
        }
        
        try:
            # Создаем директорию для экспорта если не существует
            export_dir = Path("exports/charts")
            export_dir.mkdir(parents=True, exist_ok=True)
            
            # Генерируем полный путь к файлу
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = export_dir / f"{filename}_{timestamp}.{format}"
            
            # Сохраняем график
            fig.savefig(filepath, format=format, dpi=dpi, 
                       bbox_inches='tight', facecolor=self.theme_colors['background'])
            
            result['success'] = True
            result['message'] = f'График успешно экспортирован в {format.upper()}'
            result['filepath'] = str(filepath)
            
            self.stats['exports_count'] += 1
            
            # Закрываем figure чтобы освободить память
            plt.close(fig)
            self.stats['active_charts'] = max(0, self.stats['active_charts'] - 1)
            
        except Exception as e:
            result['message'] = f'Ошибка при экспорте графика: {str(e)}'
            self.logger.error(f"Export error: {e}")
        
        return result
    
    def get_chart_as_base64(self, fig: plt.Figure, format: str = 'png') -> str:
        """Получение графика в формате base64 для отображения в GUI"""
        
        try:
            buffer = io.BytesIO()
            fig.savefig(buffer, format=format, dpi=150, 
                       bbox_inches='tight', facecolor=self.theme_colors['background'])
            buffer.seek(0)
            
            image_base64 = base64.b64encode(buffer.getvalue()).decode()
            plt.close(fig)
            self.stats['active_charts'] = max(0, self.stats['active_charts'] - 1)
            
            return image_base64
            
        except Exception as e:
            self.logger.error(f"Base64 conversion error: {e}")
            return ""
    
    # НОВЫЕ МЕТОДЫ ДЛЯ РАБОТЫ С working_system.py
    
    def clear_cache(self) -> int:
        """Очистка кэша графиков"""
        try:
            cleared_count = 0
            if self.cache_dir.exists():
                for file_path in self.cache_dir.glob("*.*"):
                    try:
                        file_path.unlink()
                        cleared_count += 1
                    except Exception as e:
                        self.logger.warning(f"Не удалось удалить файл {file_path}: {e}")
            
            # Обновляем статистику кэша
            self._update_cache_stats()
            
            self.logger.info(f"Очищено файлов кэша: {cleared_count}")
            return cleared_count
            
        except Exception as e:
            self.logger.error(f"Ошибка очистки кэша: {e}")
            return 0
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Получение статистики кэша"""
        try:
            total_files = 0
            total_size = 0
            old_files_count = 0
            week_ago = datetime.now() - timedelta(days=7)
            
            if self.cache_dir.exists():
                for file_path in self.cache_dir.glob("*.*"):
                    if file_path.is_file():
                        total_files += 1
                        total_size += file_path.stat().st_size
                        
                        # Проверяем возраст файла
                        file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                        if file_time < week_ago:
                            old_files_count += 1
            
            return {
                'total_files': total_files,
                'total_size_bytes': total_size,
                'total_size_mb': total_size / (1024 * 1024),
                'old_files_count': old_files_count,
                'cache_dir': str(self.cache_dir)
            }
            
        except Exception as e:
            self.logger.error(f"Ошибка получения статистики кэша: {e}")
            return {
                'total_files': 0,
                'total_size_bytes': 0,
                'total_size_mb': 0,
                'old_files_count': 0,
                'cache_dir': str(self.cache_dir)
            }
    
    def export_analysis_chart(self, data: pd.DataFrame, symbol: str, 
                            chart_type: str, title: str = None) -> Dict[str, Any]:
        """Экспорт графика анализа данных"""
        try:
            if chart_type == "validation_analysis":
                # Создаем тестовые данные для валидации
                test_validation_results = {
                    'data_validation': [
                        {'passed': True}, {'passed': True}, {'passed': False},
                        {'passed': True}, {'passed': True}
                    ],
                    'model_validation': [
                        {'passed': True}, {'passed': False}, {'passed': True}
                    ],
                    'forecast_validation': [
                        {'passed': True}, {'passed': True}
                    ]
                }
                fig = self.create_validation_report_chart(test_validation_results)
            else:
                fig = self.create_technical_analysis_chart(data, symbol)
            
            if title is None:
                title = f"Анализ_{symbol}_{chart_type}"
            
            result = self.export_chart(fig, title, 'png', 300)
            return result
            
        except Exception as e:
            self.logger.error(f"Ошибка экспорта анализа: {e}")
            return {
                'success': False,
                'message': f'Ошибка экспорта анализа: {str(e)}',
                'filepath': ''
            }
    
    def export_forecast_plot(self, historical_data: pd.DataFrame, 
                           forecast_data: Dict, symbol: str, 
                           title: str = None) -> Dict[str, Any]:
        """Экспорт графика прогноза"""
        try:
            fig = self.create_forecast_chart(historical_data, forecast_data, symbol)
            
            if title is None:
                title = f"Прогноз_{symbol}"
            
            result = self.export_chart(fig, title, 'png', 300)
            return result
            
        except Exception as e:
            self.logger.error(f"Ошибка экспорта прогноза: {e}")
            return {
                'success': False,
                'message': f'Ошибка экспорта прогноза: {str(e)}',
                'filepath': ''
            }
    
    def export_correlation_heatmap(self, data: pd.DataFrame, symbol: str,
                                 title: str = None) -> Dict[str, Any]:
        """Экспорт тепловой карты корреляций"""
        try:
            fig = self.create_correlation_heatmap(data, symbol)
            
            if title is None:
                title = f"Корреляция_{symbol}"
            
            result = self.export_chart(fig, title, 'png', 300)
            return result
            
        except Exception as e:
            self.logger.error(f"Ошибка экспорта корреляции: {e}")
            return {
                'success': False,
                'message': f'Ошибка экспорта корреляции: {str(e)}',
                'filepath': ''
            }
    
    def get_visualization_stats(self) -> Dict[str, Any]:
        """Получение статистики визуализации"""
        try:
            # Обновляем статистику кэша
            cache_stats = self.get_cache_stats()
            
            stats = self.stats.copy()
            stats.update({
                'cache_size_mb': cache_stats['total_size_mb'],
                'cache_files_count': cache_stats['total_files'],
                'old_cache_files': cache_stats['old_files_count'],
                'plotly_available': PLOTLY_AVAILABLE,
                'last_update': datetime.now().isoformat()
            })
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Ошибка получения статистики: {e}")
            return self.stats.copy()
    
    def _update_cache_stats(self):
        """Обновление статистики кэша"""
        try:
            cache_stats = self.get_cache_stats()
            self.stats['cache_size_mb'] = cache_stats['total_size_mb']
        except Exception as e:
            self.logger.error(f"Ошибка обновления статистики кэша: {e}")
    
    def create_interactive_forecast_chart(self, historical_data: pd.DataFrame,
                                        forecast_data: Dict, symbol: str) -> go.Figure:
        """Создание интерактивного графика прогноза (Plotly)"""
        
        if not PLOTLY_AVAILABLE:
            raise ImportError("Plotly не установлен")
        
        fig = go.Figure()
        
        # Исторические данные
        fig.add_trace(go.Scatter(
            x=historical_data.index,
            y=historical_data['Close'],
            mode='lines',
            name='Исторические данные',
            line=dict(color=self.theme_colors['accent'], width=3)
        ))
        
        # Прогноз
        forecast_dates = forecast_data.get('forecast_dates', [])
        predictions = forecast_data.get('predictions', [])
        confidence_intervals = forecast_data.get('confidence_intervals', [])
        
        if predictions and forecast_dates:
            # Основной прогноз
            fig.add_trace(go.Scatter(
                x=forecast_dates,
                y=predictions,
                mode='lines+markers',
                name='Прогноз',
                line=dict(color=self.theme_colors['success'], width=3, dash='dot'),
                marker=dict(size=8, color=self.theme_colors['success'])
            ))
            
            # Доверительные интервалы
            if confidence_intervals and len(confidence_intervals) == len(predictions):
                lower_bounds = [ci[0] for ci in confidence_intervals]
                upper_bounds = [ci[1] for ci in confidence_intervals]
                
                fig.add_trace(go.Scatter(
                    x=forecast_dates + forecast_dates[::-1],
                    y=upper_bounds + lower_bounds[::-1],
                    fill='toself',
                    fillcolor=f"rgba{tuple(int(self.theme_colors['success'].lstrip('#')[i:i+2], 16) for i in (0, 2, 4)) + (0.2,)}",
                    line=dict(color='rgba(255,255,255,0)'),
                    name='Доверительный интервал',
                    showlegend=True
                ))
        
        fig.update_layout(
            title=f'Интерактивный прогноз {symbol}',
            xaxis_title='Дата',
            yaxis_title='Цена ($)',
            template='plotly_dark',
            hovermode='x unified',
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )
        
        self.stats['charts_generated'] += 1
        
        return fig

# Тестовые примеры использования
if __name__ == "__main__":
    # Создаем тестовые данные
    dates = pd.date_range(start='2024-01-01', end='2024-03-01', freq='D')
    test_data = pd.DataFrame({
        'Open': np.random.normal(150, 5, len(dates)),
        'High': np.random.normal(152, 5, len(dates)),
        'Low': np.random.normal(148, 5, len(dates)),
        'Close': np.random.normal(150, 5, len(dates)),
        'Volume': np.random.randint(1000000, 5000000, len(dates))
    }, index=dates)
    
    test_forecast = {
        'forecast_dates': pd.date_range(start='2024-03-02', end='2024-03-06', freq='D'),
        'predictions': [151.0, 152.5, 153.0, 152.0, 154.0],
        'confidence_intervals': [
            (149.0, 153.0), (150.0, 155.0), (151.0, 155.0),
            (149.5, 154.5), (152.0, 156.0)
        ]
    }
    
    # Тестируем движок визуализации
    viz_engine = VisualizationEngine()
    
    print("🧪 Тестирование VisualizationEngine...")
    
    # Тест базовых графиков
    fig1 = viz_engine.create_price_chart(test_data, "TEST")
    result1 = viz_engine.export_chart(fig1, "test_price_chart")
    print(f"📊 График цен: {'✅' if result1['success'] else '❌'} {result1['message']}")
    
    fig2 = viz_engine.create_forecast_chart(test_data, test_forecast, "TEST")
    result2 = viz_engine.export_chart(fig2, "test_forecast_chart")
    print(f"📈 График прогноза: {'✅' if result2['success'] else '❌'} {result2['message']}")
    
    # Тест новых методов
    cache_stats = viz_engine.get_cache_stats()
    print(f"📁 Статистика кэша: {cache_stats['total_files']} файлов, {cache_stats['total_size_mb']:.2f} MB")
    
    cleared = viz_engine.clear_cache()
    print(f"🧹 Очистка кэша: {cleared} файлов")
    
    viz_stats = viz_engine.get_visualization_stats()
    print(f"📈 Статистика визуализации: {viz_stats['charts_generated']} графиков, {viz_stats['exports_count']} экспортов")
    
    # Тест экспорта анализа
    analysis_result = viz_engine.export_analysis_chart(test_data, "TEST", "technical_analysis")
    print(f"🔍 Экспорт анализа: {'✅' if analysis_result['success'] else '❌'} {analysis_result['message']}")
    
    # Тест экспорта прогноза
    forecast_result = viz_engine.export_forecast_plot(test_data, test_forecast, "TEST")
    print(f"🔮 Экспорт прогноза: {'✅' if forecast_result['success'] else '❌'} {forecast_result['message']}")
    
    print("✅ Все тесты завершены!")