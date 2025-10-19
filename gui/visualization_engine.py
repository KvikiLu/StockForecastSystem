"""
МОДУЛЬ VISUALIZATION_ENGINE.PY
Ответственный за: создание графиков, дашбордов, интерактивных элементов,
                  визуализацию метрик обучения и результатов прогнозов
"""

import matplotlib.pyplot as plt
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import seaborn as sns
from typing import Dict, List, Optional, Tuple
import io
import base64

class DarkTheme:
    """Класс для управления темной темой приложения"""
    
    def __init__(self):
        self.colors = {
            'background': '#1e1e1e',
            'panel': '#2d2d30',
            'text': '#d4d4d4',
            'text_secondary': '#858585',
            'accent': '#007acc',
            'success': '#4EC9B0',
            'warning': '#FFCC02',
            'error': '#F44747',
            'grid': '#404040'
        }
        
        self.plotly_template = self._create_plotly_template()
        self.matplotlib_style = self._setup_matplotlib_style()
    
    def _create_plotly_template(self):
        """Создание кастомного шаблона для Plotly"""
        return {
            'layout': {
                'paper_bgcolor': self.colors['background'],
                'plot_bgcolor': self.colors['panel'],
                'font': {'color': self.colors['text']},
                'xaxis': {
                    'gridcolor': self.colors['grid'],
                    'linecolor': self.colors['text_secondary'],
                    'zerolinecolor': self.colors['grid']
                },
                'yaxis': {
                    'gridcolor': self.colors['grid'],
                    'linecolor': self.colors['text_secondary'],
                    'zerolinecolor': self.colors['grid']
                }
            }
        }
    
    def _setup_matplotlib_style(self):
        """Настройка стиля Matplotlib для темной темы"""
        plt.style.use('dark_background')
        
        custom_style = {
            'figure.facecolor': self.colors['background'],
            'axes.facecolor': self.colors['panel'],
            'axes.edgecolor': self.colors['text_secondary'],
            'axes.labelcolor': self.colors['text'],
            'text.color': self.colors['text'],
            'xtick.color': self.colors['text_secondary'],
            'ytick.color': self.colors['text_secondary'],
            'grid.color': self.colors['grid']
        }
        
        return custom_style

class TrainingVisualizer:
    """Класс для визуализации процесса обучения моделей"""
    
    def __init__(self, theme: DarkTheme):
        self.theme = theme
    
    def create_training_history_plot(self, history: Dict, figsize: Tuple = (12, 8)) -> str:
        """Создание графика истории обучения модели"""
        
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=figsize)
        
        # График потерь
        ax1.plot(history.get('loss', []), label='Training Loss', 
                color=self.theme.colors['accent'], linewidth=2)
        ax1.plot(history.get('val_loss', []), label='Validation Loss',
                color=self.theme.colors['warning'], linewidth=2)
        ax1.set_title('История обучения - Потери', fontsize=14, 
                     color=self.theme.colors['text'])
        ax1.set_ylabel('Loss')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # График метрик
        if 'mae' in history:
            ax2.plot(history.get('mae', []), label='Training MAE',
                    color=self.theme.colors['success'], linewidth=2)
            ax2.plot(history.get('val_mae', []), label='Validation MAE',
                    color=self.theme.colors['error'], linewidth=2)
            ax2.set_title('История обучения - MAE', fontsize=14,
                         color=self.theme.colors['text'])
            ax2.set_ylabel('MAE')
            ax2.set_xlabel('Эпоха')
            ax2.legend()
            ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        # Конвертация в base64 для отображения в GUI
        return self._fig_to_base64(fig)
    
    def create_learning_curves_plot(self, train_sizes: List, train_scores: List,
                                  val_scores: List, metric_name: str = "Score") -> str:
        """Создание кривых обучения"""
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        ax.plot(train_sizes, train_scores, 'o-', color=self.theme.colors['accent'],
               label='Training Score', linewidth=2, markersize=6)
        ax.plot(train_sizes, val_scores, 'o-', color=self.theme.colors['warning'],
               label='Validation Score', linewidth=2, markersize=6)
        
        ax.set_title('Кривые обучения', fontsize=14, color=self.theme.colors['text'])
        ax.set_xlabel('Размер обучающей выборки')
        ax.set_ylabel(metric_name)
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        return self._fig_to_base64(fig)
    
    def _fig_to_base64(self, fig) -> str:
        """Конвертация matplotlib figure в base64 строку"""
        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=100, bbox_inches='tight',
                   facecolor=self.theme.colors['background'])
        buf.seek(0)
        img_str = base64.b64encode(buf.read()).decode('utf-8')
        plt.close(fig)
        return img_str

