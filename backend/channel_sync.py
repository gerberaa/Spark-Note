import json
import os
from datetime import datetime
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

class ChannelSyncManager:
    """Менеджер для синхронізації повідомлень каналу"""
    
    def __init__(self, sync_file_path: str):
        self.sync_file_path = sync_file_path
        self._ensure_file()
    
    def _ensure_file(self):
        """Створює файл синхронізації якщо його немає"""
        os.makedirs(os.path.dirname(self.sync_file_path), exist_ok=True)
        if not os.path.exists(self.sync_file_path):
            with open(self.sync_file_path, 'w', encoding='utf-8') as f:
                json.dump([], f)
    
    def save_channel_message(self, message_data: Dict):
        """Зберігає повідомлення з каналу для синхронізації"""
        try:
            # Читаємо існуючі дані
            with open(self.sync_file_path, 'r', encoding='utf-8') as f:
                messages = json.load(f)
            
            # Додаємо нове повідомлення
            message_data['synced_at'] = datetime.utcnow().isoformat()
            messages.append(message_data)
            
            # Зберігаємо оновлені дані
            with open(self.sync_file_path, 'w', encoding='utf-8') as f:
                json.dump(messages, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Повідомлення збережено для синхронізації: {message_data.get('message_id')}")
            
        except Exception as e:
            logger.error(f"Помилка збереження повідомлення для синхронізації: {e}")
    
    def get_unprocessed_messages(self) -> List[Dict]:
        """Отримує необроблені повідомлення для синхронізації"""
        try:
            with open(self.sync_file_path, 'r', encoding='utf-8') as f:
                messages = json.load(f)
            
            # Фільтруємо необроблені повідомлення
            unprocessed = [msg for msg in messages if not msg.get('processed', False)]
            return unprocessed
            
        except Exception as e:
            logger.error(f"Помилка читання повідомлень для синхронізації: {e}")
            return []
    
    def mark_message_processed(self, message_id: int):
        """Позначає повідомлення як оброблене"""
        try:
            with open(self.sync_file_path, 'r', encoding='utf-8') as f:
                messages = json.load(f)
            
            # Знаходимо та позначаємо повідомлення як оброблене
            for msg in messages:
                if msg.get('message_id') == message_id:
                    msg['processed'] = True
                    msg['processed_at'] = datetime.utcnow().isoformat()
                    break
            
            # Зберігаємо оновлені дані
            with open(self.sync_file_path, 'w', encoding='utf-8') as f:
                json.dump(messages, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            logger.error(f"Помилка позначення повідомлення як оброблене: {e}")
    
    def clear_processed_messages(self):
        """Очищає оброблені повідомлення старіше певного часу"""
        try:
            with open(self.sync_file_path, 'r', encoding='utf-8') as f:
                messages = json.load(f)
            
            # Залишаємо тільки необроблені повідомлення
            unprocessed = [msg for msg in messages if not msg.get('processed', False)]
            
            with open(self.sync_file_path, 'w', encoding='utf-8') as f:
                json.dump(unprocessed, f, ensure_ascii=False, indent=2)
                
            logger.info(f"Очищено оброблені повідомлення, залишилось: {len(unprocessed)}")
            
        except Exception as e:
            logger.error(f"Помилка очищення повідомлень: {e}")