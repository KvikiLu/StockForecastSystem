"""
МОДУЛЬ EXPORT_MANAGER.PY
Ответственный за: экспорт данных, генерацию отчетов, сохранение результатов
                  в различных форматах (PDF, Excel, CSV, JSON)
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
        
        current_price = "N/A"
        if len(predictions) > 0:
            forecast_change = ((predictions[0] - current_price) / current_price * 100) if current_price != "N/A" else 0
        
        data = [
            ['Параметр', 'Значение'],
            ['Текущая цена', f"${current_price}"],
            ['Прогноз на завтра', f"${predictions[0]:.2f}" if predictions else "N/A"],
            ['Изменение', f"{forecast_change:+.2f}%" if current_price != "N/A" else "N/A"],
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
            ci_str = f"${ci[0]:.2f} - ${ci[1]:.2f}"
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
                company_info.get('currency', '')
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
    """Основной класс менеджера экспорта"""
    
    def __init__(self, theme_colors: Dict):
        self.theme_colors = theme_colors
        self.pdf_exporter = PDFExporter(theme_colors) if PDF_SUPPORT else None
        self.excel_exporter = ExcelExporter()
        self.csv_exporter = CSVExporter()
        self.json_exporter = JSONExporter()
        
        # Создание директории для экспорта
        self.export_dir = Path("exports")
        self.export_dir.mkdir(exist_ok=True)
    
    def export_forecast(self, forecast_data: Dict, historical_data: pd.DataFrame,
                       company_info: Dict, export_format: str, 
                       custom_filename: str = None) -> Dict:
        """Основной метод экспорта прогноза"""
        
        result = {
            'success': False,
            'message': '',
            'filepath': ''
        }
        
        try:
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
                
            elif export_format.lower() in ['xlsx', 'excel']:
                success = self.excel_exporter.export_forecast_data(
                    forecast_data, historical_data, company_info, str(filepath)
                )
                result['message'] = 'Excel файл успешно экспортирован' if success else 'Ошибка экспорта в Excel'
                
            elif export_format.lower() == 'csv':
                success = self.csv_exporter.export_forecast_data(forecast_data, str(filepath))
                result['message'] = 'CSV файл успешно экспортирован' if success else 'Ошибка экспорта в CSV'
                
            elif export_format.lower() == 'json':
                success = self.json_exporter.export_forecast_data(forecast_data, str(filepath))
                result['message'] = 'JSON файл успешно экспортирован' if success else 'Ошибка экспорта в JSON'
                
            else:
                result['message'] = f'Неподдерживаемый формат: {export_format}'
                success = False
            
            result['success'] = success
            result['filepath'] = str(filepath) if success else ''
            
        except Exception as e:
            result['message'] = f'Ошибка при экспорте: {str(e)}'
        
        return result
    
    def export_training_report(self, model_metadata: Dict, training_history: Dict,
                             evaluation_metrics: Dict, export_format: str) -> Dict:
        """Экспорт отчета об обучении модели"""
        # Реализация экспорта отчета об обучении
        pass
    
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
            {'name': 'Excel Workbook', 'format': 'excel', 'description': 'Данные в Excel формате'},
            {'name': 'CSV Data', 'format': 'csv', 'description': 'Данные в CSV формате'},
            {'name': 'JSON Data', 'format': 'json', 'description': 'Данные в JSON формате'}
        ]
        
        if not PDF_SUPPORT:
            formats = [f for f in formats if f['format'] != 'pdf']
        
        return formats

# Тестовые примеры использования
if __name__ == "__main__":
    # Тестовые данные
    test_forecast = {
        'symbol': 'AAPL',
        'forecast_dates': [datetime.now() for _ in range(5)],
        'predictions': [150.0, 152.5, 155.0, 153.5, 158.0],
        'confidence_intervals': [(148.0, 152.0), (150.0, 155.0), (152.0, 158.0),
                               (150.0, 157.0), (155.0, 161.0)],
        'model_version': 'v1_20240115',
        'confidence_level': 0.95,
        'metrics': {'mae': 1.5, 'rmse': 2.1, 'mape': 1.2}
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
        'accent': '#007acc'
    }
    
    export_manager = ExportManager(theme_colors)
    
    # Тест экспорта в разные форматы
    formats_to_test = ['pdf', 'excel', 'csv', 'json']
    
    for fmt in formats_to_test:
        if fmt == 'pdf' and not PDF_SUPPORT:
            continue
            
        result = export_manager.export_forecast(
            test_forecast, pd.DataFrame(), test_company_info, fmt
        )
        print(f"Экспорт в {fmt}: {'Успешно' if result['success'] else 'Ошибка'}")