class ForecastVisualizer:
    """Класс для визуализации прогнозов и результатов"""
    
    def __init__(self, theme: DarkTheme):
        self.theme = theme
    
    def create_forecast_plot(self, historical_data: pd.DataFrame,
                           forecast_data: Dict, days_to_show: int = 90) -> go.Figure:
        """Создание интерактивного графика прогноза"""
        
        # Подготовка исторических данных
        historical = historical_data.tail(days_to_show).copy()
        
        # Создание subplot
        fig = make_subplots(rows=2, cols=1, 
                          subplot_titles=('Цена акции и прогноз', 'Объемы торгов'),
                          vertical_spacing=0.1,
                          row_heights=[0.7, 0.3])
        
        # Исторические цены
        fig.add_trace(
            go.Scatter(x=historical.index, y=historical['Close'],
                      name='Историческая цена', line=dict(color='#ffffff'),
                      hovertemplate='Дата: %{x}<br>Цена: $%{y:.2f}<extra></extra>'),
            row=1, col=1
        )
        
        # Прогноз
        if forecast_data and 'predictions' in forecast_data:
            forecast_dates = forecast_data['forecast_dates']
            predictions = forecast_data['predictions']
            confidence_intervals = forecast_data['confidence_intervals']
            
            # Доверительный интервал
            lower_bounds = [ci[0] for ci in confidence_intervals]
            upper_bounds = [ci[1] for ci in confidence_intervals]
            
            fig.add_trace(
                go.Scatter(x=forecast_dates, y=upper_bounds,
                          fill=None, mode='lines', line_color='rgba(0,122,204,0.3)',
                          name='Верхняя граница', showlegend=False),
                row=1, col=1
            )
            
            fig.add_trace(
                go.Scatter(x=forecast_dates, y=lower_bounds,
                          fill='tonexty', mode='lines', 
                          fillcolor='rgba(0,122,204,0.1)',
                          line_color='rgba(0,122,204,0.3)',
                          name='Доверительный интервал'),
                row=1, col=1
            )
            
            # Прогнозируемые значения
            fig.add_trace(
                go.Scatter(x=forecast_dates, y=predictions,
                          name='Прогноз', line=dict(color='#007acc', dash='dot'),
                          hovertemplate='Дата: %{x}<br>Прогноз: $%{y:.2f}<extra></extra>'),
                row=1, col=1
            )
        
        # Объемы торгов
        fig.add_trace(
            go.Bar(x=historical.index, y=historical['Volume'],
                  name='Объем', marker_color='#4EC9B0', opacity=0.7,
                  hovertemplate='Дата: %{x}<br>Объем: %{y:,}<extra></extra>'),
            row=2, col=1
        )
        
        # Обновление layout
        fig.update_layout(
            height=600,
            showlegend=True,
            template=self.theme.plotly_template['layout'],
            title=f"Прогноз цен акций - {forecast_data.get('symbol', '')}",
            hovermode='x unified'
        )
        
        return fig
    
    def create_technical_analysis_plot(self, data: pd.DataFrame) -> go.Figure:
        """Создание графика технического анализа"""
        
        fig = make_subplots(rows=3, cols=1,
                          subplot_titles=('Цена и скользящие средние', 'RSI', 'MACD'),
                          vertical_spacing=0.08,
                          row_heights=[0.5, 0.25, 0.25])
        
        # Цена и SMA
        fig.add_trace(
            go.Scatter(x=data.index, y=data['Close'], name='Close',
                      line=dict(color='#ffffff')),
            row=1, col=1
        )
        
        if 'SMA_20' in data.columns:
            fig.add_trace(
                go.Scatter(x=data.index, y=data['SMA_20'], name='SMA 20',
                          line=dict(color='#007acc')),
                row=1, col=1
            )
        
        if 'SMA_50' in data.columns:
            fig.add_trace(
                go.Scatter(x=data.index, y=data['SMA_50'], name='SMA 50',
                          line=dict(color='#FFCC02')),
                row=1, col=1
            )
        
        # RSI
        if 'RSI' in data.columns:
            fig.add_trace(
                go.Scatter(x=data.index, y=data['RSI'], name='RSI',
                          line=dict(color='#4EC9B0')),
                row=2, col=1
            )
            
            # Уровни RSI
            fig.add_hline(y=70, line_dash="dash", line_color="red", row=2, col=1)
            fig.add_hline(y=30, line_dash="dash", line_color="green", row=2, col=1)
        
        # MACD
        if all(col in data.columns for col in ['MACD', 'MACD_Signal']):
            fig.add_trace(
                go.Scatter(x=data.index, y=data['MACD'], name='MACD',
                          line=dict(color='#ffffff')),
                row=3, col=1
            )
            
            fig.add_trace(
                go.Scatter(x=data.index, y=data['MACD_Signal'], name='Signal',
                          line=dict(color='#007acc')),
                row=3, col=1
            )
        
        fig.update_layout(height=800, template=self.theme.plotly_template['layout'])
        return fig
    
    def create_performance_dashboard(self, evaluation_results: Dict) -> go.Figure:
        """Создание дашборда с метриками производительности"""
        
        metrics = evaluation_results.get('metrics', {})
        
        # Создание индикаторов для ключевых метрик
        fig = make_subplots(
            rows=2, cols=2,
            specs=[[{"type": "indicator"}, {"type": "indicator"}],
                   [{"type": "indicator"}, {"type": "bar"}]],
            subplot_titles=('MAE', 'RMSE', 'MAPE', 'Точность направления')
        )
        
        # MAE индикатор
        mae_value = metrics.get('mae', 0)
        fig.add_trace(
            go.Indicator(
                mode="number+delta",
                value=mae_value,
                title={"text": "MAE"},
                number={'prefix': "$", 'valueformat': ".2f"},
                domain={'row': 0, 'column': 0}
            ),
            row=1, col=1
        )
        
        # RMSE индикатор
        rmse_value = metrics.get('rmse', 0)
        fig.add_trace(
            go.Indicator(
                mode="number+delta",
                value=rmse_value,
                title={"text": "RMSE"},
                number={'prefix': "$", 'valueformat': ".2f"},
                domain={'row': 0, 'column': 1}
            ),
            row=1, col=2
        )
        
        # MAPE индикатор
        mape_value = metrics.get('mape', 0)
        fig.add_trace(
            go.Indicator(
                mode="number+delta",
                value=mape_value,
                title={"text": "MAPE"},
                number={'suffix': "%", 'valueformat': ".1f"},
                domain={'row': 1, 'column': 0}
            ),
            row=2, col=1
        )
        
        # Точность направления
        direction_acc = metrics.get('direction_accuracy', 0)
        fig.add_trace(
            go.Bar(x=['Точность направления'], y=[direction_acc],
                  text=[f'{direction_acc:.1f}%'], textposition='auto',
                  marker_color=['#4EC9B0']),
            row=2, col=2
        )
        
        fig.update_layout(
            height=400,
            template=self.theme.plotly_template['layout'],
            title="Метрики производительности модели"
        )
        
        return fig

