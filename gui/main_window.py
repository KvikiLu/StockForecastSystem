"""
МОДУЛЬ MAIN_WINDOW.PY
Ответственный за: главное окно приложения, навигацию, управление состоянием,
                  интеграцию всех модулей, переключение языков
"""

import tkinter as tk
from tkinter import ttk, messagebox
import customtkinter as ctk
from PIL import Image, ImageTk
import json
import os
from pathlib import Path
from datetime import datetime
import threading
import logging

# Исправленные импорты для интеграции
from system_integrator import SystemIntegrator, WorkflowType
from language_manager import LanguageManager

class DashboardTab:
    """Вкладка дашборда"""
    
    def __init__(self, parent, language_manager, system_integrator):
        self.parent = parent
        self.lang = language_manager
        self.system = system_integrator
        
        self.create_widgets()
    
    def create_widgets(self):
        """Создание виджетов дашборда"""
        # Основной фрейм
        main_frame = ctk.CTkFrame(self.parent)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Верхняя панель с выбором компании
        top_frame = ctk.CTkFrame(main_frame)
        top_frame.pack(fill="x", padx=10, pady=10)
        
        # Выбор компании
        ctk.CTkLabel(top_frame, text=self.lang.get_text("company_selection")).pack(side="left", padx=5)
        
        self.company_var = tk.StringVar()
        self.company_combo = ctk.CTkComboBox(
            top_frame,
            variable=self.company_var,
            values=["AAPL", "TSLA", "MSFT", "GOOGL", "AMZN", "META", "NVDA"],
            width=200
        )
        self.company_combo.pack(side="left", padx=5)
        
        # Кнопка загрузки данных
        self.load_btn = ctk.CTkButton(
            top_frame,
            text=self.lang.get_text("load_data"),
            command=self.load_data
        )
        self.load_btn.pack(side="left", padx=5)
        
        # Кнопка полного анализа
        self.analyze_btn = ctk.CTkButton(
            top_frame,
            text="Полный анализ",
            command=self.run_full_analysis,
            fg_color="#007ACC"
        )
        self.analyze_btn.pack(side="left", padx=5)
        
        # Область для отображения системного статуса
        status_frame = ctk.CTkFrame(main_frame)
        status_frame.pack(fill="x", padx=10, pady=5)
        
        self.status_label = ctk.CTkLabel(
            status_frame,
            text="Статус: Готов",
            font=("Arial", 12)
        )
        self.status_label.pack(side="left", padx=10)
        
        # Прогресс бар
        self.progress_bar = ctk.CTkProgressBar(status_frame)
        self.progress_bar.pack(side="left", padx=10, fill="x", expand=True)
        self.progress_bar.set(0)
        
        # Область для отображения данных
        self.content_frame = ctk.CTkFrame(main_frame)
        self.content_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Заглушка для контента
        self.content_label = ctk.CTkLabel(
            self.content_frame,
            text="Выберите компанию и запустите анализ для отображения дашборда",
            font=("Arial", 14)
        )
        self.content_label.pack(expand=True)
    
    def load_data(self):
        """Загрузка данных выбранной компании"""
        company = self.company_var.get()
        if not company:
            messagebox.showwarning("Warning", self.lang.get_text("error_no_company"))
            return
        
        self.status_label.configure(text="Статус: Загрузка данных...")
        self.progress_bar.start()
        
        # Запуск workflow в отдельном потоке
        def data_loading_thread():
            try:
                result = self.system.execute_workflow(
                    WorkflowType.DATA_ANALYSIS, 
                    company
                )
                
                if result['success']:
                    self.content_label.configure(text=f"Данные для {company} успешно загружены и проанализированы")
                else:
                    messagebox.showerror("Ошибка", f"Ошибка загрузки данных: {result.get('error', 'Неизвестная ошибка')}")
                
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка при загрузке данных: {str(e)}")
            finally:
                self.progress_bar.stop()
                self.progress_bar.set(0)
                self.status_label.configure(text="Статус: Готов")
        
        threading.Thread(target=data_loading_thread, daemon=True).start()
    
    def run_full_analysis(self):
        """Запуск полного анализа"""
        company = self.company_var.get()
        if not company:
            messagebox.showwarning("Warning", self.lang.get_text("error_no_company"))
            return
        
        self.status_label.configure(text="Статус: Выполняется полный анализ...")
        self.progress_bar.start()
        
        def analysis_thread():
            try:
                result = self.system.execute_workflow(
                    WorkflowType.FULL_ANALYSIS, 
                    company,
                    days_forecast=5
                )
                
                if result['success']:
                    self.content_label.configure(text=f"Полный анализ для {company} завершен успешно!")
                    # Здесь можно отобразить результаты анализа
                else:
                    messagebox.showerror("Ошибка", f"Ошибка анализа: {result.get('error', 'Неизвестная ошибка')}")
                
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка при анализе: {str(e)}")
            finally:
                self.progress_bar.stop()
                self.progress_bar.set(0)
                self.status_label.configure(text="Статус: Готов")
        
        threading.Thread(target=analysis_thread, daemon=True).start()

