"""
МОДУЛЬ DATA_MANAGER.PY
Ответственный за: подключение к биржам, загрузку данных, кэширование, валидацию
"""

import pandas as pd
import numpy as np
import yfinance as yf
import requests
import sqlite3
import json
from datetime import datetime, timedelta
from abc import ABC, abstractmethod
import logging

class DataSource(ABC):
    """Абстрактный класс для источников данных"""
    
    @abstractmethod
    def get_historical_data(self, symbol, period, interval):
        pass
    
    @abstractmethod
    def get_company_info(self, symbol):
        pass
    
    @abstractmethod
    def search_companies(self, query):
        pass

class YahooFinanceSource(DataSource):
    """Реализация для Yahoo Finance API"""
    
    def get_historical_data(self, symbol, period="2y", interval="1d"):
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.history(period=period, interval=interval)
            
            # Расчет базовых технических индикаторов
            data = self._calculate_basic_indicators(data)
            return data
        except Exception as e:
            logging.error(f"Error fetching data for {symbol}: {e}")
            return None
    
    def get_company_info(self, symbol):
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            return {
                'name': info.get('longName', ''),
                'sector': info.get('sector', ''),
                'industry': info.get('industry', ''),
                'marketCap': info.get('marketCap', 0),
                'currency': info.get('currency', 'USD')
            }
        except:
            return {'name': symbol, 'sector': 'Unknown', 'industry': 'Unknown'}
    
    def search_companies(self, query):
        # Заглушка - в реальности нужен поиск по базе тикеров
        popular_stocks = {
            'AAPL': 'Apple Inc.',
            'TSLA': 'Tesla Inc.', 
            'MSFT': 'Microsoft Corporation',
            'GOOGL': 'Alphabet Inc.',
            'AMZN': 'Amazon.com Inc.',
            'META': 'Meta Platforms Inc.',
            'NVDA': 'NVIDIA Corporation',
            'JPM': 'JPMorgan Chase & Co.',
            'JNJ': 'Johnson & Johnson',
            'V': 'Visa Inc.'
        }
        return {k: v for k, v in popular_stocks.items() 
                if query.upper() in k or query.lower() in v.lower()}
    
    def _calculate_basic_indicators(self, data):
        """Расчет базовых технических индикаторов"""
        # SMA
        data['SMA_20'] = data['Close'].rolling(window=20).mean()
        data['SMA_50'] = data['Close'].rolling(window=50).mean()
        
        # RSI
        delta = data['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        data['RSI'] = 100 - (100 / (1 + rs))
        
        # Volume SMA
        data['Volume_SMA'] = data['Volume'].rolling(window=20).mean()
        
        data.fillna(method='bfill', inplace=True)
        return data

class DataCache:
    """Класс для кэширования данных в SQLite"""
    
    def __init__(self, db_path="financial_data.db"):
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self):
        """Инициализация таблиц базы данных"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS historical_data (
                symbol TEXT,
                date TEXT,
                open REAL,
                high REAL,
                low REAL,
                close REAL,
                volume REAL,
                sma_20 REAL,
                sma_50 REAL,
                rsi REAL,
                volume_sma REAL,
                PRIMARY KEY (symbol, date)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS company_info (
                symbol TEXT PRIMARY KEY,
                name TEXT,
                sector TEXT,
                industry TEXT,
                market_cap REAL,
                last_updated TEXT
            )
        ''')
        
        conn.commit()
        conn.close()

class DataManager:
    """Основной класс менеджера данных"""
    
    def __init__(self):
        self.sources = {
            'yahoo': YahooFinanceSource(),
            'alpha_vantage': None,  # Может быть добавлен позже
            'iex_cloud': None       # Может быть добавлен позже
        }
        self.current_source = 'yahoo'
        self.available_companies = {}
        self.cache = DataCache()
        
    def set_data_source(self, source_name: str) -> bool:
        """Установка активного источника данных"""
        if source_name in self.sources and self.sources[source_name] is not None:
            self.current_source = source_name
            logging.info(f"Источник данных установлен: {source_name}")
            return True
        else:
            logging.warning(f"Источник данных {source_name} недоступен")
            return False
    
    def set_data_sources(self, sources_config: list) -> bool:
        """Настройка источников данных из конфигурации (для интеграции)"""
        try:
            for config in sources_config:
                if config.enabled and config.type.value in self.sources:
                    if self.sources[config.type.value] is None:
                        # Инициализация источника если он не был инициализирован
                        if config.type.value == 'yahoo':
                            self.sources[config.type.value] = YahooFinanceSource()
                        # Здесь могут быть добавлены другие источники
            return True
        except Exception as e:
            logging.error(f"Ошибка настройки источников данных: {e}")
            return False
    
    def get_available_companies(self, query=""):
        """Получение списка доступных компаний"""
        source = self.sources[self.current_source]
        if source:
            self.available_companies = source.search_companies(query)
            return self.available_companies
        return {}
    
    def load_historical_data(self, symbol, period="2y", use_cache=True):
        """Загрузка исторических данных с кэшированием"""
        
        # Проверка кэша
        if use_cache:
            cached_data = self._get_cached_data(symbol, period)
            if cached_data is not None:
                logging.info(f"Using cached data for {symbol}")
                return cached_data
        
        # Загрузка из API
        source = self.sources[self.current_source]
        if source:
            data = source.get_historical_data(symbol, period)
        else:
            logging.error("Активный источник данных не инициализирован")
            return None
        
        if data is not None and use_cache:
            self._cache_data(symbol, data)
        
        return data
    
    def get_company_info(self, symbol):
        """Получение информации о компании"""
        source = self.sources[self.current_source]
        if source:
            return source.get_company_info(symbol)
        return {'name': symbol, 'sector': 'Unknown', 'industry': 'Unknown'}
    
    def validate_data_quality(self, data, symbol):
        """Валидация качества данных"""
        if data is None or data.empty:
            return {
                'is_valid': False,
                'checks': {'has_data': False},
                'recommendation': 'Данные не загружены'
            }
        
        checks = {
            'has_data': len(data) > 0,
            'has_recent_data': len(data) > 0 and data.index[-1] > datetime.now() - timedelta(days=7),
            'no_gaps': self._check_data_gaps(data),
            'sufficient_history': len(data) >= 100,
            'volume_adequate': data['Volume'].mean() > 1000
        }
        
        return {
            'is_valid': all(checks.values()),
            'checks': checks,
            'recommendation': 'Данные пригодны для анализа' if all(checks.values()) else 'Возможны проблемы с качеством данных'
        }
    
    def _get_cached_data(self, symbol, period):
        """Получение данных из кэша"""
        # Упрощенная реализация - в реальной системе здесь будет работа с БД
        return None
    
    def _cache_data(self, symbol, data):
        """Сохранение данных в кэш"""
        # Упрощенная реализация  
        pass
    
    def _check_data_gaps(self, data):
        """Проверка пропусков в данных"""
        if len(data) < 2:
            return False
        date_diff = data.index.to_series().diff().dt.days
        return (date_diff[1:] <= 5).all()  # Допускаем пропуски до 5 дней

# Тестовые примеры использования
if __name__ == "__main__":
    dm = DataManager()
    
    # Тест установки источника данных
    success = dm.set_data_source("yahoo")
    print(f"Источник Yahoo установлен: {success}")
    
    # Поиск компаний
    companies = dm.get_available_companies("Apple")
    print("Found companies:", companies)
    
    # Загрузка данных
    data = dm.load_historical_data("AAPL", "1y")
    if data is not None:
        print(f"Loaded {len(data)} records for AAPL")
        print("Latest data:", data.tail(1))
        
        # Валидация
        validation = dm.validate_data_quality(data, "AAPL")
        print("Data validation:", validation)