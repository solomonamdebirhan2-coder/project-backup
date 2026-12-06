from dotenv import load_dotenv
import os
#Load environment variables from .env file
load_dotenv()
#Extract environment variables
BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("CRITITCAL: BOT_TOKEN is not set in the environment variables or .env file.")


