import os
import logging
from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env file
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)
from database.database import Database
from services.auth_service import AuthService
from bot.bot_handler import BotHandler

# Configure logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def main():
    # 1. Initialize SQLite database and ensure tables exist
    db = Database()
    db.create_tables()

    # 2. Instantiate the authentication service
    auth_service = AuthService(db)

    # 3. Retrieve bot token from environment variable or local config
    token = os.getenv("BOT_TOKEN")
    
    # 4. Build the Telegram application
    app = ApplicationBuilder().token(token).build()

    # 5. Inject services into bot_data for global access across handlers
    app.bot_data["db"] = db
    app.bot_data["auth_service"] = auth_service

    # 6. Instantiate your class-based BotHandler
    handler = BotHandler()

    # 7. Wire up handlers to application
    # Command handler for /start
    app.add_handler(CommandHandler("start", handler.start_command))
    
    # Callback query handler for inline button menu clicks
    app.add_handler(CallbackQueryHandler(handler.handle_callback_query))
    
    # Message handler for text inputs (Student ID & verification code entries)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handler.handle_message))

    logger.info("Bot application successfully initialized and running...")
    app.run_polling()

if __name__ == "__main__":
    main()