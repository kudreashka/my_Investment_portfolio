import asyncio
import logging
import subprocess
import sys
import json
import os
from dotenv import load_dotenv
from datetime import datetime
from aiogram import Bot, Dispatcher, types
from aiogram.filters.command import Command
from aiogram import F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove, InlineKeyboardButton, \
    InlineKeyboardMarkup
from integration import main as get_stock_price


class StockStates(StatesGroup):
    waiting_for_ticker = State()  # Состояние ожидания тикера

load_dotenv()

# Включаем логирование, чтобы не пропустить важные сообщения
logging.basicConfig(level=logging.INFO)
# Объект бота
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
bot = Bot(token=TOKEN)
# Диспетчер
dp = Dispatcher()

# Путь к файлу синхронизации с Notion
NOTION_SCRIPT_PATH = os.path.join(os.path.dirname(__file__), "notion.py")  # или "notion.py"


# Хэндлер на команду /start
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    kb = [
        [types.KeyboardButton(text='📊 Узнать стоимость акции')],
        [types.KeyboardButton(text='💰 Портфель')],
        [types.KeyboardButton(text='➕ Добавить акции в портфель')],
        [types.KeyboardButton(text='➖ Убрать акции из портфеля')],
        [types.KeyboardButton(text='📰 Новости')],
        [types.KeyboardButton(text='🔄 Синхронизировать с Notion')]  # Новая кнопка
    ]
    keyboard = types.ReplyKeyboardMarkup(
        keyboard=kb,
        resize_keyboard=True)
    await message.answer(
        "Привет! Я Бот который может подсказать стоимость акций или криптовалюты.\n\n"
        "📌 Доступные команды:\n"
        "• Узнать стоимость акции - получить цену по тикеру\n"
        "• Портфель - посмотреть ваш портфель\n"
        "• Добавить/Убрать акции - управление портфелем\n"
        "• Новости - свежие новости рынка\n"
        "• Синхронизировать с Notion - обновить данные в Notion",
        reply_markup=keyboard
    )


@dp.message(F.text.lower() == "узнать стоимость акции")
async def with_puree(message: types.Message, state: FSMContext):
    await message.reply(
        "Укажите тикер (например: AAPL). Для Криптовалют необходимо указать тикер в формате 'тикерusd' (например: BTCUSD).")
    await state.set_state(StockStates.waiting_for_ticker)


