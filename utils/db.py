import json
import os
import aiofiles

MENUS_FILE = "menus.json"
USERS_FILE = "users.json"

class Database:
    def __init__(self):
        self.menus = {}
        self.users = {}
        self._ensure_files()

    def _ensure_files(self):
        if not os.path.exists(MENUS_FILE):
            with open(MENUS_FILE, "w") as f:
                json.dump({}, f)
        if not os.path.exists(USERS_FILE):
             with open(USERS_FILE, "w") as f:
                json.dump({}, f)

    async def load_data(self):
        async with aiofiles.open(MENUS_FILE, "r") as f:
            content = await f.read()
            self.menus = json.loads(content) if content else {}
        
        async with aiofiles.open(USERS_FILE, "r") as f:
            content = await f.read()
            self.users = json.loads(content) if content else {}

    async def save_menus(self):
        async with aiofiles.open(MENUS_FILE, "w") as f:
            await f.write(json.dumps(self.menus, indent=4))

    async def save_users(self):
        async with aiofiles.open(USERS_FILE, "w") as f:
            await f.write(json.dumps(self.users, indent=4))
    
    async def add_user(self, user_id, data):
        self.users[str(user_id)] = data
        await self.save_users()

    def get_user(self, user_id):
        return self.users.get(str(user_id))

    async def add_menu(self, menu_name, menu_data):
        self.menus[menu_name] = menu_data
        await self.save_menus()
    
    def get_menus(self):
        return self.menus

    async def delete_menu(self, menu_name):
        if menu_name in self.menus:
            del self.menus[menu_name]
            await self.save_menus()
            return True
        return False

db = Database()