class AnalysisTab:
    """Вкладка анализа данных"""
    
    def __init__(self, parent, language_manager, system_integrator):
        self.parent = parent
        self.lang = language_manager
        self.system = system_integrator
        
        self.create_widgets()
    
    def create_widgets(self):
        """Создание виджетов анализа"""
        main_frame = ctk.CTkFrame(self.parent)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Заголовок
        title_label = ctk.CTkLabel(
            main_frame,
            text="Анализ данных и технические индикаторы",
            font=("Arial", 16, "bold")
        )
        title_label.pack(pady=10)
        
        # Панель управления
        control_frame = ctk.CTkFrame(main_frame)
        control_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(control_frame, text="Компания:").pack(side="left", padx=5)
        
        self.company_var = tk.StringVar()
        company_combo = ctk.CTkComboBox(
            control_frame,
            variable=self.company_var,
            values=["AAPL", "TSLA", "MSFT", "GOOGL", "AMZN"],
            width=150
        )
        company_combo.pack(side="left", padx=5)
        
        # Кнопки анализа
        self.tech_analysis_btn = ctk.CTkButton(
            control_frame,
            text="Технический анализ",
            command=self.run_technical_analysis
        )
        self.tech_analysis_btn.pack(side="left", padx=5)
        
        self.validation_btn = ctk.CTkButton(
            control_frame,
            text="Валидация данных",
            command=self.run_data_validation
        )
        self.validation_btn.pack(side="left", padx=5)
        
        # Область для графиков анализа
        self.analysis_frame = ctk.CTkFrame(main_frame)
        self.analysis_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Информация о необходимости выбора компании
        self.info_label = ctk.CTkLabel(
            self.analysis_frame,
            text="Для отображения анализа выберите компанию и запустите анализ",
            font=("Arial", 12)
        )
        self.info_label.pack(expand=True)
    
    def run_technical_analysis(self):
        """Запуск технического анализа"""
        company = self.company_var.get()
        if not company:
            messagebox.showwarning("Предупреждение", "Выберите компанию")
            return
        
        self.info_label.configure(text=f"Выполняется технический анализ для {company}...")
        
        def analysis_thread():
            try:
                result = self.system.execute_workflow(
                    WorkflowType.DATA_ANALYSIS, 
                    company
                )
                
                if result['success']:
                    self.info_label.configure(text=f"Технический анализ для {company} завершен!")
                else:
                    self.info_label.configure(text=f"Ошибка анализа: {result.get('error', 'Неизвестная ошибка')}")
                
            except Exception as e:
                self.info_label.configure(text=f"Ошибка: {str(e)}")
        
        threading.Thread(target=analysis_thread, daemon=True).start()
    
    def run_data_validation(self):
        """Запуск валидации данных"""
        company = self.company_var.get()
        if not company:
            messagebox.showwarning("Предупреждение", "Выберите компанию")
            return
        
        self.info_label.configure(text=f"Выполняется валидация данных для {company}...")
        
        def validation_thread():
            try:
                # Используем data analysis workflow, который включает валидацию
                result = self.system.execute_workflow(
                    WorkflowType.DATA_ANALYSIS, 
                    company
                )
                
                if result['success']:
                    validation_results = result.get('validation_results', [])
                    passed_checks = sum(1 for r in validation_results if r.get('passed', False))
                    total_checks = len(validation_results)
                    
                    self.info_label.configure(
                        text=f"Валидация завершена: {passed_checks}/{total_checks} проверок пройдено"
                    )
                else:
                    self.info_label.configure(text=f"Ошибка валидации: {result.get('error', 'Неизвестная ошибка')}")
                
            except Exception as e:
                self.info_label.configure(text=f"Ошибка: {str(e)}")
        
        threading.Thread(target=validation_thread, daemon=True).start()

