import requests
import yfinance as yf
from binance.client import Client

def get_moex_price(ticker):
    url = f'https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/securities/{ticker}.json'

    try:
        response = requests.get(url)
        data = response.json()
        # print(data)

        # Извлекаем данные
        market_data = data['marketdata']['data']
        columns = data['marketdata']['columns']
        latname = data['securities']['data'][0][data['securities']['columns'].index('LATNAME')]

        if market_data:
            current_idx = columns.index('MARKETPRICE')
            return [f'{round(market_data[0][current_idx],2)} ₽', f'https://www.tradingview.com/symbols/RUS-{ticker}/', latname]
    except:
        return None

def yahoo_finance(ticker):
    try:
        ticker_info = yf.Ticker(ticker)
        current_price = ticker_info.info['regularMarketPrice']
        info = ticker_info.info
        exchange_name = info.get('fullExchangeName', 'N/A')
        return [f'{round(current_price,2)} $', f'https://www.tradingview.com/symbols/{ticker}/']
    except:
        return None

def binance(ticker):
    client = Client()
    try:
        symbol = ticker.upper().replace('USD', 'USDT')
        ticker_info = client.get_symbol_ticker(symbol=symbol)
        price = float(ticker_info['price'])
        return [f'{round(price,2)} $',f'https://www.tradingview.com/symbols/{ticker}/']
    except:
        return None

def main(ticker):
    if get_moex_price(ticker):
        return get_moex_price(ticker)
    elif binance(ticker):
        return binance(ticker)
    elif yahoo_finance(ticker):
        return yahoo_finance(ticker)
    else:
        return "Данные не найдены"

# x = main('T')
# print(x)