class DataQualityVisualizer:
    """Класс для визуализации качества данных"""
    
    def __init__(self, theme: DarkTheme):
        self.theme = theme
    
    def create_data_quality_report(self, data: pd.DataFrame, 
                                 validation_results: Dict) -> go.Figure:
        """Создание отчета о качестве данных"""
        
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=('Распределение цен', 'Объемы торгов',
                          'Пропуски в данных', 'Валидация качества'),
            specs=[[{"type": "histogram"}, {"type": "histogram"}],
                   [{"type": "heatmap"}, {"type": "indicator"}]]
        )
        
        # Распределение цен
        fig.add_trace(
            go.Histogram(x=data['Close'], name='Распределение цен',
                        marker_color=self.theme.colors['accent']),
            row=1, col=1
        )
        
        # Распределение объемов
        fig.add_trace(
            go.Histogram(x=data['Volume'], name='Распределение объемов',
                        marker_color=self.theme.colors['success']),
            row=1, col=2
        )
        
        # Heatmap пропусков
        missing_data = data.isnull().astype(int)
        fig.add_trace(
            go.Heatmap(z=missing_data.values,
                      x=missing_data.columns,
                      y=missing_data.index.strftime('%Y-%m-%d'),
                      colorscale=['#4EC9B0', '#F44747'],
                      showscale=False),
            row=2, col=1
        )
        
        # Индикатор качества данных
        is_valid = validation_results.get('is_valid', False)
        fig.add_trace(
            go.Indicator(
                mode="gauge+number",
                value=100 if is_valid else 30,
                title={"text": "Качество данных"},
                gauge={
                    'axis': {'range': [None, 100]},
                    'bar': {'color': self.theme.colors['success'] if is_valid else self.theme.colors['error']},
                    'steps': [
                        {'range': [0, 50], 'color': self.theme.colors['error']},
                        {'range': [50, 80], 'color': self.theme.colors['warning']},
                        {'range': [80, 100], 'color': self.theme.colors['success']}
                    ]
                }
            ),
            row=2, col=2
        )
        
        fig.update_layout(height=600, template=self.theme.plotly_template['layout'])
        return fig

