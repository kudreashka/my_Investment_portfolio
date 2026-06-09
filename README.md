# 💰 Asset Tracker

A personal project to aggregate the value of all my assets across different platforms in one place. Instead of checking multiple apps, I get a real-time summary right in Telegram.

## 📊 Data Sources
*   **Proprietary database**
*   **Stock exchanges**
*   **Cryptocurrency exchanges**
*   **T-Investments** (Tinkoff portfolio)

## ⚙️ How It Works
Requests are sent via a Telegram bot. The bot collects data from the sources above and calculates the current total value. All information is also synchronized with **Notion** for visual dashboards.

## 🛠️ Tech Stack
*   **Language:** Python 3
*   **Core:** python-telegram-bot
*   **APIs:**
    *   `T-Invest API` (tinkoff-investments)
    *   `ccxt` (Cryptocurrency exchanges)
    *   `notion-client` (Notion sync)
*   **Database:** PostgreSQL
*   **Logging:** Standard `logging` module

## ⚠️ Important Notice
This is primarily a **personal project** created for my own needs. My main goals are to:
1.  Quickly check my net worth in a convenient format.
2.  Practice writing production-ready Python code.

Therefore, the project might contain bugs, unfinished features, or sub-optimal architectural decisions. I am continuously learning and will be improving it over time.