class ModelsTab:
    """Вкладка управления моделями"""
    
    def __init__(self, parent, language_manager, system_integrator):
        self.parent = parent
        self.lang = language_manager
        self.system = system_integrator
        
        self.create_widgets()
    
    def create_widgets(self):
        """Создание виджетов управления моделями"""
        main_frame = ctk.CTkFrame(self.parent)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Панель управления
        control_frame = ctk.CTkFrame(main_frame)
        control_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(control_frame, text="Компания:").pack(side="left", padx=5)
        
        self.company_var = tk.StringVar()
        company_combo = ctk.CTkComboBox(
            control_frame,
            variable=self.company_var,
            values=["AAPL", "TSLA", "MSFT", "GOOGL", "AMZN"],
            width=150
        )
        company_combo.pack(side="left", padx=5)
        
        # Кнопка обучения модели
        self.train_btn = ctk.CTkButton(
            control_frame,
            text=self.lang.get_text("train_model"),
            command=self.train_model
        )
        self.train_btn.pack(side="left", padx=5)
        
        # Кнопка валидации модели
        self.validate_btn = ctk.CTkButton(
            control_frame,
            text="Валидация модели",
            command=self.validate_model
        )
        self.validate_btn.pack(side="left", padx=5)
        
        # Прогресс бар
        self.progress_bar = ctk.CTkProgressBar(control_frame)
        self.progress_bar.pack(side="left", padx=5, fill="x", expand=True)
        self.progress_bar.set(0)
        
        # Область для отображения моделей
        models_frame = ctk.CTkFrame(main_frame)
        models_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Таблица с существующими моделями
        columns = ("symbol", "version", "created", "performance")
        self.models_tree = ttk.Treeview(models_frame, columns=columns, show="headings")
        
        # Настройка колонок
        self.models_tree.heading("symbol", text="Компания")
        self.models_tree.heading("version", text="Версия")
        self.models_tree.heading("created", text="Создана")
        self.models_tree.heading("performance", text="Точность")
        
        self.models_tree.pack(fill="both", expand=True)
        
        # Заполнение тестовыми данными
        self.refresh_models_list()
    
    def train_model(self):
        """Запуск обучения модели"""
        company = self.company_var.get()
        if not company:
            messagebox.showwarning("Предупреждение", "Выберите компанию")
            return
        
        self.progress_bar.start()
        
        def training_thread():
            try:
                result = self.system.execute_workflow(
                    WorkflowType.MODEL_TRAINING, 
                    company
                )
                
                if result['success']:
                    messagebox.showinfo("Успех", f"Модель для {company} успешно обучена!")
                    self.refresh_models_list()
                else:
                    messagebox.showerror("Ошибка", f"Ошибка обучения: {result.get('error', 'Неизвестная ошибка')}")
                
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка при обучении: {str(e)}")
            finally:
                self.progress_bar.stop()
                self.progress_bar.set(0)
        
        threading.Thread(target=training_thread, daemon=True).start()
    
    def validate_model(self):
        """Запуск валидации модели"""
        company = self.company_var.get()
        if not company:
            messagebox.showwarning("Предупреждение", "Выберите компанию")
            return
        
        def validation_thread():
            try:
                result = self.system.execute_workflow(
                    WorkflowType.MODEL_VALIDATION, 
                    company
                )
                
                if result['success']:
                    health_status = result.get('health_status', 'unknown')
                    messagebox.showinfo("Результат валидации", 
                                      f"Статус модели: {health_status.upper()}")
                else:
                    messagebox.showerror("Ошибка", f"Ошибка валидации: {result.get('error', 'Неизвестная ошибка')}")
                
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка при валидации: {str(e)}")
        
        threading.Thread(target=validation_thread, daemon=True).start()
    
    def refresh_models_list(self):
        """Обновление списка моделей"""
        # Очистка текущего списка
        for item in self.models_tree.get_children():
            self.models_tree.delete(item)
        
        # В реальной реализации здесь будет загрузка моделей из system_integrator
        test_models = [
            ("AAPL", "v1_20240115", "2024-01-15", "94.2%"),
            ("TSLA", "v1_20240120", "2024-01-20", "91.5%"),
            ("GOOGL", "v1_20240118", "2024-01-18", "92.8%")
        ]
        
        for model in test_models:
            self.models_tree.insert("", "end", values=model)

