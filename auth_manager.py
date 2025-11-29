import json
import os

class AuthManager:
    def __init__(self, file_path="users.json"):
        self.file_path = file_path
        self.users = self.load_users()

    def load_users(self):
        if not os.path.exists(self.file_path):
            return {}
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {}

    def save_users(self):
        with open(self.file_path, 'w', encoding='utf-8') as f:
            json.dump(self.users, f, indent=4, ensure_ascii=False)

    def is_authorized(self, user_id):
        return str(user_id) in self.users

    def add_user(self, user_id, username=None):
        self.users[str(user_id)] = {"username": username}
        self.save_users()

    def remove_user(self, user_id):
        if str(user_id) in self.users:
            del self.users[str(user_id)]
            self.save_users()
            return True
        return False

    def get_all_users(self):
        return self.users
