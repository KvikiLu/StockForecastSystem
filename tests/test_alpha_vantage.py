import requests

def test_alpha_vantage():
    symbols = ['AAPL', 'IBM', 'MSFT']  # IBM обычно работает в демо-режиме
    api_key = "demo"
    
    for symbol in symbols:
        print(f"\nTesting {symbol}:")
        url = f"https://www.alphavantage.co/query?function=TIME_SERIES_DAILY&symbol={symbol}&apikey={api_key}"
        
        try:
            response = requests.get(url)
            data = response.json()
            
            if "Time Series (Daily)" in data:
                print(f"✅ {symbol} - РАБОТАЕТ")
                dates = list(data["Time Series (Daily)"].keys())[:5]
                print(f"   Последние даты: {dates}")
            else:
                print(f"❌ {symbol} - ошибка: {data.get('Error Message', 'Unknown error')}")
                
        except Exception as e:
            print(f"❌ {symbol} - исключение: {e}")

if __name__ == "__main__":
    test_alpha_vantage()