class ForecastTab:
    """Вкладка прогнозирования"""
    
    def __init__(self, parent, language_manager, system_integrator):
        self.parent = parent
        self.lang = language_manager
        self.system = system_integrator
        
        self.create_widgets()
    
    def create_widgets(self):
        """Создание виджетов прогнозирования"""
        main_frame = ctk.CTkFrame(self.parent)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Панель управления прогнозами
        control_frame = ctk.CTkFrame(main_frame)
        control_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(control_frame, text="Компания:").pack(side="left", padx=5)
        
        self.company_var = tk.StringVar()
        company_combo = ctk.CTkComboBox(
            control_frame,
            variable=self.company_var,
            values=["AAPL", "TSLA", "MSFT", "GOOGL", "AMZN"],
            width=150
        )
        company_combo.pack(side="left", padx=5)
        
        # Параметры прогноза
        ctk.CTkLabel(control_frame, text="Дней прогноза:").pack(side="left", padx=5)
        
        self.days_var = tk.StringVar(value="5")
        days_combo = ctk.CTkComboBox(
            control_frame,
            variable=self.days_var,
            values=["1", "3", "5", "7", "10"],
            width=80
        )
        days_combo.pack(side="left", padx=5)
        
        # Кнопка генерации прогноза
        self.forecast_btn = ctk.CTkButton(
            control_frame,
            text=self.lang.get_text("generate_forecast"),
            command=self.generate_forecast
        )
        self.forecast_btn.pack(side="left", padx=5)
        
        # Кнопка экспорта
        self.export_btn = ctk.CTkButton(
            control_frame,
            text=self.lang.get_text("export_results"),
            command=self.export_results
        )
        self.export_btn.pack(side="left", padx=5)
        
        # Область для отображения прогнозов
        self.forecast_frame = ctk.CTkFrame(main_frame)
        self.forecast_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Заглушка для контента
        self.forecast_label = ctk.CTkLabel(
            self.forecast_frame,
            text="Сгенерируйте прогноз для отображения результатов",
            font=("Arial", 12)
        )
        self.forecast_label.pack(expand=True)
    
    def generate_forecast(self):
        """Генерация прогноза"""
        company = self.company_var.get()
        if not company:
            messagebox.showwarning("Предупреждение", "Выберите компанию")
            return
        
        days_forecast = int(self.days_var.get())
        self.forecast_label.configure(text=f"Генерация прогноза для {company} на {days_forecast} дней...")
        
        def forecast_thread():
            try:
                result = self.system.execute_workflow(
                    WorkflowType.FORECAST_GENERATION, 
                    company,
                    days_forecast=days_forecast
                )
                
                if result['success']:
                    forecast_data = result.get('forecast', {})
                    predictions = forecast_data.get('predictions', [])
                    
                    if predictions:
                        forecast_text = f"Прогноз для {company}:\n"
                        for i, pred in enumerate(predictions, 1):
                            forecast_text += f"День {i}: ${pred:.2f}\n"
                        
                        self.forecast_label.configure(text=forecast_text)
                    else:
                        self.forecast_label.configure(text="Прогноз сгенерирован, но данные недоступны")
                else:
                    self.forecast_label.configure(text=f"Ошибка генерации прогноза: {result.get('error', 'Неизвестная ошибка')}")
                
            except Exception as e:
                self.forecast_label.configure(text=f"Ошибка: {str(e)}")
        
        threading.Thread(target=forecast_thread, daemon=True).start()
    
    def export_results(self):
        """Экспорт результатов"""
        messagebox.showinfo("Info", "Экспорт результатов...")

