import json
import os
import asyncio
from datetime import datetime
from typing import List, Dict, Optional

class NotesStorage:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.data_dir = os.path.dirname(file_path)
        self._ensure_file()

    def _ensure_file(self):
        os.makedirs(os.path.dirname(self.file_path), exist_ok=True)
        if not os.path.exists(self.file_path):
            with open(self.file_path, 'w', encoding='utf-8') as f:
                json.dump({}, f)

    def _load_raw(self) -> Dict:
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # Якщо data є списком (старий формат), повертаємо порожній словник
                if isinstance(data, list):
                    return {}  # Видаляємо старі дані без прив'язки до користувача
                return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _save_raw(self, data: Dict):
        with open(self.file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    async def get_notes(self, user_id: str) -> List[Dict]:
        data = self._load_raw()
        return data.get(str(user_id), [])

    async def create_note(self, user_id: str, title: str, content: str, color: str = "purple", message_id: Optional[int] = None, images: Optional[List[Dict]] = None, reminder_time: Optional[str] = None) -> Dict:
        data = self._load_raw()
        user_id = str(user_id)
        if user_id not in data:
            data[user_id] = []
        
        # Generate ID (using timestamp for consistency with frontend)
        note_id = int(datetime.now().timestamp() * 1000)
        
        new_note = {
            'id': note_id,
            'user_id': user_id,
            'title': title,
            'content': content,
            'color': color,
            'date': datetime.now().isoformat(),
            'message_id': message_id,
            'images': images or [],
            'reminder_time': reminder_time,
            'reminder_sent': False
        }
        
        data[user_id].insert(0, new_note)
        self._save_raw(data)
        return new_note

    async def update_note(self, user_id: str, note_id: int, title: str, content: str, message_id: Optional[int] = None, color: str = "purple", images: Optional[List[Dict]] = None, reminder_time: Optional[str] = None) -> Optional[Dict]:
        data = self._load_raw()
        user_id = str(user_id)
        if user_id not in data:
            return None
            
        for note in data[user_id]:
            if note['id'] == note_id:
                note['title'] = title
                note['content'] = content
                note['color'] = color
                note['date'] = datetime.now().isoformat()
                if message_id is not None:
                    note['message_id'] = message_id
                if images is not None:
                    note['images'] = images
                if reminder_time is not None:
                    note['reminder_time'] = reminder_time
                    note['reminder_sent'] = False
                self._save_raw(data)
                return note
        return None

    async def delete_note(self, user_id: str, note_id: int) -> Optional[Dict]:
        data = self._load_raw()
        user_id = str(user_id)
        if user_id not in data:
            return None
            
        for i, note in enumerate(data[user_id]):
            if note['id'] == note_id:
                deleted_note = data[user_id].pop(i)
                self._save_raw(data)
                return deleted_note
        return None

    async def get_note(self, user_id: str, note_id: int) -> Optional[Dict]:
        data = self._load_raw()
        user_id = str(user_id)
        if user_id not in data:
            return None
        for note in data[user_id]:
            if note['id'] == note_id:
                return note
        return None
    
    async def sync_with_channel(self, channel_notes: list):
        """Синхронізація локальних нотаток з каналом"""
        data = self._load_raw()
        
        for channel_note in channel_notes:
            user_id = str(channel_note['user_id'])
            note_id = channel_note['id']
            
            if user_id not in data:
                data[user_id] = []
                
            # Перевіряємо, чи існує нотатка локально
            local_note = None
            for note in data[user_id]:
                if note['id'] == note_id:
                    local_note = note
                    break
                    
            if local_note:
                # Оновлюємо існуючу нотатку
                local_note.update(channel_note)
            else:
                # Додаємо нову нотатку
                data[user_id].append(channel_note)
                
        # Сортуємо нотатки по даті
        for user_id in data:
            data[user_id].sort(key=lambda x: x['date'], reverse=True)
            
        self._save_raw(data)
        return data
    
    def get_shared_notes(self):
        """Отримання публічних нотаток"""
        try:
            shared_file = os.path.join(self.data_dir, 'shared_notes.json')
            if os.path.exists(shared_file):
                with open(shared_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return {}
        except Exception as e:
            print(f"Error loading shared notes: {e}")
            return {}
    
    def save_shared_notes(self, shared_notes):
        """Збереження публічних нотаток"""
        try:
            shared_file = os.path.join(self.data_dir, 'shared_notes.json')
            with open(shared_file, 'w', encoding='utf-8') as f:
                json.dump(shared_notes, f, ensure_ascii=False, indent=2)
            print("Shared notes saved successfully")
        except Exception as e:
            print(f"Error saving shared notes: {e}")
    
    def add_note(self, user_id: str, note: dict):
        """Додавання готової нотатки для користувача"""
        data = self._load_raw()
        user_id = str(user_id)
        if user_id not in data:
            data[user_id] = []
        
        data[user_id].insert(0, note)
        self._save_raw(data)

    async def get_all_notes_with_reminders(self) -> List[Dict]:
        data = self._load_raw()
        notes_with_reminders = []
        for user_id, notes in data.items():
            for note in notes:
                if note.get('reminder_time') and not note.get('reminder_sent', False):
                    notes_with_reminders.append(note)
        return notes_with_reminders

    async def mark_reminder_sent(self, user_id: str, note_id: int):
        data = self._load_raw()
        user_id = str(user_id)
        if user_id in data:
            for note in data[user_id]:
                if note['id'] == note_id:
                    note['reminder_sent'] = True
                    self._save_raw(data)
                    return
