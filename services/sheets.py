import gspread
from oauth2client.service_account import ServiceAccountCredentials
from config import config
import asyncio

SCOPE = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]

class GoogleSheetsService:
    def __init__(self):
        self.client = None
        self.sheet = None

    async def connect(self):
        # In a real async bot, we might want to run this in an executor if it blocks,
        # but for simplicity/start-up we'll do it direct or assume fast.
        # gspread is sync by default.
        try:
            creds = ServiceAccountCredentials.from_json_keyfile_name(
                config.GOOGLE_SHEETS_CREDENTIALS_FILE, SCOPE
            )
            self.client = gspread.authorize(creds)
            # Open a default sheet or specific one. For now just try opening by name 'BotUsers'
            # Users must create this sheet or we can create it.
            try:
                self.sheet = self.client.open("BotUsers").sheet1
            except gspread.SpreadsheetNotFound:
                print("Spreadsheet 'BotUsers' not found. Please create it and share with the service account.")
        except Exception as e:
            print(f"Failed to connect to Google Sheets: {e}")

    async def append_user(self, user_data: list):
        if not self.sheet:
            await self.connect()
        
        if self.sheet:
            # Run blocking call in executor
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(None, self.sheet.append_row, user_data)
        else:
            print("Google Sheet not active, skipping save.")

sheets_service = GoogleSheetsService()