@dp.message(F.text.lower() == "🔄 синхронизировать с notion")
async def sync_with_notion(message: types.Message):
    """Запускает синхронизацию портфеля с Notion"""
    # Отправляем сообщение о начале синхронизации
    status_message = await message.answer(
        "🔄 Начинаю синхронизацию с Notion...\n"
        "Это может занять несколько секунд. Пожалуйста, подождите."
    )

    try:
        # Запускаем main.py (notion.py) как отдельный процесс
        result = subprocess.run(
            [sys.executable, NOTION_SCRIPT_PATH],
            capture_output=True,
            text=True,
            encoding='utf-8',
            timeout=60  # Таймаут 60 секунд
        )

        # Проверяем результат выполнения
        if result.returncode == 0:
            # Парсим вывод для получения статистики
            try:
                # Пытаемся найти статистику в выводе
                output_lines = result.stdout.split('\n')
                stats = []
                for line in output_lines:
                    if '✅' in line or '📊' in line or '✨' in line or '🔄' in line:
                        stats.append(line)

                # Формируем ответ
                response = "✅ **Синхронизация с Notion завершена успешно!**\n\n"
                response += "📊 **Результаты синхронизации:**\n"

                if stats:
                    for stat in stats[:10]:  # Показываем первые 10 строк статистики
                        response += f"{stat}\n"
                else:
                    response += "Данные успешно обновлены в Notion\n"

                # Добавляем время синхронизации
                response += f"\n🕐 Время синхронизации: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

                # Добавляем кнопку для просмотра в Notion
                keyboard = InlineKeyboardMarkup(
                    inline_keyboard=[
                        [InlineKeyboardButton(
                            text="📊 Открыть Notion",
                            url="https://www.notion.so/your-workspace"  # Замените на вашу ссылку
                        )],
                        [InlineKeyboardButton(
                            text="🔄 Обновить портфель",
                            callback_data="refresh_portfolio"
                        )]
                    ]
                )

                await status_message.edit_text(response, parse_mode="Markdown", reply_markup=keyboard)

            except Exception as e:
                await status_message.edit_text(
                    f"✅ Синхронизация завершена успешно!\n\n"
                    f"Данные обновлены в Notion.\n"
                    f"🕐 Время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                )
        else:
            # Если произошла ошибка
            error_msg = result.stderr if result.stderr else "Неизвестная ошибка"
            await status_message.edit_text(
                f"❌ **Ошибка синхронизации с Notion**\n\n"
                f"```\n{error_msg[:500]}\n```\n\n"
                f"Проверьте:\n"
                f"• Подключение к интернету\n"
                f"• Настройки токенов в .env файле\n"
                f"• Доступ к базе данных Notion",
                parse_mode="Markdown"
            )

    except subprocess.TimeoutExpired:
        await status_message.edit_text(
            "⚠️ **Синхронизация превысила время ожидания**\n\n"
            "Проверьте подключение к интернету и попробуйте снова."
        )
    except FileNotFoundError:
        await status_message.edit_text(
            f"❌ **Файл {NOTION_SCRIPT_PATH} не найден**\n\n"
            "Убедитесь, что файл main.py (notion.py) находится в той же папке, что и бот."
        )
    except Exception as e:
        await status_message.edit_text(
            f"❌ **Непредвиденная ошибка:**\n\n"
            f"```\n{str(e)}\n```"
        )


@dp.callback_query(F.data == "get_price")
async def stock_price_callback(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer(
        "Укажите тикер (например: AAPL):")
    await state.set_state(StockStates.waiting_for_ticker)
    await callback.answer()


@dp.callback_query(F.data == "refresh_portfolio")
async def refresh_portfolio_callback(callback: types.CallbackQuery):
    """Обработчик кнопки обновления портфеля"""
    await callback.answer("🔄 Обновляю данные...")
    # Запускаем синхронизацию
    await sync_with_notion(callback.message)
    await callback.answer()


@dp.message(F.text.lower() == "💰 портфель")
async def show_portfolio(message: types.Message):
    """Показывает текущий портфель"""
    try:
        # Запускаем tbank.py для получения данных
        result = subprocess.run(
            [sys.executable, "tbank.py"],
            capture_output=True,
            text=True,
            encoding='utf-8',
            timeout=30
        )

        if result.returncode == 0:
            # Парсим JSON данные
            try:
                data = json.loads(result.stdout)

                # Формируем сообщение с данными портфеля
                response = "💰 **Ваш инвестиционный портфель**\n\n"
                response += f"📊 **Общая стоимость:** {data.get('total_portfolio_value', 0):,.2f} ₽\n"
                response += f"📈 **Общая прибыль:** {data.get('total_profit', 0):+,.2f} ₽\n"
                response += f"📊 **Доходность:** {data.get('total_profit_percent', 0):+.2f}%\n"
                response += f"📦 **Количество позиций:** {data.get('positions_count', 0)}\n"
                response += f"🏦 **Количество счетов:** {data.get('accounts_count', 0)}\n\n"

                response += "**📋 Топ-5 позиций:**\n"
                positions = data.get('positions', [])
                sorted_positions = sorted(positions, key=lambda x: x['value'], reverse=True)[:5]

                for i, pos in enumerate(sorted_positions, 1):
                    response += f"{i}. *{pos['ticker']}* - {pos['name'][:20]}\n"
                    response += f"   💰 {pos['value']:,.2f} ₽ | 📈 {pos['profit_percent']:+.2f}%\n"

                keyboard = InlineKeyboardMarkup(
                    inline_keyboard=[
                        [InlineKeyboardButton(
                            text="🔄 Обновить данные",
                            callback_data="refresh_portfolio"
                        )],
                        [InlineKeyboardButton(
                            text="📊 Полный отчет в Notion",
                            url="https://www.notion.so/your-workspace"
                        )]
                    ]
                )

                await message.answer(response, parse_mode="Markdown", reply_markup=keyboard)

            except json.JSONDecodeError:
                await message.answer("❌ Ошибка при получении данных портфеля")
        else:
            await message.answer("❌ Не удалось получить данные портфеля. Проверьте подключение.")

    except Exception as e:
        await message.answer(f"❌ Ошибка: {str(e)}")


@dp.message(F.text.lower() == "📰 новости")
async def show_news(message: types.Message):
    """Показывает новости (заглушка)"""
    await message.answer(
        "📰 **Новости рынка**\n\n"
        "Функция в разработке. Скоро здесь появятся свежие новости!\n\n"
        "А пока вы можете:\n"
        "• Синхронизировать портфель с Notion\n"
        "• Узнать стоимость акций\n"
        "• Управлять своим портфелем",
        parse_mode="Markdown"
    )


@dp.message(F.text.lower() == "➕ добавить акции в портфель")
async def add_to_portfolio(message: types.Message):
    """Добавление акций в портфель"""
    await message.answer(
        "📝 **Добавление акций в портфель**\n\n"
        "Функция в разработке. Скоро вы сможете добавлять акции вручную.\n\n"
        "Пока что все акции автоматически синхронизируются из T-Bank при нажатии кнопки 'Синхронизировать с Notion'.",
        parse_mode="Markdown"
    )


@dp.message(F.text.lower() == "➖ убрать акции из портфеля")
async def remove_from_portfolio(message: types.Message):
    """Удаление акций из портфеля"""
    await message.answer(
        "🗑️ **Удаление акций из портфеля**\n\n"
        "Функция в разработке.\n\n"
        "Сейчас удаление акций происходит автоматически при синхронизации - если позиция закрыта в T-Bank, она удаляется из портфеля.",
        parse_mode="Markdown"
    )


@dp.message(StockStates.waiting_for_ticker)
async def process_ticker(message: types.Message, state: FSMContext):
    await message.answer(f"🔍 Ищу информацию по {message.text.upper()}...")
    try:
        result = get_stock_price(message.text.strip().upper())
        main_kb_2 = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="📈 Профиль Тикера", url=result[1])],
                [InlineKeyboardButton(text="🔄 Узнать стоимость акции", callback_data="get_price")]
            ]
        )

        await message.answer(f"📊 Результат: {(result[0])}", reply_markup=main_kb_2)

    except Exception as e:
        await message.answer(f"❌ Ошибка: {str(e)}")

    await state.clear()


# Запуск процесса поллинга новых апдейтов
async def main():
    print("🚀 Бот запущен!")
    print("Доступные функции:")
    print("  • Синхронизация с Notion")
    print("  • Получение стоимости акций")
    print("  • Просмотр портфеля")
    print("  • Управление портфелем")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())