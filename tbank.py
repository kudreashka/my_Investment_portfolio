import os
import json
from datetime import datetime
from dotenv import load_dotenv
from tinkoff.invest import Client
from tinkoff.invest.utils import quotation_to_decimal
from integration import main as get_name

load_dotenv()
TOKEN = os.getenv("TINKOFF_TOKEN")


def quotation_to_float(value):
    return float(quotation_to_decimal(value)) if value else 0.0


def get_portfolio_data():
    """Возвращает данные портфеля в виде структурированного словаря"""
    if not TOKEN:
        print("❌ Токен не найден", file=sys.stderr)
        return None

    portfolio_data = {
        'timestamp': datetime.now().isoformat(),
        'accounts': [],
        'total_portfolio_value': 0,
        'total_profit': 0,
        'total_profit_percent': 0,
        'total_cost': 0,
        'positions_by_type': {
            'share': 0,
            'bond': 0,
            'etf': 0,
            'currency': 0
        },
        'positions': []
    }

    with Client(TOKEN) as client:
        accounts = client.users.get_accounts()

        if not accounts.accounts:
            print("❌ Нет активных счетов", file=sys.stderr)
            return None

        all_positions = []
        total_portfolio_value = 0

        for account in accounts.accounts:
            account_id = account.id
            account_name = account.name if account.name else f"Счет {account_id[:8]}"

            portfolio = client.operations.get_portfolio(account_id=account_id)

            for pos in portfolio.positions:
                quantity = quotation_to_float(pos.quantity)
                if quantity == 0:
                    continue

                figi = pos.figi
                instrument_type = pos.instrument_type if hasattr(pos, 'instrument_type') else 'unknown'
                ticker = pos.ticker if hasattr(pos, 'ticker') else 'N/A'

                current_price = quotation_to_float(pos.current_price) if hasattr(pos,
                                                                                 'current_price') and pos.current_price else 0
                avg_price = quotation_to_float(pos.average_position_price) if hasattr(pos,
                                                                                      'average_position_price') and pos.average_position_price else 0

                position_value = quantity * current_price
                profit = (current_price - avg_price) * quantity if avg_price > 0 else 0
                profit_percent = ((current_price - avg_price) / avg_price * 100) if avg_price > 0 else 0

                try:
                    name = get_name(ticker)[2] if get_name(ticker) != "Данные не найдены" else figi
                except:
                    name = figi

                position_data = {
                    'account_id': account_id,
                    'account_name': account_name,
                    'figi': figi,
                    'ticker': ticker,
                    'name': name,
                    'type': instrument_type,
                    'quantity': quantity,
                    'current_price': current_price,
                    'avg_price': avg_price,
                    'value': position_value,
                    'profit': profit,
                    'profit_percent': profit_percent
                }

                all_positions.append(position_data)
                total_portfolio_value += position_value

                # Суммируем по типам
                if instrument_type in portfolio_data['positions_by_type']:
                    portfolio_data['positions_by_type'][instrument_type] += position_value

        if not all_positions:
            print("📭 Портфель пуст", file=sys.stderr)
            return None

        total_profit = sum(p['profit'] for p in all_positions)
        total_cost = total_portfolio_value - total_profit
        total_profit_percent = (total_profit / total_cost * 100) if total_cost > 0 else 0

        portfolio_data.update({
            'total_portfolio_value': total_portfolio_value,
            'total_profit': total_profit,
            'total_cost': total_cost,
            'total_profit_percent': total_profit_percent,
            'positions': all_positions,
            'accounts_count': len(accounts.accounts),
            'positions_count': len(all_positions)
        })

        return portfolio_data


def main():
    """Основная функция - выводит JSON данные"""
    import sys
    data = get_portfolio_data()

    if data:
        # Выводим JSON в stdout для передачи в main.py
        print(json.dumps(data, ensure_ascii=False, default=str))
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()