class StatusBar:
    """Строка состояния"""
    
    def __init__(self, parent, language_manager, system_integrator):
        self.parent = parent
        self.lang = language_manager
        self.system = system_integrator
        
        self.create_widgets()
    
    def create_widgets(self):
        """Создание виджетов статусной строки"""
        self.status_frame = ctk.CTkFrame(self.parent, height=25)
        self.status_frame.pack(fill="x", side="bottom")
        self.status_frame.pack_propagate(False)
        
        # Текст статуса
        self.status_label = ctk.CTkLabel(
            self.status_frame,
            text=self.lang.get_text("status_ready")
        )
        self.status_label.pack(side="left", padx=10)
        
        # Индикатор языка
        self.language_label = ctk.CTkLabel(
            self.status_frame,
            text=f"Язык: {self.lang.current_language.upper()}"
        )
        self.language_label.pack(side="right", padx=10)
        
        # Индикатор системы
        self.system_status_label = ctk.CTkLabel(
            self.status_frame,
            text="Система: Готова"
        )
        self.system_status_label.pack(side="right", padx=10)
    
    def update_status(self, message):
        """Обновление статуса"""
        self.status_label.configure(text=message)
    
    def update_system_status(self, status_info):
        """Обновление статуса системы"""
        status_text = f"Система: {status_info.get('status', 'unknown')}"
        self.system_status_label.configure(text=status_text)

