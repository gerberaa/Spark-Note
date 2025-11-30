import random
import string
import time
import json
import os
import hashlib
from typing import Dict, Optional

class AuthManager:
    def __init__(self, data_dir: str = None):
        # code -> { 'ts': float, 'status': str, 'user_id': str|None, 'user_data': dict|None }
        self.pending_codes: Dict[str, dict] = {}
        # user_id -> { 'user_data': dict, 'last_update': float }
        self.user_sessions: Dict[str, dict] = {}
        
        # Шлях до файлу з паролями
        if data_dir is None:
            data_dir = os.path.join(os.path.dirname(__file__), '..', 'data')
        self.passwords_file = os.path.join(data_dir, 'passwords.json')
        self.passwords: Dict[str, str] = self._load_passwords()
        
        # Стан очікування пароля: user_id -> {'code': str, 'action': 'register'|'login'}
        self.pending_password: Dict[str, dict] = {}

    def _load_passwords(self) -> Dict[str, str]:
        """Завантаження паролів з файлу"""
        try:
            if os.path.exists(self.passwords_file):
                with open(self.passwords_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Error loading passwords: {e}")
        return {}
    
    def _save_passwords(self):
        """Збереження паролів у файл"""
        try:
            os.makedirs(os.path.dirname(self.passwords_file), exist_ok=True)
            with open(self.passwords_file, 'w', encoding='utf-8') as f:
                json.dump(self.passwords, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Error saving passwords: {e}")
    
    def _hash_password(self, password: str) -> str:
        """Хешування пароля"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def is_registered(self, user_id: str) -> bool:
        """Перевірка чи користувач вже зареєстрований (має пароль)"""
        return str(user_id) in self.passwords
    
    def register_password(self, user_id: str, password: str) -> bool:
        """Реєстрація нового пароля для користувача"""
        user_id = str(user_id)
        if user_id in self.passwords:
            return False  # Вже зареєстрований
        
        self.passwords[user_id] = self._hash_password(password)
        self._save_passwords()
        return True
    
    def verify_password(self, user_id: str, password: str) -> bool:
        """Перевірка пароля користувача"""
        user_id = str(user_id)
        if user_id not in self.passwords:
            return False
        
        return self.passwords[user_id] == self._hash_password(password)
    
    def change_password(self, user_id: str, old_password: str, new_password: str) -> bool:
        """Зміна пароля"""
        user_id = str(user_id)
        if not self.verify_password(user_id, old_password):
            return False
        
        self.passwords[user_id] = self._hash_password(new_password)
        self._save_passwords()
        return True
    
    def set_pending_password(self, user_id: str, code: str, action: str):
        """Встановити очікування вводу пароля"""
        self.pending_password[str(user_id)] = {
            'code': code,
            'action': action,  # 'register' або 'login'
            'ts': time.time()
        }
    
    def get_pending_password(self, user_id: str) -> Optional[dict]:
        """Отримати стан очікування пароля"""
        return self.pending_password.get(str(user_id))
    
    def clear_pending_password(self, user_id: str):
        """Очистити очікування пароля"""
        user_id = str(user_id)
        if user_id in self.pending_password:
            del self.pending_password[user_id]

    def create_code(self) -> str:
        """Генерація 6-значного коду"""
        code = ''.join(random.choices(string.digits, k=6))
        self.pending_codes[code] = {
            'ts': time.time(),
            'status': 'pending',
            'user_id': None,
            'user_data': None
        }
        self._cleanup()
        return code

    def verify_code(self, code: str, user_id: str, user_data: dict = None) -> bool:
        """Верифікація коду (після успішного вводу пароля)"""
        if code in self.pending_codes:
            self.pending_codes[code]['status'] = 'authenticated'
            self.pending_codes[code]['user_id'] = user_id
            self.pending_codes[code]['user_data'] = user_data
            
            if user_data:
                self.user_sessions[user_id] = {
                    'user_data': user_data,
                    'last_update': time.time()
                }
            
            return True
        return False
    
    def is_code_valid(self, code: str) -> bool:
        """Перевірка чи код існує і не застарілий"""
        if code not in self.pending_codes:
            return False
        return time.time() - self.pending_codes[code]['ts'] < 600  # 10 хвилин

    def get_status(self, code: str) -> Optional[dict]:
        return self.pending_codes.get(code)
    
    def get_user_data(self, user_id: str) -> Optional[dict]:
        """Отримання даних користувача з довгострокового сховища"""
        session = self.user_sessions.get(user_id)
        if session:
            return session['user_data']
        return None
    
    def update_user_data(self, user_id: str, user_data: dict):
        """Оновлення даних користувача"""
        self.user_sessions[user_id] = {
            'user_data': user_data,
            'last_update': time.time()
        }

    def _cleanup(self):
        now = time.time()
        # Видаляємо коди старші 10 хвилин
        expired_codes = [c for c, data in self.pending_codes.items() if now - data['ts'] > 600]
        for c in expired_codes:
            del self.pending_codes[c]
            
        # Видаляємо сесії старші 30 днів
        expired_sessions = [uid for uid, data in self.user_sessions.items() if now - data['last_update'] > 30 * 24 * 3600]
        for uid in expired_sessions:
            del self.user_sessions[uid]
        
        # Видаляємо pending_password старші 10 хвилин
        expired_pending = [uid for uid, data in self.pending_password.items() if now - data['ts'] > 600]
        for uid in expired_pending:
            del self.pending_password[uid]
