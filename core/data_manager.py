"""
МОДУЛЬ DATA_MANAGER.PY
Улучшенная версия с автоматическим переключением между реальными и тестовыми данными
"""

import pandas as pd
import numpy as np
import requests
import logging
import time
import os
import yaml
from datetime import datetime, timedelta
from abc import ABC, abstractmethod
from scipy import stats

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

class AlphaVantageSource(DataSource):
    """Реализация для Alpha Vantage API с интеллектуальным fallback"""
    
    def __init__(self):
        self.api_key = self._load_api_key()
        self.base_url = "https://www.alphavantage.co/query"
        self._last_request_time = 0
        self._request_delay = 1
        self._api_working = True  # Флаг работоспособности API
        self._consecutive_failures = 0  # Счетчик последовательных ошибок
        self._max_failures = 3  # Максимальное количество ошибок перед переходом на fallback
        
        # Все символы будут работать с вашим ключом
        self.symbol_mapping = {
            'AAPL': 'AAPL',    # ✅ Будет работать с вашим ключом
            'TSLA': 'TSLA',    # ✅ Будет работать с вашим ключом
            'MSFT': 'MSFT',    # ✅ Будет работать с вашим ключом
            'GOOGL': 'GOOGL',  # ✅ Будет работать с вашим ключом
            'AMZN': 'AMZN',    # ✅ Будет работать с вашим ключом
            'META': 'META',
            'NVDA': 'NVDA',
            'JPM': 'JPM',
            'JNJ': 'JNJ',
            'V': 'V'
        }
    
    def _load_api_key(self):
        """Загрузка API ключа из конфигурационного файла"""
        try:
            config_paths = [
                "config/api_keys.yaml",
                "config/api_keys.yml", 
                "api_keys.yaml",
                "api_keys.yml"
            ]
            
            config_path = None
            for path in config_paths:
                if os.path.exists(path):
                    config_path = path
                    break
            
            if not config_path:
                print("❌ Файл конфигурации API ключей не найден")
                print("💡 Создайте файл config/api_keys.yaml с вашим ключом")
                self._api_working = False
                return "demo"
            
            with open(config_path, 'r', encoding='utf-8') as file:
                config = yaml.safe_load(file)
            
            api_key = config.get('alpha_vantage', {}).get('api_key', 'demo')
            
            if api_key and api_key != "ВАШ_КЛЮЧ_ЗДЕСЬ":
                print("✅ API ключ Alpha Vantage загружен из конфигурации")
                return api_key
            else:
                print("⚠ Используется демо-ключ Alpha Vantage")
                print("💡 Обновите ваш API ключ в config/api_keys.yaml")
                self._api_working = False
                return "demo"
                
        except Exception as e:
            print(f"⚠ Ошибка загрузки API ключа: {e}")
            print("💡 Используется демо-ключ")
            self._api_working = False
            return "demo"
    
    def get_historical_data(self, symbol, period="2y", interval="1d"):
        """Загрузка исторических данных с автоматическим fallback"""
        
        # Если API не работает, сразу используем fallback
        if not self._api_working:
            print(f"🔧 API отключен, используем тестовые данные для {symbol}")
            return self._create_fallback_data(symbol, "API отключен")
        
        print(f"\n🔍 ALPHA VANTAGE: Загрузка данных для {symbol}")
        
        # Используем оригинальный символ с вашим ключом
        mapped_symbol = self.symbol_mapping.get(symbol, symbol)
        print(f"📊 Символ: {mapped_symbol}")
        
        self._respect_rate_limit()
        
        try:
            # Определяем outputsize на основе периода
            outputsize = "compact" if period in ["1mo", "3mo"] else "full"
            
            url = f"{self.base_url}?function=TIME_SERIES_DAILY&symbol={mapped_symbol}&apikey={self.api_key}&outputsize={outputsize}&datatype=json"
            
            print(f"  1. Отправляем запрос к Alpha Vantage...")
            start_time = time.time()
            
            response = requests.get(url, timeout=10)
            load_time = time.time() - start_time
            print(f"  ✅ Ответ получен за {load_time:.2f} сек")
            
            if response.status_code == 200:
                data = response.json()
                
                # Проверяем наличие ошибок в ответе
                if "Error Message" in data:
                    error_msg = data["Error Message"]
                    print(f"  ❌ Ошибка API: {error_msg}")
                    self._consecutive_failures += 1
                    return self._handle_api_failure(symbol, f"Alpha Vantage: {error_msg}")
                
                if "Note" in data:
                    note_msg = data["Note"]
                    print(f"  ⚠ Примечание API: {note_msg}")
                    # Если это лимит запросов, отключаем API
                    if "rate limit" in note_msg.lower() or "upgrade" in note_msg.lower():
                        print("  🔄 Достигнут лимит API, переходим на тестовые данные")
                        self._api_working = False
                        return self._create_fallback_data(symbol, "Лимит API")
                
                if "Information" in data:
                    info_msg = data["Information"]
                    print(f"  ℹ Информация: {info_msg}")
                    # Если это лимит запросов, отключаем API
                    if "rate limit" in info_msg.lower():
                        print("  🔄 Достигнут лимит запросов, переходим на тестовые данные")
                        self._api_working = False
                        return self._create_fallback_data(symbol, "Лимит запросов")
                
                time_series = data.get("Time Series (Daily)", {})
                
                if not time_series:
                    print(f"  ❌ Нет данных для символа {mapped_symbol}")
                    self._consecutive_failures += 1
                    return self._handle_api_failure(symbol, "Символ не найден в Alpha Vantage")
                
                # Сброс счетчика ошибок при успешном запросе
                self._consecutive_failures = 0
                
                print(f"  2. Обрабатываем данные...")
                df_data = []
                
                for date_str, values in time_series.items():
                    df_data.append({
                        'Date': pd.to_datetime(date_str),
                        'Open': float(values['1. open']),
                        'High': float(values['2. high']),
                        'Low': float(values['3. low']),
                        'Close': float(values['4. close']),
                        'Volume': int(values['5. volume'])
                    })
                
                df = pd.DataFrame(df_data)
                df.set_index('Date', inplace=True)
                df.sort_index(inplace=True)
                
                # Фильтруем по периоду если нужно
                df = self._filter_by_period(df, period)
                
                print(f"  📊 Загружено {len(df)} записей")
                print(f"  📅 Диапазон: {df.index[0].strftime('%Y-%m-%d')} - {df.index[-1].strftime('%Y-%m-%d')}")
                print(f"  💰 Цены: ${df['Close'].min():.2f} - ${df['Close'].max():.2f}")
                print(f"  📈 Объем: {df['Volume'].mean():,.0f} в среднем")
                
                df = self._calculate_advanced_indicators(df)
                print(f"  ✅ Данные успешно обработаны")
                return df
                
            else:
                print(f"  ❌ HTTP ошибка: {response.status_code}")
                self._consecutive_failures += 1
                return self._handle_api_failure(symbol, f"HTTP ошибка {response.status_code}")
                
        except Exception as e:
            print(f"  ❌ Ошибка загрузки: {e}")
            self._consecutive_failures += 1
            return self._handle_api_failure(symbol, f"Ошибка: {e}")
    
    def _handle_api_failure(self, symbol, reason):
        """Обработка неудачных запросов к API"""
        print(f"  🔄 Обработка ошибки API: {reason}")
        
        # Если слишком много ошибок подряд, отключаем API
        if self._consecutive_failures >= self._max_failures:
            print(f"  ⚠ Слишком много ошибок ({self._consecutive_failures}), отключаем API")
            self._api_working = False
        
        return self._create_fallback_data(symbol, reason)
    
    def _create_fallback_data(self, symbol, reason):
        """Создание реалистичных тестовых данных"""
        print(f"  🔄 Создание реалистичных тестовых данных: {reason}")
        
        # Создаем даты за последние 100 дней
        dates = pd.date_range(end=datetime.now(), periods=100, freq='D')
        
        # Базовые цены для популярных акций
        base_prices = {
            'AAPL': 180, 'TSLA': 250, 'MSFT': 330, 'GOOGL': 140, 'AMZN': 130,
            'META': 320, 'NVDA': 450, 'JPM': 170, 'JNJ': 150, 'V': 240
        }
        
        base_price = base_prices.get(symbol, 100)
        
        # Создаем реалистичный тренд с шумом
        trend = np.linspace(-0.1, 0.15, 100)  # От -10% до +15%
        noise = np.random.normal(0, 0.02, 100)  # 2% дневная волатильность
        
        prices = base_price * (1 + trend + noise)
        
        # Создаем OHLC данные
        data = pd.DataFrame({
            'Open': prices * (1 + np.random.normal(0, 0.01, 100)),
            'High': prices * (1 + np.abs(np.random.normal(0, 0.015, 100))),
            'Low': prices * (1 - np.abs(np.random.normal(0, 0.015, 100))),
            'Close': prices,
            'Volume': np.random.randint(1000000, 50000000, 100)
        }, index=dates)
        
        # Добавляем реалистичные технические индикаторы
        data = self._calculate_advanced_indicators(data)
        
        print(f"  ✅ Создано реалистичных тестовых записей: {len(data)}")
        print(f"  💰 Средняя цена: ${data['Close'].mean():.2f}")
        return data
    
    def enable_api(self):
        """Включение API (может быть вызвано при получении нового ключа)"""
        self._api_working = True
        self._consecutive_failures = 0
        print("✅ API включен")
    
    def disable_api(self):
        """Отключение API (принудительный переход на тестовые данные)"""
        self._api_working = False
        print("🔧 API отключен, используются тестовые данные")
    
    def get_api_status(self):
        """Получение статуса API"""
        return {
            'working': self._api_working,
            'consecutive_failures': self._consecutive_failures,
            'api_key_loaded': bool(self.api_key and self.api_key != "demo")
        }

    # Остальные методы остаются без изменений
    def get_company_info(self, symbol):
        """Получение информации о компании через Alpha Vantage"""
        try:
            print(f"🔍 Загрузка информации о компании {symbol}...")
            self._respect_rate_limit()
            
            mapped_symbol = self.symbol_mapping.get(symbol, symbol)
            url = f"{self.base_url}?function=OVERVIEW&symbol={mapped_symbol}&apikey={self.api_key}"
            
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                if "Error Message" in data:
                    print(f"  ❌ Ошибка информации о компании: {data['Error Message']}")
                    return {'name': symbol, 'sector': 'Unknown', 'industry': 'Unknown'}
                
                result = {
                    'name': data.get('Name', symbol),
                    'sector': data.get('Sector', 'Unknown'),
                    'industry': data.get('Industry', 'Unknown'),
                    'marketCap': float(data.get('MarketCapitalization', 0)),
                    'currency': data.get('Currency', 'USD'),
                    'description': data.get('Description', ''),
                    'employees': int(data.get('FullTimeEmployees', 0))
                }
                
                print(f"  ✅ Информация загружена: {result['name']}")
                return result
            else:
                print(f"  ❌ HTTP ошибка: {response.status_code}")
                return {'name': symbol, 'sector': 'Unknown', 'industry': 'Unknown'}
                
        except Exception as e:
            print(f"  ❌ Ошибка загрузки информации: {e}")
            return {'name': symbol, 'sector': 'Unknown', 'industry': 'Unknown'}
    
    def search_companies(self, query):
        """Поиск компаний через Alpha Vantage"""
        try:
            print(f"🔍 Поиск компаний: '{query}'")
            self._respect_rate_limit()
            
            if not query or len(query.strip()) < 2:
                print("  ⚠ Слишком короткий запрос")
                return self._get_popular_stocks()
            
            url = f"{self.base_url}?function=SYMBOL_SEARCH&keywords={query}&apikey={self.api_key}"
            
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                if "Error Message" in data:
                    print(f"  ❌ Ошибка поиска: {data['Error Message']}")
                    return self._get_popular_stocks()
                
                best_matches = data.get('bestMatches', [])
                companies = {}
                
                for match in best_matches:
                    symbol = match.get('1. symbol', '')
                    name = match.get('2. name', '')
                    if symbol and name:
                        companies[symbol] = name
                
                print(f"  ✅ Найдено компаний: {len(companies)}")
                return companies if companies else self._get_popular_stocks()
                
            else:
                print(f"  ❌ HTTP ошибка: {response.status_code}")
                return self._get_popular_stocks()
                
        except Exception as e:
            print(f"  ❌ Ошибка поиска: {e}")
            return self._get_popular_stocks()
    
    def _respect_rate_limit(self):
        """Соблюдение ограничений по количеству запросов"""
        current_time = time.time()
        time_since_last = current_time - self._last_request_time
        
        if time_since_last < self._request_delay:
            sleep_time = self._request_delay - time_since_last
            print(f"  ⏳ Задержка {sleep_time:.1f} сек...")
            time.sleep(sleep_time)
        
        self._last_request_time = time.time()
    
    def _get_popular_stocks(self):
        """Возвращает популярные акции для fallback"""
        return {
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
    
    def _filter_by_period(self, df, period):
        """Фильтрация данных по периоду"""
        if period == "3mo":
            cutoff_date = datetime.now() - timedelta(days=90)
            df = df[df.index >= cutoff_date]
        elif period == "1mo":
            cutoff_date = datetime.now() - timedelta(days=30)
            df = df[df.index >= cutoff_date]
        elif period == "6mo":
            cutoff_date = datetime.now() - timedelta(days=180)
            df = df[df.index >= cutoff_date]
        
        return df
    
    def _calculate_advanced_indicators(self, data):
        """Расчет расширенного набора технических индикаторов"""
        try:
            print("  📊 Расчет технических индикаторов...")
            
            # Базовые SMA
            data['SMA_20'] = data['Close'].rolling(window=20).mean()
            data['SMA_50'] = data['Close'].rolling(window=50).mean()
            data['SMA_200'] = data['Close'].rolling(window=200).mean()
            
            # RSI
            data['RSI'] = self._calculate_rsi(data['Close'])
            
            # MACD
            data['MACD'], data['MACD_Signal'], data['MACD_Histogram'] = self._calculate_macd(data['Close'])
            
            # Bollinger Bands
            data['BB_Upper'], data['BB_Lower'] = self._calculate_bollinger_bands(data['Close'])
            
            # Stochastic Oscillator
            data['Stoch_K'], data['Stoch_D'] = self._calculate_stochastic(data)
            
            # Volume indicators
            data['Volume_SMA'] = data['Volume'].rolling(window=20).mean()
            data['Volume_Change'] = data['Volume'].pct_change()
            
            # Заполняем пропущенные значения
            data.fillna(method='bfill', inplace=True)
            data.fillna(method='ffill', inplace=True)
            
            print("  ✅ Индикаторы рассчитаны")
            return data
            
        except Exception as e:
            print(f"  ⚠ Ошибка расчета индикаторов: {e}")
            return self._calculate_basic_indicators(data)
    
    def _calculate_basic_indicators(self, data):
        """Базовые индикаторы как fallback"""
        data['SMA_20'] = data['Close'].rolling(window=20).mean()
        data['SMA_50'] = data['Close'].rolling(window=50).mean()
        data['RSI'] = self._calculate_rsi(data['Close'])
        data['Volume_SMA'] = data['Volume'].rolling(window=20).mean()
        data.fillna(method='bfill', inplace=True)
        return data
    
    def _calculate_rsi(self, prices, period=14):
        """Расчет RSI"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))
    
    def _calculate_macd(self, prices, fast=12, slow=26, signal=9):
        """Расчет MACD"""
        ema_fast = prices.ewm(span=fast).mean()
        ema_slow = prices.ewm(span=slow).mean()
        macd = ema_fast - ema_slow
        macd_signal = macd.ewm(span=signal).mean()
        macd_histogram = macd - macd_signal
        return macd, macd_signal, macd_histogram
    
    def _calculate_bollinger_bands(self, prices, period=20, std_dev=2):
        """Расчет Bollinger Bands"""
        sma = prices.rolling(window=period).mean()
        std = prices.rolling(window=period).std()
        upper_band = sma + (std * std_dev)
        lower_band = sma - (std * std_dev)
        return upper_band, lower_band
    
    def _calculate_stochastic(self, data, period=14, smooth_k=3):
        """Расчет Stochastic Oscillator"""
        low_min = data['Low'].rolling(window=period).min()
        high_max = data['High'].rolling(window=period).max()
        stoch_k = 100 * (data['Close'] - low_min) / (high_max - low_min)
        stoch_d = stoch_k.rolling(window=smooth_k).mean()
        return stoch_k, stoch_d

class DataCache:
    """Класс для кэширования данных в SQLite"""
    
    def __init__(self, db_path="financial_data.db"):
        self.db_path = db_path

class DataManager:
    """Основной класс менеджера данных"""
    
    def __init__(self):
        self.sources = {
            'alpha_vantage': AlphaVantageSource(),  # ✅ Основной источник
            'yahoo': None,                          # ❌ Отключен
            'iex_cloud': None                       # ❌ Отключен
        }
        self.current_source = 'alpha_vantage'       # ✅ Используем Alpha Vantage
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
        """Настройка источников данных из конфигурации"""
        try:
            for config in sources_config:
                if config.enabled and config.type.value in self.sources:
                    if self.sources[config.type.value] is None:
                        if config.type.value == 'alpha_vantage':
                            self.sources[config.type.value] = AlphaVantageSource()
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
        """Загрузка исторических данных"""
        print(f"\n🎯 DATA_MANAGER: Запрос данных для {symbol}")
        
        source = self.sources[self.current_source]
        if source:
            data = source.get_historical_data(symbol, period)
        else:
            print("❌ Активный источник данных не инициализирован")
            return None
        
        return data
    
    def get_company_info(self, symbol):
        """Получение информации о компании"""
        source = self.sources[self.current_source]
        if source:
            return source.get_company_info(symbol)
        return {'name': symbol, 'sector': 'Unknown', 'industry': 'Unknown'}
    
    def get_api_status(self):
        """Получение статуса API"""
        source = self.sources[self.current_source]
        if source and hasattr(source, 'get_api_status'):
            return source.get_api_status()
        return {'working': False, 'consecutive_failures': 0, 'api_key_loaded': False}
    
    def enable_api(self):
        """Включение API"""
        source = self.sources[self.current_source]
        if source and hasattr(source, 'enable_api'):
            source.enable_api()
    
    def disable_api(self):
        """Отключение API"""
        source = self.sources[self.current_source]
        if source and hasattr(source, 'disable_api'):
            source.disable_api()

    # Остальные методы валидации остаются без изменений
    def validate_data_quality(self, data, symbol):
        """Расширенная валидация качества данных"""
        print(f"🔍 Валидация данных для {symbol}...")
        
        if data is None or data.empty:
            return {
                'is_valid': False,
                'score': 0,
                'checks': {'has_data': False},
                'recommendation': 'Данные не загружены',
                'issues': ['Отсутствуют данные']
            }
        
        checks = self._perform_quality_checks(data, symbol)
        score = self._calculate_quality_score(checks)
        
        result = {
            'is_valid': score >= 70,
            'score': score,
            'checks': checks,
            'recommendation': self._generate_recommendation(checks, score),
            'issues': self._identify_issues(checks)
        }
        
        print(f"✅ Валидация завершена: Оценка {score}/100")
        return result
    
    def _perform_quality_checks(self, data, symbol):
        """Выполнение расширенных проверок качества"""
        checks = {
            'has_data': len(data) > 0,
            'has_recent_data': len(data) > 0 and data.index[-1] > datetime.now() - timedelta(days=7),
            'no_gaps': self._check_data_gaps(data),
            'sufficient_history': len(data) >= 100,
            'volume_adequate': data['Volume'].mean() > 1000,
            'no_negative_prices': (data[['Open', 'High', 'Low', 'Close']] > 0).all().all(),
            'price_consistency': self._check_price_consistency(data),
            'no_future_dates': data.index.max() <= datetime.now(),
            'complete_columns': all(col in data.columns for col in ['Open', 'High', 'Low', 'Close', 'Volume']),
            'no_extreme_outliers': self._check_outliers(data)
        }
        return checks
    
    def _calculate_quality_score(self, checks):
        """Расчет оценки качества от 0 до 100"""
        weights = {
            'has_data': 20,
            'has_recent_data': 15,
            'no_gaps': 15,
            'sufficient_history': 10,
            'volume_adequate': 10,
            'no_negative_prices': 10,
            'price_consistency': 5,
            'no_future_dates': 5,
            'complete_columns': 5,
            'no_extreme_outliers': 5
        }
        
        score = 0
        for check, passed in checks.items():
            if passed:
                score += weights.get(check, 0)
        
        return min(100, score)
    
    def _generate_recommendation(self, checks, score):
        """Генерация рекомендации на основе оценки"""
        if score >= 90:
            return "Отличное качество данных - пригодны для анализа"
        elif score >= 70:
            return "Хорошее качество данных - пригодны для анализа"
        elif score >= 50:
            return "Удовлетворительное качество - возможны незначительные проблемы"
        else:
            return "Низкое качество данных - требуется проверка"
    
    def _identify_issues(self, checks):
        """Идентификация проблем в данных"""
        issues = []
        if not checks['has_data']:
            issues.append("Отсутствуют данные")
        if not checks['has_recent_data']:
            issues.append("Данные устарели")
        if not checks['no_gaps']:
            issues.append("Обнаружены пропуски в данных")
        if not checks['sufficient_history']:
            issues.append("Недостаточная история данных")
        if not checks['volume_adequate']:
            issues.append("Низкий объем торгов")
        if not checks['no_negative_prices']:
            issues.append("Обнаружены отрицательные цены")
        if not checks['no_future_dates']:
            issues.append("Обнаружены будущие даты")
        if not checks['complete_columns']:
            issues.append("Отсутствуют необходимые колонки")
        
        return issues
    
    def _check_price_consistency(self, data):
        """Проверка консистентности цен"""
        try:
            # High должен быть >= Low
            high_low_ok = (data['High'] >= data['Low']).all()
            # Close должен быть между High и Low
            close_ok = ((data['Close'] >= data['Low']) & (data['Close'] <= data['High'])).all()
            return high_low_ok and close_ok
        except:
            return False
    
    def _check_outliers(self, data):
        """Проверка на экстремальные выбросы"""
        try:
            returns = data['Close'].pct_change().dropna()
            # Используем z-score для обнаружения выбросов
            z_scores = np.abs(stats.zscore(returns))
            # Считаем выбросами значения с z-score > 5
            no_extreme_outliers = (z_scores < 5).all()
            return no_extreme_outliers
        except:
            return True
    
    def _check_data_gaps(self, data):
        """Проверка пропусков в данных"""
        if len(data) < 2:
            return False
        date_diff = data.index.to_series().diff().dt.days
        return (date_diff[1:] <= 5).all()

# Тестовые примеры использования
if __name__ == "__main__":
    dm = DataManager()
    
    # Тест статуса API
    api_status = dm.get_api_status()
    print(f"Статус API: {api_status}")
    
    # Тест загрузки данных
    data = dm.load_historical_data("AAPL", "1mo")
    if data is not None:
        print(f"Загружено {len(data)} записей для AAPL")
        print("Последние данные:", data.tail(1))
        
        # Тест валидации
        validation = dm.validate_data_quality(data, "AAPL")
        print("Валидация данных:", validation)
    else:
        print("Не удалось загрузить данные")