class MainWindow:
    """Главное окно приложения"""
    
    def __init__(self):
        # Инициализация CustomTkinter
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # Создание главного окна
        self.root = ctk.CTk()
        self.root.title("Stock Forecasting System")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)
        
        # Инициализация системного интегратора
        self.system_integrator = SystemIntegrator()
        
        # Инициализация менеджера языка
        self.language_manager = LanguageManager()
        
        # Создание интерфейса
        self.create_menu()
        self.create_main_frame()
        self.create_status_bar()
        
        # Запуск обновления статуса системы
        self._start_status_updater()
    
    def create_menu(self):
        """Создание главного меню"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # Меню Файл
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label=self.language_manager.get_text("menu_file"), menu=file_menu)
        file_menu.add_command(label=self.language_manager.get_text("menu_export"))
        file_menu.add_separator()
        file_menu.add_command(label=self.language_manager.get_text("menu_exit"), command=self.root.quit)
        
        # Меню Язык
        language_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label=self.language_manager.get_text("menu_language"), menu=language_menu)
        language_menu.add_command(label="Русский", command=lambda: self.change_language("ru"))
        language_menu.add_command(label="English", command=lambda: self.change_language("en"))
        
        # Меню Помощь
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label=self.language_manager.get_text("menu_help"), menu=help_menu)
        help_menu.add_command(label="О программе", command=self.show_about)
        help_menu.add_command(label="Статус системы", command=self.show_system_status)
    
    def create_main_frame(self):
        """Создание основного фрейма с вкладками"""
        # Создание Notebook для вкладок
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Создание вкладок с передачей system_integrator
        self.dashboard_tab = DashboardTab(
            ctk.CTkFrame(self.notebook),
            self.language_manager,
            self.system_integrator
        )
        
        self.analysis_tab = AnalysisTab(
            ctk.CTkFrame(self.notebook),
            self.language_manager,
            self.system_integrator
        )
        
        self.models_tab = ModelsTab(
            ctk.CTkFrame(self.notebook),
            self.language_manager,
            self.system_integrator
        )
        
        self.forecast_tab = ForecastTab(
            ctk.CTkFrame(self.notebook),
            self.language_manager,
            self.system_integrator
        )
        
        # Добавление вкладок в Notebook
        self.notebook.add(self.dashboard_tab.parent, text=self.language_manager.get_text("tab_dashboard"))
        self.notebook.add(self.analysis_tab.parent, text=self.language_manager.get_text("tab_analysis"))
        self.notebook.add(self.models_tab.parent, text=self.language_manager.get_text("tab_models"))
        self.notebook.add(self.forecast_tab.parent, text=self.language_manager.get_text("tab_forecast"))
    
    def create_status_bar(self):
        """Создание строки состояния"""
        self.status_bar = StatusBar(self.root, self.language_manager, self.system_integrator)
    
    def _start_status_updater(self):
        """Запуск обновления статуса системы"""
        def status_updater():
            while True:
                try:
                    status_info = self.system_integrator.get_system_status()
                    self.status_bar.update_system_status(status_info)
                except:
                    pass
                # Обновление каждые 5 секунд
                threading.Event().wait(5)
        
        threading.Thread(target=status_updater, daemon=True).start()
    
    def change_language(self, language):
        """Смена языка интерфейса"""
        if self.language_manager.set_language(language):
            self.update_interface_text()
            self.status_bar.language_label.configure(
                text=f"Язык: {language.upper()}" if language == "ru" else f"Language: {language.upper()}"
            )
    
    def update_interface_text(self):
        """Обновление текста интерфейса при смене языка"""
        # Обновление заголовка окна
        self.root.title(self.language_manager.get_text("app_title"))
        
        # Обновление вкладок
        self.notebook.tab(0, text=self.language_manager.get_text("tab_dashboard"))
        self.notebook.tab(1, text=self.language_manager.get_text("tab_analysis"))
        self.notebook.tab(2, text=self.language_manager.get_text("tab_models"))
        self.notebook.tab(3, text=self.language_manager.get_text("tab_forecast"))
        
        # Обновление статуса
        self.status_bar.update_status(self.language_manager.get_text("status_ready"))
    
    def show_about(self):
        """Показать информацию о программе"""
        about_text = {
            "ru": "Интеллектуальная система прогнозирования стоимости акций\n\nВерсия 1.0\nРазработано для магистерской диссертации\n\nСистема интегратора: Активирована",
            "en": "Intelligent Stock Price Forecasting System\n\nVersion 1.0\nDeveloped for Master's Thesis\n\nSystem Integrator: Active"
        }
        
        messagebox.showinfo(
            "О программе" if self.language_manager.current_language == "ru" else "About",
            about_text[self.language_manager.current_language]
        )
    
    def show_system_status(self):
        """Показать статус системы"""
        try:
            status_info = self.system_integrator.get_system_status()
            status_text = f"Статус системы: {status_info['status']}\n"
            status_text += f"Активный workflow: {status_info.get('active_workflow', 'Нет')}\n"
            status_text += f"Текущая компания: {status_info.get('current_symbol', 'Не выбрана')}\n"
            status_text += f"Здоровье модулей: {status_info.get('modules_health', {})}"
            
            messagebox.showinfo("Статус системы", status_text)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось получить статус системы: {str(e)}")
    
    def run(self):
        """Запуск приложения"""
        self.root.mainloop()
    
    def shutdown(self):
        """Корректное завершение работы"""
        self.system_integrator.shutdown()
        self.root.quit()

# Точка входа в приложение
if __name__ == "__main__":
    app = MainWindow()
    
    # Обработка закрытия окна
    app.root.protocol("WM_DELETE_WINDOW", app.shutdown)
    
    app.run()