class VisualizationEngine:
    """Основной класс движка визуализации"""
    
    def __init__(self):
        self.theme = DarkTheme()
        self.training_viz = TrainingVisualizer(self.theme)
        self.forecast_viz = ForecastVisualizer(self.theme)
        self.quality_viz = DataQualityVisualizer(self.theme)
    
    def get_theme_colors(self) -> Dict:
        """Получение цветов темы для использования в GUI"""
        return self.theme.colors

# Тестовые примеры использования
if __name__ == "__main__":
    # Инициализация движка визуализации
    viz_engine = VisualizationEngine()
    
    print("Движок визуализации инициализирован")
    print("Цвета темы:", viz_engine.get_theme_colors())
    
    # Пример создания тестовых данных
    dates = pd.date_range('2023-01-01', periods=100, freq='D')
    test_data = pd.DataFrame({
        'Close': np.random.normal(100, 10, 100).cumsum(),
        'Volume': np.random.randint(1000000, 5000000, 100),
        'SMA_20': np.random.normal(100, 5, 100).cumsum(),
        'RSI': np.random.uniform(20, 80, 100)
    }, index=dates)
    
    # Пример прогноза
    forecast_dates = pd.date_range('2024-01-01', periods=5, freq='D')
    forecast_example = {
        'symbol': 'TEST',
        'forecast_dates': forecast_dates,
        'predictions': [150, 152, 155, 153, 158],
        'confidence_intervals': [(148, 152), (150, 154), (152, 158), (150, 156), (155, 161)]
    }
    
    # Создание графика прогноза
    fig = viz_engine.forecast_viz.create_forecast_plot(test_data, forecast_example)
    print("График прогноза создан")