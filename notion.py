import os
import sys
import json
import subprocess
from datetime import datetime
from notion_client import Client
from dotenv import load_dotenv

load_dotenv()

NOTION_TOKEN = os.getenv("NOTION_TOKEN")
PORTFOLIO_DB_ID = os.getenv("NOTION_PORTFOLIO_DB_ID")
POSITIONS_DB_ID = os.getenv("NOTION_POSITIONS_DB_ID")


def run_tbank_and_get_data():
    """Запускает tbank.py и получает JSON данные"""
    try:
        result = subprocess.run(
            [sys.executable, "tbank.py"],
            capture_output=True,
            text=True,
            encoding='utf-8'
        )

        if result.returncode != 0:
            print(f"❌ Ошибка при выполнении tbank.py:")
            print(result.stderr)
            return None

        try:
            data = json.loads(result.stdout)
            print("✅ Данные из T-Bank успешно получены")
            return data
        except json.JSONDecodeError as e:
            print(f"❌ Ошибка парсинга JSON: {e}")
            print("Вывод tbank.py:")
            print(result.stdout[:500])
            return None

    except Exception as e:
        print(f"❌ Ошибка при запуске tbank.py: {e}")
        return None


def get_existing_positions(notion):
    """Получает все существующие позиции из базы данных"""
    try:
        # Получаем все страницы из базы позиций
        positions = {}
        has_more = True
        start_cursor = None

        while has_more:
            response = notion.databases.query(
                database_id=POSITIONS_DB_ID,
                start_cursor=start_cursor,
                page_size=100
            )

            for page in response["results"]:
                # Получаем тикер из свойств
                ticker = None
                if "Тикер" in page["properties"]:
                    ticker_content = page["properties"]["Тикер"].get("rich_text", [])
                    if ticker_content:
                        ticker = ticker_content[0]["text"]["content"]

                if ticker:
                    positions[ticker] = {
                        "page_id": page["id"],
                        "page": page
                    }

            has_more = response.get("has_more", False)
            start_cursor = response.get("next_cursor")

        print(f"📚 Найдено существующих позиций: {len(positions)}")
        return positions

    except Exception as e:
        print(f"❌ Ошибка при получении существующих позиций: {e}")
        return {}


def get_existing_portfolio_entries(notion):
    """Получает существующие записи портфеля за сегодня"""
    try:
        today = datetime.now().date().isoformat()

        # Ищем записи портфеля за сегодня
        response = notion.databases.query(
            database_id=PORTFOLIO_DB_ID,
            filter={
                "property": "Дата",
                "date": {
                    "equals": today
                }
            }
        )

        return response.get("results", [])

    except Exception as e:
        print(f"❌ Ошибка при поиске записей портфеля: {e}")
        return []


def update_portfolio_entry(notion, portfolio_data, existing_entries):
    """Обновляет существующую запись портфеля или создает новую"""
    try:
        if existing_entries:
            # Обновляем первую найденную запись за сегодня
            page_id = existing_entries[0]["id"]
            print(f"🔄 Обновляем существующую запись портфеля: {page_id}")

            properties = {
                "Общая стоимость": {
                    "number": portfolio_data.get('total_portfolio_value', 0)
                },
                "Общая прибыль": {
                    "number": portfolio_data.get('total_profit', 0)
                },
                "Доходность (%)": {
                    "number": portfolio_data.get('total_profit_percent', 0)
                },
                "Количество позиций": {
                    "number": portfolio_data.get('positions_count', 0)
                }
            }

            notion.pages.update(
                page_id=page_id,
                properties=properties
            )

            return page_id
        else:
            # Создаем новую запись
            print("🆕 Создаем новую запись портфеля")
            properties = {
                "Название": {
                    "title": [
                        {
                            "text": {
                                "content": f"Портфель {datetime.now().strftime('%Y-%m-%d %H:%M')}"
                            }
                        }
                    ]
                },
                "Дата": {
                    "date": {
                        "start": datetime.now().date().isoformat()
                    }
                },
                "Общая стоимость": {
                    "number": portfolio_data.get('total_portfolio_value', 0)
                },
                "Общая прибыль": {
                    "number": portfolio_data.get('total_profit', 0)
                },
                "Доходность (%)": {
                    "number": portfolio_data.get('total_profit_percent', 0)
                },
                "Количество позиций": {
                    "number": portfolio_data.get('positions_count', 0)
                }
            }

            page = notion.pages.create(
                parent={"database_id": PORTFOLIO_DB_ID},
                properties=properties
            )

            return page["id"]

    except Exception as e:
        print(f"❌ Ошибка при обновлении записи портфеля: {e}")
        return None


