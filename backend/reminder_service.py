import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from telegram import Bot

logger = logging.getLogger(__name__)

class ReminderService:
    def __init__(self, bot: Bot, storage, channel_id: str = None):
        self.bot = bot
        self.storage = storage
        self.channel_id = channel_id
        self.running = False
        self.check_interval = 30  # Перевіряти кожні 30 секунд
    
    async def start(self):
        """Запуск планувальника нагадувань"""
        self.running = True
        logger.info("🔔 Reminder service started")
        
        while self.running:
            try:
                await self.check_reminders()
            except Exception as e:
                logger.error(f"Error checking reminders: {e}")
            
            await asyncio.sleep(self.check_interval)
    
    async def stop(self):
        """Зупинка планувальника"""
        self.running = False
        logger.info("🔔 Reminder service stopped")
    
    async def check_reminders(self):
        """Перевірка та відправка нагадувань"""
        from datetime import timezone

        # Використовуємо UTC час для коректного порівняння
        now = datetime.now(timezone.utc)
        data = self.storage._load_raw()

        for user_id, notes in data.items():
            for note in notes:
                reminder_time = note.get('reminder_time')
                reminder_sent = note.get('reminder_sent', False)

                if reminder_time and not reminder_sent:
                    try:
                        # Парсимо час нагадування, підтримуючи різні формати
                        if reminder_time.endswith('Z'):
                            reminder_dt = datetime.fromisoformat(reminder_time.replace('Z', '+00:00'))
                        else:
                            reminder_dt = datetime.fromisoformat(reminder_time)

                        # Якщо час нагадування без timezone, припускаємо що це UTC
                        if reminder_dt.tzinfo is None:
                            reminder_dt = reminder_dt.replace(tzinfo=timezone.utc)

                        # Якщо час нагадування настав
                        if now >= reminder_dt:
                            await self.send_reminder(user_id, note)

                            # Позначаємо що нагадування відправлено
                            note['reminder_sent'] = True
                            self.storage._save_raw(data)

                            logger.info(f"✅ Reminder sent for note {note['id']} to user {user_id}")

                    except Exception as e:
                        logger.error(f"Error processing reminder for note {note.get('id')}: {e}")
    
    async def send_reminder(self, user_id: str, note: Dict):
        """Відправка нагадування користувачу"""
        try:
            title = note.get('title', 'Без назви')
            content = note.get('content', '')
            reminder_time = note.get('reminder_time', '')

            # Форматуємо час
            try:
                dt = datetime.fromisoformat(reminder_time)
                time_str = dt.strftime('%d.%m.%Y о %H:%M')
            except:
                time_str = reminder_time

            # Форматуємо контент - обрізаємо але зберігаємо структуру
            if len(content) > 200:
                content = content[:200] + "..."
            
            message = (
                f"<b>🔔 Нагадування!</b>\n\n"
                f"<b>📝 {self._escape_html(title)}</b>\n\n"
                f"{self._escape_html(content)}\n\n"
                f"<i>⏰ Заплановано на: {time_str}</i>"
            )
            
            # Відправляємо користувачу
            await self.bot.send_message(
                chat_id=int(user_id),
                text=message,
                parse_mode='HTML'
            )
            
            # Також відправляємо в канал (якщо налаштований)
            if self.channel_id:
                channel_message = (
                    f"<b>🔔 Нагадування #{note.get('id')}</b>\n\n"
                    f"<b>📝 {self._escape_html(title)}</b>\n"
                    f"<i>👤 Користувач: {user_id}</i>\n"
                    f"<i>⏰ {time_str}</i>\n\n"
                    f"{self._escape_html(content)}"
                )
                
                await self.bot.send_message(
                    chat_id=self.channel_id,
                    text=channel_message,
                    parse_mode='HTML'
                )
        
        except Exception as e:
            logger.error(f"Failed to send reminder to user {user_id}: {e}")
    
    def _escape_html(self, text: str) -> str:
        """Екранування HTML символів"""
        if not text:
            return ""
        return (text.replace('&', '&amp;')
                   .replace('<', '&lt;')
                   .replace('>', '&gt;'))
    
    async def schedule_reminder(self, user_id: str, note_id: int, reminder_time: str) -> bool:
        """Планування нагадування для нотатки"""
        try:
            data = self.storage._load_raw()
            user_id = str(user_id)
            
            if user_id not in data:
                return False
            
            for note in data[user_id]:
                if note['id'] == note_id:
                    note['reminder_time'] = reminder_time
                    note['reminder_sent'] = False
                    self.storage._save_raw(data)
                    
                    logger.info(f"⏰ Reminder scheduled for note {note_id} at {reminder_time}")
                    return True
            
            return False
        
        except Exception as e:
            logger.error(f"Error scheduling reminder: {e}")
            return False
    
    async def cancel_reminder(self, user_id: str, note_id: int) -> bool:
        """Скасування нагадування"""
        try:
            data = self.storage._load_raw()
            user_id = str(user_id)
            
            if user_id not in data:
                return False
            
            for note in data[user_id]:
                if note['id'] == note_id:
                    note['reminder_time'] = None
                    note['reminder_sent'] = False
                    self.storage._save_raw(data)
                    
                    logger.info(f"❌ Reminder cancelled for note {note_id}")
                    return True
            
            return False
        
        except Exception as e:
            logger.error(f"Error cancelling reminder: {e}")
            return False
    
    def get_pending_reminders(self, user_id: str) -> List[Dict]:
        """Отримання списку запланованих нагадувань користувача"""
        from datetime import timezone

        data = self.storage._load_raw()
        user_id = str(user_id)

        if user_id not in data:
            return []

        pending = []
        now = datetime.now(timezone.utc)

        for note in data[user_id]:
            reminder_time = note.get('reminder_time')
            reminder_sent = note.get('reminder_sent', False)

            if reminder_time and not reminder_sent:
                try:
                    # Парсимо час нагадування
                    if reminder_time.endswith('Z'):
                        reminder_dt = datetime.fromisoformat(reminder_time.replace('Z', '+00:00'))
                    else:
                        reminder_dt = datetime.fromisoformat(reminder_time)

                    # Якщо час нагадування без timezone, припускаємо що це UTC
                    if reminder_dt.tzinfo is None:
                        reminder_dt = reminder_dt.replace(tzinfo=timezone.utc)

                    if reminder_dt > now:
                        pending.append({
                            'note_id': note['id'],
                            'title': note.get('title', 'Без назви'),
                            'reminder_time': reminder_time,
                            'reminder_dt': reminder_dt.strftime('%d.%m.%Y %H:%M')
                        })
                except Exception as e:
                    logger.error(f"Error parsing reminder time {reminder_time}: {e}")

        # Сортуємо по часу
        pending.sort(key=lambda x: x['reminder_time'])
        return pending
