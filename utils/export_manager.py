"""
МОДУЛЬ EXPORT_MANAGER.PY - ИСПРАВЛЕННАЯ ВЕРСИЯ
"""
import pandas as pd
import numpy as np
import json
import csv
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import io
import base64

# Для PDF экспорта
try:
    from reportlab.lib.pagesizes import A4, letter
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    from reportlab.lib.units import inch
    from reportlab.graphics.shapes import Drawing
    from reportlab.graphics.charts.lineplots import LinePlot
    from reportlab.graphics import renderPDF
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False

# Для HTML экспорта
try:
    import plotly.graph_objects as go
    import plotly.offline as pyo
    HTML_SUPPORT = True
except ImportError:
    HTML_SUPPORT = False

class PDFExporter:
    """Класс для экспорта в PDF формат"""
    
    def __init__(self, theme_colors: Dict):
        self.theme_colors = theme_colors
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Настройка кастомных стилей для PDF"""
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            textColor=colors.HexColor(self.theme_colors['accent'])
        ))
        
        self.styles.add(ParagraphStyle(
            name='CustomHeading',
            parent=self.styles['Heading2'],
            fontSize=12,
            spaceAfter=12,
            textColor=colors.HexColor(self.theme_colors['text'])
        ))
        
        self.styles.add(ParagraphStyle(
            name='CustomBody',
            parent=self.styles['BodyText'],
            fontSize=10,
            textColor=colors.HexColor(self.theme_colors['text_secondary'])
        ))
    
    def export_forecast_report(self, forecast_data: Dict, historical_data: pd.DataFrame,
                             company_info: Dict, filepath: str) -> bool:
        """Экспорт полного отчета о прогнозе в PDF"""
        
        if not PDF_SUPPORT:
            return False
        
        try:
            doc = SimpleDocTemplate(
                filepath,
                pagesize=A4,
                rightMargin=72,
                leftMargin=72,
                topMargin=72,
                bottomMargin=18
            )
            
            story = []
            
            # Заголовок отчета
            title_text = f"Отчет прогноза акций - {forecast_data.get('symbol', '')}"
            story.append(Paragraph(title_text, self.styles['CustomTitle']))
            story.append(Spacer(1, 12))
            
            # Информация о компании
            story.append(Paragraph("Информация о компании", self.styles['CustomHeading']))
            company_table = self._create_company_info_table(company_info)
            story.append(company_table)
            story.append(Spacer(1, 12))
            
            # Сводка прогноза
            story.append(Paragraph("Сводка прогноза", self.styles['CustomHeading']))
            forecast_table = self._create_forecast_summary_table(forecast_data)
            story.append(forecast_table)
            story.append(Spacer(1, 12))
            
            # Детальный прогноз
            story.append(Paragraph("Детальный прогноз", self.styles['CustomHeading']))
            detailed_table = self._create_detailed_forecast_table(forecast_data)
            story.append(detailed_table)
            story.append(Spacer(1, 12))
            
            # Ключевые метрики
            if 'metrics' in forecast_data:
                story.append(Paragraph("Метрики производительности", self.styles['CustomHeading']))
                metrics_table = self._create_metrics_table(forecast_data['metrics'])
                story.append(metrics_table)
                story.append(Spacer(1, 12))
            
            # Исторические данные (выборочно)
            story.append(Paragraph("Исторические данные (последние 10 дней)", self.styles['CustomHeading']))
            history_table = self._create_history_table(historical_data.tail(10))
            story.append(history_table)
            
            # Создание PDF
            doc.build(story)
            return True
            
        except Exception as e:
            print(f"Ошибка при экспорте в PDF: {e}")
            return False

    def export_training_report(self, model_metadata: Dict, training_history: Dict,
                             evaluation_metrics: Dict, filepath: str) -> bool:
        """Экспорт отчета об обучении модели в PDF"""
        
        if not PDF_SUPPORT:
            return False
        
        try:
            doc = SimpleDocTemplate(
                filepath,
                pagesize=A4,
                rightMargin=72,
                leftMargin=72,
                topMargin=72,
                bottomMargin=18
            )
            
            story = []
            
            # Заголовок отчета
            title_text = f"Отчет об обучении модели - {model_metadata.get('symbol', '')}"
            story.append(Paragraph(title_text, self.styles['CustomTitle']))
            story.append(Spacer(1, 12))
            
            # Информация о модели
            story.append(Paragraph("Информация о модели", self.styles['CustomHeading']))
            model_table = self._create_model_info_table(model_metadata)
            story.append(model_table)
            story.append(Spacer(1, 12))
            
            # Метрики оценки
            story.append(Paragraph("Метрики оценки", self.styles['CustomHeading']))
            metrics_table = self._create_training_metrics_table(evaluation_metrics)
            story.append(metrics_table)
            story.append(Spacer(1, 12))
            
            # История обучения
            if training_history:
                story.append(Paragraph("История обучения", self.styles['CustomHeading']))
                training_table = self._create_training_history_table(training_history)
                story.append(training_table)
                story.append(Spacer(1, 12))
            
            # Архитектура модели
            if 'model_architecture' in model_metadata:
                story.append(Paragraph("Архитектура модели", self.styles['CustomHeading']))
                arch_text = model_metadata['model_architecture']
                story.append(Paragraph(arch_text, self.styles['CustomBody']))
            
            # Создание PDF
            doc.build(story)
            return True
            
        except Exception as e:
            print(f"Ошибка при экспорте отчета обучения: {e}")
            return False
    
    def _create_model_info_table(self, model_metadata: Dict) -> Table:
        """Создание таблицы с информацией о модели"""
        data = [
            ['Параметр', 'Значение'],
            ['Символ', model_metadata.get('symbol', 'Неизвестно')],
            ['Версия модели', model_metadata.get('version_id', 'Неизвестно')],
            ['Дата создания', model_metadata.get('created_date', 'Неизвестно')],
            ['Алгоритм', model_metadata.get('algorithm', 'Неизвестно')],
            ['Количество эпох', str(model_metadata.get('epochs', 'Неизвестно'))],
            ['Размер батча', str(model_metadata.get('batch_size', 'Неизвестно'))],
        ]
        
        table = Table(data, colWidths=[2*inch, 3*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor(self.theme_colors['accent'])),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor(self.theme_colors['panel'])),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        return table
    
    def _create_training_metrics_table(self, metrics: Dict) -> Table:
        """Создание таблицы с метриками обучения"""
        data = [['Метрика', 'Значение']]
        
        metric_translations = {
            'loss': 'Функция потерь',
            'accuracy': 'Точность',
            'val_loss': 'Валидационные потери',
            'val_accuracy': 'Валидационная точность',
            'mae': 'Средняя абсолютная ошибка',
            'mse': 'Средняя квадратичная ошибка',
            'rmse': 'Среднеквадратичное отклонение',
            'mape': 'Средняя абсолютная ошибка в процентах',
            'r2': 'Коэффициент детерминации'
        }
        
        for key, value in metrics.items():
            display_name = metric_translations.get(key, key)
            if isinstance(value, (int, float)):
                if key in ['mape']:
                    data.append([display_name, f"{value:.2f}%"])
                elif key in ['loss', 'mse', 'mae', 'rmse', 'val_loss']:
                    data.append([display_name, f"{value:.4f}"])
                elif key in ['accuracy', 'val_accuracy', 'r2']:
                    data.append([display_name, f"{value:.3f}"])
                else:
                    data.append([display_name, f"{value:.2f}"])
            else:
                data.append([display_name, str(value)])
        
        table = Table(data, colWidths=[2.5*inch, 2.5*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor(self.theme_colors['accent'])),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor(self.theme_colors['panel'])),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        return table
    
    def _create_training_history_table(self, training_history: Dict) -> Table:
        """Создание таблицы с историей обучения"""
        if not training_history:
            return Table([['Нет данных истории обучения']])
        
        data = [['Эпоха', 'Потери', 'Точность', 'Валидационные потери', 'Валидационная точность']]
        
        # Берем только каждую 5-ю эпоху для компактности
        epochs = list(training_history.keys())
        sample_epochs = epochs[::max(1, len(epochs)//10)]
        
        for epoch in sample_epochs:
            history = training_history[epoch]
            data.append([
                str(epoch),
                f"{history.get('loss', 0):.4f}",
                f"{history.get('accuracy', 0):.3f}",
                f"{history.get('val_loss', 0):.4f}",
                f"{history.get('val_accuracy', 0):.3f}"
            ])
        
        table = Table(data, colWidths=[0.8*inch, 1*inch, 1*inch, 1.2*inch, 1.2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor(self.theme_colors['accent'])),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 7),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor(self.theme_colors['panel'])),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        return table
    
    def _create_company_info_table(self, company_info: Dict) -> Table:
        """Создание таблицы с информацией о компании"""
        data = [
            ['Параметр', 'Значение'],
            ['Название', company_info.get('name', 'Неизвестно')],
            ['Сектор', company_info.get('sector', 'Неизвестно')],
            ['Индустрия', company_info.get('industry', 'Неизвестно')],
            ['Рыночная капитализация', f"${company_info.get('marketCap', 0):,}"],
        ]
        
        table = Table(data, colWidths=[2*inch, 3*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor(self.theme_colors['accent'])),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor(self.theme_colors['panel'])),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        return table
    
    def _create_forecast_summary_table(self, forecast_data: Dict) -> Table:
        """Создание таблицы со сводкой прогноза"""
        predictions = forecast_data.get('predictions', [])
        
        if not predictions:
            data = [['Нет данных прогноза']]
            table = Table(data)
            return table
        
        current_price = forecast_data.get('current_price', "N/A")
        
        data = [
            ['Параметр', 'Значение'],
            ['Текущая цена', f"${current_price}" if current_price != "N/A" else "N/A"],
            ['Прогноз на завтра', f"${predictions[0]:.2f}" if predictions else "N/A"],
            ['Период прогноза', f"{len(predictions)} дней"],
            ['Уровень доверия', f"{forecast_data.get('confidence_level', 0.95) * 100}%"],
        ]
        
        table = Table(data, colWidths=[2*inch, 3*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor(self.theme_colors['accent'])),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor(self.theme_colors['panel'])),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        return table
    
    def _create_detailed_forecast_table(self, forecast_data: Dict) -> Table:
        """Создание таблицы с детальным прогнозом"""
        dates = forecast_data.get('forecast_dates', [])
        predictions = forecast_data.get('predictions', [])
        confidence_intervals = forecast_data.get('confidence_intervals', [])
        
        if not predictions:
            return Table([['Нет данных']])
        
        data = [['Дата', 'Прогноз', 'Доверительный интервал']]
        
        for i, (date, pred, ci) in enumerate(zip(dates, predictions, confidence_intervals)):
            date_str = date.strftime('%Y-%m-%d') if hasattr(date, 'strftime') else str(date)
            ci_str = f"${ci[0]:.2f} - ${ci[1]:.2f}" if ci and len(ci) == 2 else "N/A"
            data.append([date_str, f"${pred:.2f}", ci_str])
        
        table = Table(data, colWidths=[1.5*inch, 1.5*inch, 2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor(self.theme_colors['accent'])),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor(self.theme_colors['panel'])),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 0), (-1, -1), 8)
        ]))
        
        return table
    
    def _create_metrics_table(self, metrics: Dict) -> Table:
        """Создание таблицы с метриками"""
        data = [['Метрика', 'Значение']]
        
        for key, value in metrics.items():
            if key == 'mape':
                data.append([key.upper(), f"{value:.2f}%"])
            elif key in ['mae', 'mse', 'rmse']:
                data.append([key.upper(), f"${value:.2f}"])
            else:
                data.append([key.upper(), f"{value:.2f}"])
        
        table = Table(data, colWidths=[2*inch, 2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor(self.theme_colors['accent'])),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor(self.theme_colors['panel'])),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        return table
    
    def _create_history_table(self, historical_data: pd.DataFrame) -> Table:
        """Создание таблицы с историческими данными"""
        if historical_data.empty:
            return Table([['Нет исторических данных']])
        
        data = [['Дата', 'Цена', 'Объем']]
        
        for date, row in historical_data.iterrows():
            date_str = date.strftime('%Y-%m-%d') if hasattr(date, 'strftime') else str(date)
            data.append([
                date_str,
                f"${row['Close']:.2f}" if 'Close' in row else 'N/A',
                f"{row['Volume']:,}" if 'Volume' in row else 'N/A'
            ])
        
        table = Table(data, colWidths=[1.5*inch, 1.5*inch, 2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor(self.theme_colors['accent'])),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor(self.theme_colors['panel'])),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 0), (-1, -1), 7)
        ]))
        
        return table

class HTMLExporter:
    """Класс для экспорта в HTML формат с интерактивными графиками"""
    
    def __init__(self, theme_colors: Dict):
        self.theme_colors = theme_colors
    
    def export_forecast_report(self, forecast_data: Dict, historical_data: pd.DataFrame,
                             company_info: Dict, filepath: str) -> bool:
        """Экспорт интерактивного отчета в HTML"""
        
        if not HTML_SUPPORT:
            return False
        
        try:
            # Создание интерактивного графика
            fig = self._create_interactive_chart(forecast_data, historical_data)
            
            # Генерация HTML контента
            html_content = self._generate_html_content(forecast_data, historical_data, company_info, fig)
            
            # Сохранение файла
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            return True
            
        except Exception as e:
            print(f"Ошибка при экспорте в HTML: {e}")
            return False
    
    def _create_interactive_chart(self, forecast_data: Dict, historical_data: pd.DataFrame) -> go.Figure:
        """Создание интерактивного графика с историей и прогнозом"""
        
        fig = go.Figure()
        
        # Добавление исторических данных
        if not historical_data.empty and 'Close' in historical_data.columns:
            fig.add_trace(go.Scatter(
                x=historical_data.index,
                y=historical_data['Close'],
                mode='lines',
                name='Исторические данные',
                line=dict(color='#007ACC', width=2)
            ))
        
        # Добавление прогноза
        dates = forecast_data.get('forecast_dates', [])
        predictions = forecast_data.get('predictions', [])
        confidence_intervals = forecast_data.get('confidence_intervals', [])
        
        if predictions and dates:
            # Основной прогноз
            fig.add_trace(go.Scatter(
                x=dates,
                y=predictions,
                mode='lines+markers',
                name='Прогноз',
                line=dict(color='#FF6B6B', width=3, dash='dot'),
                marker=dict(size=6)
            ))
            
            # Доверительные интервалы
            if confidence_intervals and len(confidence_intervals) == len(predictions):
                lower_bounds = [ci[0] for ci in confidence_intervals]
                upper_bounds = [ci[1] for ci in confidence_intervals]
                
                fig.add_trace(go.Scatter(
                    x=dates + dates[::-1],
                    y=upper_bounds + lower_bounds[::-1],
                    fill='toself',
                    fillcolor='rgba(255, 107, 107, 0.2)',
                    line=dict(color='rgba(255, 255, 255, 0)'),
                    name='Доверительный интервал',
                    showlegend=True
                ))
        
        # Настройка layout
        fig.update_layout(
            title=f"Прогноз цен акций - {forecast_data.get('symbol', '')}",
            xaxis_title="Дата",
            yaxis_title="Цена ($)",
            template="plotly_dark",
            hovermode='x unified',
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )
        
        return fig
    
    def _generate_html_content(self, forecast_data: Dict, historical_data: pd.DataFrame,
                             company_info: Dict, fig: go.Figure) -> str:
        """Генерация полного HTML контента"""
        
        # Генерация графика
        plot_html = pyo.plot(fig, output_type='div', include_plotlyjs=True)
        
        # Основной HTML шаблон
        html_template = f"""
        <!DOCTYPE html>
        <html lang="ru">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Отчет прогноза - {forecast_data.get('symbol', '')}</title>
            <style>
                body {{
                    font-family: 'Segoe UI', Arial, sans-serif;
                    margin: 0;
                    padding: 20px;
                    background-color: {self.theme_colors['background']};
                    color: {self.theme_colors['text']};
                }}
                .container {{
                    max-width: 1200px;
                    margin: 0 auto;
                    background-color: {self.theme_colors['panel']};
                    border-radius: 10px;
                    padding: 30px;
                    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
                }}
                .header {{
                    text-align: center;
                    margin-bottom: 30px;
                    border-bottom: 2px solid {self.theme_colors['accent']};
                    padding-bottom: 20px;
                }}
                .header h1 {{
                    color: {self.theme_colors['accent']};
                    margin: 0;
                }}
                .section {{
                    margin-bottom: 30px;
                }}
                .section h2 {{
                    color: {self.theme_colors['accent']};
                    border-left: 4px solid {self.theme_colors['accent']};
                    padding-left: 10px;
                }}
                .metrics-grid {{
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                    gap: 15px;
                    margin-bottom: 20px;
                }}
                .metric-card {{
                    background: rgba(255, 255, 255, 0.05);
                    padding: 15px;
                    border-radius: 8px;
                    text-align: center;
                }}
                .metric-value {{
                    font-size: 24px;
                    font-weight: bold;
                    color: {self.theme_colors['accent']};
                }}
                .forecast-table {{
                    width: 100%;
                    border-collapse: collapse;
                    margin: 20px 0;
                }}
                .forecast-table th,
                .forecast-table td {{
                    padding: 12px;
                    text-align: left;
                    border-bottom: 1px solid rgba(255, 255, 255, 0.1);
                }}
                .forecast-table th {{
                    background-color: {self.theme_colors['accent']};
                    color: white;
                }}
                .company-info {{
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                    gap: 15px;
                }}
                .info-item {{
                    display: flex;
                    justify-content: space-between;
                    padding: 8px 0;
                    border-bottom: 1px solid rgba(255, 255, 255, 0.1);
                }}
                .timestamp {{
                    text-align: center;
                    color: {self.theme_colors['text_secondary']};
                    font-style: italic;
                    margin-top: 30px;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>📈 Отчет прогноза акций</h1>
                    <h2>{company_info.get('name', '')} ({forecast_data.get('symbol', '')})</h2>
                    <p>Сгенерировано: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                </div>
                
                <div class="section">
                    <h2>📊 Интерактивный график</h2>
                    {plot_html}
                </div>
                
                <div class="section">
                    <h2>🎯 Ключевые метрики</h2>
                    <div class="metrics-grid">
                        {self._generate_metrics_html(forecast_data.get('metrics', {}))}
                    </div>
                </div>
                
                <div class="section">
                    <h2>📋 Детальный прогноз</h2>
                    {self._generate_forecast_table_html(forecast_data)}
                </div>
                
                <div class="section">
                    <h2>🏢 Информация о компании</h2>
                    <div class="company-info">
                        {self._generate_company_info_html(company_info)}
                    </div>
                </div>
                
                <div class="timestamp">
                    Отчет сгенерирован автоматически системой прогнозирования акций
                </div>
            </div>
        </body>
        </html>
        """
        
        return html_template
    
    def _generate_metrics_html(self, metrics: Dict) -> str:
        """Генерация HTML для метрик"""
        metrics_html = ""
        metric_descriptions = {
            'mape': 'Средняя ошибка',
            'mae': 'Средняя абсолютная ошибка',
            'rmse': 'Среднеквадратичная ошибка',
            'r2': 'Коэффициент детерминации'
        }
        
        for key, value in metrics.items():
            if key in metric_descriptions:
                display_value = f"{value:.2f}%" if key == 'mape' else f"{value:.4f}"
                metrics_html += f"""
                <div class="metric-card">
                    <div class="metric-value">{display_value}</div>
                    <div>{metric_descriptions[key]}</div>
                </div>
                """
        
        return metrics_html
    
    def _generate_forecast_table_html(self, forecast_data: Dict) -> str:
        """Генерация HTML таблицы с прогнозом"""
        dates = forecast_data.get('forecast_dates', [])
        predictions = forecast_data.get('predictions', [])
        confidence_intervals = forecast_data.get('confidence_intervals', [])
        
        if not predictions:
            return "<p>Нет данных прогноза</p>"
        
        table_rows = ""
        for i, (date, pred, ci) in enumerate(zip(dates, predictions, confidence_intervals)):
            date_str = date.strftime('%Y-%m-%d') if hasattr(date, 'strftime') else str(date)
            ci_str = f"${ci[0]:.2f} - ${ci[1]:.2f}" if ci and len(ci) == 2 else "N/A"
            table_rows += f"""
            <tr>
                <td>{date_str}</td>
                <td>${pred:.2f}</td>
                <td>{ci_str}</td>
            </tr>
            """
        
        return f"""
        <table class="forecast-table">
            <thead>
                <tr>
                    <th>Дата</th>
                    <th>Прогноз</th>
                    <th>Доверительный интервал</th>
                </tr>
            </thead>
            <tbody>
                {table_rows}
            </tbody>
        </table>
        """
    
    def _generate_company_info_html(self, company_info: Dict) -> str:
        """Генерация HTML для информации о компании"""
        info_items = {
            'Название': company_info.get('name', 'Неизвестно'),
            'Сектор': company_info.get('sector', 'Неизвестно'),
            'Индустрия': company_info.get('industry', 'Неизвестно'),
            'Рыночная капитализация': f"${company_info.get('marketCap', 0):,}",
            'Валюта': company_info.get('currency', 'USD')
        }
        
        info_html = ""
        for key, value in info_items.items():
            info_html += f"""
            <div class="info-item">
                <span>{key}:</span>
                <span>{value}</span>
            </div>
            """
        
        return info_html

class ExcelExporter:
    """Класс для экспорта в Excel формат"""
    
    def __init__(self):
        self.supported_formats = ['.xlsx', '.xls']
    
    def export_forecast_data(self, forecast_data: Dict, historical_data: pd.DataFrame,
                           company_info: Dict, filepath: str) -> bool:
        """Экспорт данных прогноза в Excel"""
        
        try:
            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                
                # Лист с прогнозом
                forecast_df = self._prepare_forecast_dataframe(forecast_data)
                forecast_df.to_excel(writer, sheet_name='Прогноз', index=False)
                
                # Лист с историческими данными
                if not historical_data.empty:
                    historical_data.reset_index(inplace=True)
                    historical_data.rename(columns={'index': 'Date'}, inplace=True)
                    historical_data.to_excel(writer, sheet_name='Исторические данные', index=False)
                
                # Лист с метриками
                metrics_df = self._prepare_metrics_dataframe(forecast_data)
                metrics_df.to_excel(writer, sheet_name='Метрики', index=False)
                
                # Лист с информацией о компании
                company_df = self._prepare_company_dataframe(company_info)
                company_df.to_excel(writer, sheet_name='Информация о компании', index=False)
            
            return True
            
        except Exception as e:
            print(f"Ошибка при экспорте в Excel: {e}")
            return False

    def export_training_data(self, model_metadata: Dict, training_history: Dict,
                           evaluation_metrics: Dict, filepath: str) -> bool:
        """Экспорт данных обучения в Excel"""
        
        try:
            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                
                # Лист с метаданными модели
                metadata_df = self._prepare_model_metadata_dataframe(model_metadata)
                metadata_df.to_excel(writer, sheet_name='Метаданные модели', index=False)
                
                # Лист с метриками оценки
                metrics_df = self._prepare_evaluation_metrics_dataframe(evaluation_metrics)
                metrics_df.to_excel(writer, sheet_name='Метрики оценки', index=False)
                
                # Лист с историей обучения
                if training_history:
                    history_df = self._prepare_training_history_dataframe(training_history)
                    history_df.to_excel(writer, sheet_name='История обучения', index=False)
            
            return True
            
        except Exception as e:
            print(f"Ошибка при экспорте данных обучения: {e}")
            return False
    
    def _prepare_model_metadata_dataframe(self, model_metadata: Dict) -> pd.DataFrame:
        """Подготовка DataFrame с метаданными модели"""
        data = {
            'Parameter': [
                'Symbol', 'Version ID', 'Created Date', 'Algorithm', 
                'Epochs', 'Batch Size', 'Input Features', 'Output Features'
            ],
            'Value': [
                model_metadata.get('symbol', ''),
                model_metadata.get('version_id', ''),
                model_metadata.get('created_date', ''),
                model_metadata.get('algorithm', ''),
                model_metadata.get('epochs', ''),
                model_metadata.get('batch_size', ''),
                model_metadata.get('input_features', ''),
                model_metadata.get('output_features', '')
            ]
        }
        return pd.DataFrame(data)
    
    def _prepare_evaluation_metrics_dataframe(self, metrics: Dict) -> pd.DataFrame:
        """Подготовка DataFrame с метриками оценки"""
        data = {
            'Metric': list(metrics.keys()),
            'Value': list(metrics.values())
        }
        return pd.DataFrame(data)
    
    def _prepare_training_history_dataframe(self, training_history: Dict) -> pd.DataFrame:
        """Подготовка DataFrame с историей обучения"""
        epochs = []
        losses = []
        accuracies = []
        val_losses = []
        val_accuracies = []
        
        for epoch, history in training_history.items():
            epochs.append(epoch)
            losses.append(history.get('loss', 0))
            accuracies.append(history.get('accuracy', 0))
            val_losses.append(history.get('val_loss', 0))
            val_accuracies.append(history.get('val_accuracy', 0))
        
        data = {
            'Epoch': epochs,
            'Loss': losses,
            'Accuracy': accuracies,
            'Validation Loss': val_losses,
            'Validation Accuracy': val_accuracies
        }
        
        return pd.DataFrame(data)
    
    def _prepare_forecast_dataframe(self, forecast_data: Dict) -> pd.DataFrame:
        """Подготовка DataFrame с данными прогноза"""
        dates = forecast_data.get('forecast_dates', [])
        predictions = forecast_data.get('predictions', [])
        confidence_intervals = forecast_data.get('confidence_intervals', [])
        
        data = {
            'Date': [date.strftime('%Y-%m-%d') if hasattr(date, 'strftime') else str(date) 
                    for date in dates],
            'Predicted_Price': predictions,
            'Confidence_Lower': [ci[0] for ci in confidence_intervals],
            'Confidence_Upper': [ci[1] for ci in confidence_intervals]
        }
        
        return pd.DataFrame(data)
    
    def _prepare_metrics_dataframe(self, forecast_data: Dict) -> pd.DataFrame:
        """Подготовка DataFrame с метриками"""
        metrics = forecast_data.get('metrics', {})
        data = {
            'Metric': list(metrics.keys()),
            'Value': list(metrics.values())
        }
        return pd.DataFrame(data)
    
    def _prepare_company_dataframe(self, company_info: Dict) -> pd.DataFrame:
        """Подготовка DataFrame с информацией о компании"""
        data = {
            'Parameter': ['Name', 'Sector', 'Industry', 'Market Cap', 'Currency'],
            'Value': [
                company_info.get('name', ''),
                company_info.get('sector', ''),
                company_info.get('industry', ''),
                company_info.get('marketCap', ''),
                company_info.get('currency', 'USD')
            ]
        }
        return pd.DataFrame(data)

class CSVExporter:
    """Класс для экспорта в CSV формат"""
    
    def export_forecast_data(self, forecast_data: Dict, filepath: str) -> bool:
        """Экспорт данных прогноза в CSV"""
        
        try:
            df = self._prepare_forecast_dataframe(forecast_data)
            df.to_csv(filepath, index=False, encoding='utf-8')
            return True
            
        except Exception as e:
            print(f"Ошибка при экспорте в CSV: {e}")
            return False

    def export_training_data(self, model_metadata: Dict, training_history: Dict,
                           evaluation_metrics: Dict, filepath: str) -> bool:
        """Экспорт данных обучения в CSV"""
        
        try:
            # Экспорт метрик оценки
            metrics_df = pd.DataFrame({
                'Metric': list(evaluation_metrics.keys()),
                'Value': list(evaluation_metrics.values())
            })
            metrics_df.to_csv(filepath.replace('.csv', '_metrics.csv'), index=False, encoding='utf-8')
            
            # Экспорт истории обучения
            if training_history:
                history_data = []
                for epoch, history in training_history.items():
                    history_data.append({
                        'Epoch': epoch,
                        'Loss': history.get('loss', 0),
                        'Accuracy': history.get('accuracy', 0),
                        'Validation_Loss': history.get('val_loss', 0),
                        'Validation_Accuracy': history.get('val_accuracy', 0)
                    })
                
                history_df = pd.DataFrame(history_data)
                history_df.to_csv(filepath.replace('.csv', '_history.csv'), index=False, encoding='utf-8')
            
            return True
            
        except Exception as e:
            print(f"Ошибка при экспорте данных обучения: {e}")
            return False
    
    def _prepare_forecast_dataframe(self, forecast_data: Dict) -> pd.DataFrame:
        """Подготовка DataFrame для CSV экспорта"""
        dates = forecast_data.get('forecast_dates', [])
        predictions = forecast_data.get('predictions', [])
        confidence_intervals = forecast_data.get('confidence_intervals', [])
        
        data = {
            'date': [date.strftime('%Y-%m-%d') if hasattr(date, 'strftime') else str(date) 
                    for date in dates],
            'predicted_price': predictions,
            'confidence_lower': [ci[0] for ci in confidence_intervals],
            'confidence_upper': [ci[1] for ci in confidence_intervals],
            'symbol': forecast_data.get('symbol', ''),
            'model_version': forecast_data.get('model_version', ''),
            'generated_at': forecast_data.get('generated_at', datetime.now())
        }
        
        return pd.DataFrame(data)

class JSONExporter:
    """Класс для экспорта в JSON формат"""
    
    def export_forecast_data(self, forecast_data: Dict, filepath: str) -> bool:
        """Экспорт данных прогноза в JSON"""
        
        try:
            # Сериализация данных
            export_data = self._prepare_export_data(forecast_data)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2, default=str)
            
            return True
            
        except Exception as e:
            print(f"Ошибка при экспорте в JSON: {e}")
            return False

    def export_training_data(self, model_metadata: Dict, training_history: Dict,
                           evaluation_metrics: Dict, filepath: str) -> bool:
        """Экспорт данных обучения в JSON"""
        
        try:
            export_data = {
                'model_metadata': model_metadata,
                'evaluation_metrics': evaluation_metrics,
                'training_history': training_history,
                'export_timestamp': datetime.now().isoformat()
            }
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2, default=str)
            
            return True
            
        except Exception as e:
            print(f"Ошибка при экспорте данных обучения: {e}")
            return False
    
    def _prepare_export_data(self, forecast_data: Dict) -> Dict:
        """Подготовка данных для JSON экспорта"""
        return {
            'metadata': {
                'symbol': forecast_data.get('symbol'),
                'model_version': forecast_data.get('model_version'),
                'generated_at': forecast_data.get('generated_at'),
                'confidence_level': forecast_data.get('confidence_level')
            },
            'forecast': [
                {
                    'date': date.strftime('%Y-%m-%d') if hasattr(date, 'strftime') else str(date),
                    'predicted_price': price,
                    'confidence_interval': {
                        'lower': ci[0],
                        'upper': ci[1]
                    }
                }
                for date, price, ci in zip(
                    forecast_data.get('forecast_dates', []),
                    forecast_data.get('predictions', []),
                    forecast_data.get('confidence_intervals', [])
                )
            ],
            'metrics': forecast_data.get('metrics', {})
        }

class ExportManager:
    """Основной класс менеджера экспорта - ИСПРАВЛЕННАЯ ВЕРСИЯ"""
    
    def __init__(self, theme_colors: Dict):
        self.theme_colors = theme_colors
        self.pdf_exporter = PDFExporter(theme_colors) if PDF_SUPPORT else None
        self.html_exporter = HTMLExporter(theme_colors) if HTML_SUPPORT else None
        self.excel_exporter = ExcelExporter()
        self.csv_exporter = CSVExporter()
        self.json_exporter = JSONExporter()
        
        # Создание директории для экспорта
        self.export_dir = Path("exports")
        self.export_dir.mkdir(exist_ok=True)
    
    def export_forecast(self, forecast_data: Dict, historical_data: pd.DataFrame,
                       company_info: Dict, export_format: str, 
                       custom_filename: str = None) -> Dict:
        """Основной метод экспорта прогноза - ИСПРАВЛЕННЫЙ"""
        
        # ВАЖНО: Всегда возвращаем словарь с результатом
        result = {
            'success': False,
            'message': '',
            'filepath': ''
        }
        
        try:
            # Проверяем обязательные данные
            if not forecast_data:
                result['message'] = 'Отсутствуют данные прогноза для экспорта'
                return result
                
            if historical_data is None or historical_data.empty:
                result['message'] = 'Отсутствуют исторические данные для экспорта'
                return result
            
            # Генерация имени файла
            filename = self._generate_filename(
                forecast_data.get('symbol', 'unknown'),
                export_format,
                custom_filename
            )
            
            filepath = self.export_dir / filename
            
            # Выбор экспортера в зависимости от формата
            if export_format.lower() == 'pdf' and self.pdf_exporter:
                success = self.pdf_exporter.export_forecast_report(
                    forecast_data, historical_data, company_info, str(filepath)
                )
                result['message'] = 'PDF отчет успешно экспортирован' if success else 'Ошибка экспорта в PDF'
                result['success'] = success
                
            elif export_format.lower() == 'html' and self.html_exporter:
                success = self.html_exporter.export_forecast_report(
                    forecast_data, historical_data, company_info, str(filepath)
                )
                result['message'] = 'HTML отчет успешно экспортирован' if success else 'Ошибка экспорта в HTML'
                result['success'] = success
                
            elif export_format.lower() in ['xlsx', 'excel']:
                success = self.excel_exporter.export_forecast_data(
                    forecast_data, historical_data, company_info, str(filepath)
                )
                result['message'] = 'Excel файл успешно экспортирован' if success else 'Ошибка экспорта в Excel'
                result['success'] = success
                
            elif export_format.lower() == 'csv':
                success = self.csv_exporter.export_forecast_data(forecast_data, str(filepath))
                result['message'] = 'CSV файл успешно экспортирован' if success else 'Ошибка экспорта в CSV'
                result['success'] = success
                
            elif export_format.lower() == 'json':
                success = self.json_exporter.export_forecast_data(forecast_data, str(filepath))
                result['message'] = 'JSON файл успешно экспортирован' if success else 'Ошибка экспорта в JSON'
                result['success'] = success
                
            else:
                result['message'] = f'Неподдерживаемый формат: {export_format}'
                result['success'] = False
            
            result['filepath'] = str(filepath) if result['success'] else ''
            
        except Exception as e:
            result['message'] = f'Ошибка при экспорте: {str(e)}'
            result['success'] = False
        
        return result  # ВАЖНО: всегда возвращаем result
    
    def export_training_report(self, model_metadata: Dict, training_history: Dict,
                             evaluation_metrics: Dict, export_format: str) -> Dict:
        """Экспорт отчета об обучении модели"""
        
        result = {
            'success': False,
            'message': '',
            'filepath': ''
        }
        
        try:
            # Проверяем обязательные данные
            if not model_metadata:
                result['message'] = 'Отсутствуют метаданные модели для экспорта'
                return result
            
            # Генерация имени файла
            filename = self._generate_training_filename(
                model_metadata.get('symbol', 'unknown'),
                export_format
            )
            
            filepath = self.export_dir / filename
            
            # Выбор экспортера в зависимости от формата
            if export_format.lower() == 'pdf' and self.pdf_exporter:
                success = self.pdf_exporter.export_training_report(
                    model_metadata, training_history, evaluation_metrics, str(filepath)
                )
                result['message'] = 'PDF отчет об обучении успешно экспортирован' if success else 'Ошибка экспорта в PDF'
                result['success'] = success
                
            elif export_format.lower() in ['xlsx', 'excel']:
                success = self.excel_exporter.export_training_data(
                    model_metadata, training_history, evaluation_metrics, str(filepath)
                )
                result['message'] = 'Excel файл с данными обучения успешно экспортирован' if success else 'Ошибка экспорта в Excel'
                result['success'] = success
                
            elif export_format.lower() == 'csv':
                success = self.csv_exporter.export_training_data(
                    model_metadata, training_history, evaluation_metrics, str(filepath)
                )
                result['message'] = 'CSV файлы с данными обучения успешно экспортированы' if success else 'Ошибка экспорта в CSV'
                result['success'] = success
                
            elif export_format.lower() == 'json':
                success = self.json_exporter.export_training_data(
                    model_metadata, training_history, evaluation_metrics, str(filepath)
                )
                result['message'] = 'JSON файл с данными обучения успешно экспортирован' if success else 'Ошибка экспорта в JSON'
                result['success'] = success
                
            else:
                result['message'] = f'Неподдерживаемый формат для отчета обучения: {export_format}'
                result['success'] = False
            
            result['filepath'] = str(filepath) if result['success'] else ''
            
        except Exception as e:
            result['message'] = f'Ошибка при экспорте отчета обучения: {str(e)}'
        
        return result
    
    def _generate_filename(self, symbol: str, export_format: str, 
                          custom_name: str = None) -> str:
        """Генерация имени файла для экспорта"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if custom_name:
            base_name = custom_name
        else:
            base_name = f"{symbol}_forecast_{timestamp}"
        
        # Добавление расширения файла
        format_extensions = {
            'pdf': '.pdf',
            'html': '.html',
            'excel': '.xlsx',
            'xlsx': '.xlsx',
            'csv': '.csv',
            'json': '.json'
        }
        
        extension = format_extensions.get(export_format.lower(), '.txt')
        return f"{base_name}{extension}"
    
    def _generate_training_filename(self, symbol: str, export_format: str) -> str:
        """Генерация имени файла для отчета обучения"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_name = f"{symbol}_training_report_{timestamp}"
        
        # Добавление расширения файла
        format_extensions = {
            'pdf': '.pdf',
            'excel': '.xlsx',
            'xlsx': '.xlsx',
            'csv': '.csv',
            'json': '.json'
        }
        
        extension = format_extensions.get(export_format.lower(), '.txt')
        return f"{base_name}{extension}"
    
    def get_supported_formats(self) -> List[Dict]:
        """Получение списка поддерживаемых форматов экспорта"""
        formats = [
            {'name': 'PDF Report', 'format': 'pdf', 'description': 'Полный отчет в PDF формате'},
            {'name': 'HTML Report', 'format': 'html', 'description': 'Интерактивный отчет в HTML'},
            {'name': 'Excel Workbook', 'format': 'excel', 'description': 'Данные в Excel формате'},
            {'name': 'CSV Data', 'format': 'csv', 'description': 'Данные в CSV формате'},
            {'name': 'JSON Data', 'format': 'json', 'description': 'Данные в JSON формате'}
        ]
        
        # Убираем неподдерживаемые форматы
        if not PDF_SUPPORT:
            formats = [f for f in formats if f['format'] != 'pdf']
        if not HTML_SUPPORT:
            formats = [f for f in formats if f['format'] != 'html']
        
        return formats

# Тестовые примеры использования
if __name__ == "__main__":
    # Тестовые данные для прогноза
    test_forecast = {
        'symbol': 'AAPL',
        'forecast_dates': [datetime.now() for _ in range(5)],
        'predictions': [150.0, 152.5, 155.0, 153.5, 158.0],
        'confidence_intervals': [(148.0, 152.0), (150.0, 155.0), (152.0, 158.0),
                               (150.0, 157.0), (155.0, 161.0)],
        'model_version': 'v1_20240115',
        'confidence_level': 0.95,
        'metrics': {'mae': 1.5, 'rmse': 2.1, 'mape': 1.2},
        'current_price': 149.5
    }
    
    # Тестовые данные для обучения
    test_model_metadata = {
        'symbol': 'AAPL',
        'version_id': 'v1_20240115',
        'created_date': datetime.now(),
        'algorithm': 'LSTM',
        'epochs': 100,
        'batch_size': 32,
        'input_features': 50,
        'output_features': 5,
        'model_architecture': 'LSTM с 2 скрытыми слоями по 50 нейронов'
    }
    
    test_training_history = {
        1: {'loss': 0.5, 'accuracy': 0.8, 'val_loss': 0.6, 'val_accuracy': 0.75},
        10: {'loss': 0.3, 'accuracy': 0.85, 'val_loss': 0.4, 'val_accuracy': 0.8},
        20: {'loss': 0.2, 'accuracy': 0.9, 'val_loss': 0.3, 'val_accuracy': 0.85},
        50: {'loss': 0.1, 'accuracy': 0.95, 'val_loss': 0.2, 'val_accuracy': 0.9},
        100: {'loss': 0.05, 'accuracy': 0.98, 'val_loss': 0.15, 'val_accuracy': 0.92}
    }
    
    test_evaluation_metrics = {
        'loss': 0.15,
        'accuracy': 0.92,
        'mae': 1.2,
        'mse': 2.5,
        'rmse': 1.58,
        'mape': 0.8,
        'r2': 0.95
    }
    
    test_company_info = {
        'name': 'Apple Inc.',
        'sector': 'Technology',
        'industry': 'Consumer Electronics',
        'marketCap': 3000000000000,
        'currency': 'USD'
    }
    
    # Создание менеджера экспорта
    theme_colors = {
        'background': '#1e1e1e',
        'panel': '#2d2d30',
        'text': '#d4d4d4',
        'text_secondary': '#858585',
        'accent': '#007acc'
    }
    
    export_manager = ExportManager(theme_colors)
    
    print("📤 Тестирование экспорта прогнозов:")
    formats_to_test = ['pdf', 'html', 'excel', 'csv', 'json']
    
    for fmt in formats_to_test:
        if (fmt == 'pdf' and not PDF_SUPPORT) or (fmt == 'html' and not HTML_SUPPORT):
            continue
            
        result = export_manager.export_forecast(
            test_forecast, pd.DataFrame(), test_company_info, fmt
        )
        print(f"  📊 Экспорт в {fmt}: {'✅ Успешно' if result['success'] else '❌ Ошибка'} - {result['message']}")
    
    print("\n📚 Тестирование экспорта отчетов обучения:")
    training_formats = ['pdf', 'excel', 'csv', 'json']
    
    for fmt in training_formats:
        if fmt == 'pdf' and not PDF_SUPPORT:
            continue
            
        result = export_manager.export_training_report(
            test_model_metadata, test_training_history, test_evaluation_metrics, fmt
        )
        print(f"  🎯 Экспорт обучения в {fmt}: {'✅ Успешно' if result['success'] else '❌ Ошибка'} - {result['message']}")
    
    print(f"\n📋 Поддерживаемые форматы: {[f['format'] for f in export_manager.get_supported_formats()]}")