def update_or_create_position(notion, position, portfolio_page_id, existing_positions):
    """Обновляет существующую позицию или создает новую"""
    try:
        ticker = position['ticker']

        # Формируем название
        title = f"{ticker} - {position['name'][:50]}"

        properties = {
            "Название": {
                "title": [
                    {
                        "text": {
                            "content": title
                        }
                    }
                ]
            },
            "Тикер": {
                "rich_text": [
                    {
                        "text": {
                            "content": ticker
                        }
                    }
                ]
            },
            "FIGI": {
                "rich_text": [
                    {
                        "text": {
                            "content": position['figi']
                        }
                    }
                ]
            },
            "Тип": {
                "select": {
                    "name": get_type_name(position['type'])
                }
            },
            "Количество": {
                "number": position['quantity']
            },
            "Текущая цена": {
                "number": position['current_price']
            },
            "Средняя цена": {
                "number": position['avg_price']
            },
            "Стоимость": {
                "number": position['value']
            },
            "Прибыль": {
                "number": position['profit']
            },
            "Доходность (%)": {
                "number": position['profit_percent']
            },
            "Счет": {
                "rich_text": [
                    {
                        "text": {
                            "content": position['account_name']
                        }
                    }
                ]
            },
            "Дата": {
                "date": {
                    "start": datetime.now().date().isoformat()
                }
            },
            "Связь с портфелем": {
                "relation": [
                    {
                        "id": portfolio_page_id
                    }
                ]
            }
        }

        # Проверяем, существует ли уже такая позиция
        if ticker in existing_positions:
            # Обновляем существующую
            page_id = existing_positions[ticker]["page_id"]
            notion.pages.update(
                page_id=page_id,
                properties=properties
            )
            return page_id, "updated"
        else:
            # Создаем новую
            page = notion.pages.create(
                parent={"database_id": POSITIONS_DB_ID},
                properties=properties
            )
            return page["id"], "created"

    except Exception as e:
        print(f"❌ Ошибка при обработке позиции {position['ticker']}: {e}")
        return None, "error"


def get_type_name(instrument_type):
    """Преобразует тип инструмента в читаемое название"""
    type_mapping = {
        'share': 'Акция',
        'bond': 'Облигация',
        'etf': 'ETF',
        'currency': 'Валюта',
        'unknown': 'Другое'
    }
    return type_mapping.get(instrument_type, instrument_type)


def delete_old_positions(notion, current_tickers, existing_positions):
    """Удаляет позиции, которых больше нет в портфеле"""
    deleted_count = 0

    for ticker, pos_data in existing_positions.items():
        if ticker not in current_tickers:
            try:
                notion.pages.update(
                    page_id=pos_data["page_id"],
                    archived=True  # Архивируем вместо полного удаления
                )
                print(f"🗑️ Удалена позиция: {ticker}")
                deleted_count += 1
            except Exception as e:
                print(f"⚠️ Не удалось удалить {ticker}: {e}")

    return deleted_count


