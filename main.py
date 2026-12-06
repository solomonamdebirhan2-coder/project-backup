
import os
import logging

from dotenv import load_dotenv

from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
)

from database.database import Database
from services.auth_service import AuthService
from bot.bot_handler import BotHandler


# ==========================================
# 1. LOAD ENVIRONMENT VARIABLES
# ==========================================

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")


# ==========================================
# 2. CONFIGURE LOGGING
# ==========================================

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)


# ==========================================
# 3. MAIN APPLICATION
# ==========================================

def main():

    if not TOKEN:
        raise ValueError(
            "BOT_TOKEN is missing. Check your .env file."
        )

    # Connect to the existing SQLite database.
    db_service = Database()

    try:

        # Create authentication service.
        auth_service = AuthService(db_service)

        # Create Telegram application.
        app = ApplicationBuilder().token(TOKEN).build()

        # Inject services into BotHandler.
        bot_handler = BotHandler(
            db_service=db_service,
            auth_service=auth_service
        )

        # ==========================================
        # 4. REGISTER TELEGRAM HANDLERS
        # ==========================================

        # Start command.
        app.add_handler(
            CommandHandler(
                "start",
                bot_handler.start_command
            )
        )

        # Inline keyboard buttons.
        app.add_handler(
            CallbackQueryHandler(
                bot_handler.handle_callback_query
            )
        )

        # Normal text messages.
        app.add_handler(
            MessageHandler(
                filters.TEXT & ~filters.COMMAND,
                bot_handler.handle_text_message
            )
        )

        # ==========================================
        # 5. START BOT
        # ==========================================

        print("----------------------------------")
        print("Database connected successfully.")
        print("Authentication service connected.")
        print("BotHandler connected successfully.")
        print("Telegram bot is polling and ready.")
        print("----------------------------------")

        app.run_polling()

    finally:

        # Close database after bot stops.
        db_service.close()


# ==========================================
# 6. RUN APPLICATION
# ==========================================

if __name__ == "__main__":
    main()