def add_portfolio_to_notion(portfolio_data):
    """Обновляет данные портфеля и позиции в Notion"""
    if not NOTION_TOKEN or not PORTFOLIO_DB_ID or not POSITIONS_DB_ID:
        print("❌ Не настроены переменные окружения")
        print("💡 Нужны: NOTION_TOKEN, NOTION_PORTFOLIO_DB_ID, NOTION_POSITIONS_DB_ID")
        return False

    try:
        notion = Client(auth=NOTION_TOKEN)

        # Получаем существующие записи
        existing_portfolios = get_existing_portfolio_entries(notion)
        existing_positions = get_existing_positions(notion)

        # Шаг 1: Обновляем или создаем запись портфеля
        portfolio_page_id = update_portfolio_entry(notion, portfolio_data, existing_portfolios)
        if not portfolio_page_id:
            return False

        # Шаг 2: Обрабатываем все позиции (обновляем или создаем)
        positions = portfolio_data.get('positions', [])
        if not positions:
            print("⚠️ Нет позиций для обработки")
            return True

        print(f"\n📊 Обрабатываем {len(positions)} позиций...")
        print("-" * 50)

        # Сортируем позиции по стоимости
        positions_sorted = sorted(positions, key=lambda x: x['value'], reverse=True)

        updated_count = 0
        created_count = 0

        for i, position in enumerate(positions_sorted, 1):
            print(f"{i}. {position['ticker']} - {position['name'][:30]}... ", end="")
            result_id, action = update_or_create_position(notion, position, portfolio_page_id, existing_positions)

            if result_id:
                if action == "updated":
                    print(f"🔄 обновлено")
                    updated_count += 1
                elif action == "created":
                    print(f"✨ создано")
                    created_count += 1
            else:
                print(f"❌ ошибка")

        print("-" * 50)

        # Шаг 3: Удаляем позиции, которых больше нет в портфеле
        current_tickers = {pos['ticker'] for pos in positions}
        deleted_count = delete_old_positions(notion, current_tickers, existing_positions)

        # Выводим статистику
        print(f"\n📈 Статистика обновления:")
        print(f"  ✨ Создано новых позиций: {created_count}")
        print(f"  🔄 Обновлено позиций: {updated_count}")
        print(f"  🗑️ Удалено позиций: {deleted_count}")
        print(f"  📊 Всего позиций в портфеле: {len(positions)}")

        # Статистика по типам активов
        print("\n📈 Распределение по типам активов:")
        type_stats = {}
        for pos in positions:
            type_name = get_type_name(pos['type'])
            type_stats[type_name] = type_stats.get(type_name, 0) + 1

        for type_name, count in type_stats.items():
            print(f"  {type_name}: {count} позиций")

        return True

    except Exception as e:
        print(f"❌ Ошибка при обновлении данных в Notion: {e}")

        if hasattr(e, 'response'):
            print(f"Статус: {e.response.status_code if hasattr(e.response, 'status_code') else 'N/A'}")
            print(f"Ответ: {e.response.text if hasattr(e.response, 'text') else 'N/A'}")

        return False


def main():
    print("🚀 T-Bank → Notion Integration (синхронизация с обновлением)")
    print("=" * 60)

    # Получаем данные из T-Bank
    portfolio_data = run_tbank_and_get_data()

    if not portfolio_data:
        print("❌ Не удалось получить данные")
        return

    # Выводим сводку
    print(f"\n📊 Получены данные:")
    print(f"  - Общая стоимость: {portfolio_data.get('total_portfolio_value', 0):,.2f} ₽")
    print(f"  - Общая прибыль: {portfolio_data.get('total_profit', 0):+,.2f} ₽")
    print(f"  - Количество позиций: {portfolio_data.get('positions_count', 0)}")
    print(f"  - Количество счетов: {portfolio_data.get('accounts_count', 0)}")

    # Синхронизируем с Notion
    success = add_portfolio_to_notion(portfolio_data)

    if success:
        print("\n🎉 Синхронизация завершена успешно!")
        print("📝 Данные в Notion обновлены:")
        print("   - Обновлена запись портфеля за сегодня")
        print("   - Все позиции синхронизированы (созданы/обновлены/удалены)")
    else:
        print("\n❌ Синхронизация завершена с ошибками")


if __name__ == "__main__":
    main()