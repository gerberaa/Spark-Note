import os
import logging
import json
import ssl
import aiohttp
from datetime import datetime
from typing import Dict, List, Optional
from telegram import Bot
from telegram.error import TelegramError
from channel_sync import ChannelSyncManager

logger = logging.getLogger(__name__)

class TelegramService:
    def __init__(self, bot: Bot, channel_id: str = None):
        self.bot = bot
        self.channel_id = channel_id or os.getenv('CHANNEL_ID')
        if not self.channel_id:
            logger.warning("Не вказано ID каналу. Синхронізація недоступна.")
        
        # Ініціалізуємо менеджер синхронізації
        data_dir = os.path.join(os.path.dirname(__file__), '..', 'data')
        sync_file = os.path.join(data_dir, 'channel_sync.json')
        self.sync_manager = ChannelSyncManager(sync_file)
    
    def _escape_html(self, text: str) -> str:
        """Екранування HTML символів"""
        if not text:
            return ""
        return (text.replace('&', '&amp;')
                   .replace('<', '&lt;')
                   .replace('>', '&gt;')
                   .replace('"', '&quot;')
                   .replace("'", '&#x27;'))
        
    async def send_note(self, note_data: Dict) -> Optional[int]:
        """Надсилання нотатки в канал"""
        if not self.channel_id:
            logger.warning("Немає ID каналу для надсилання нотатки")
            return None
            
        try:
            # Формуємо повідомлення для каналу
            message_data = {
                'type': 'note',
                'action': 'create',
                'note_id': note_data.get('id'),
                'user_id': note_data.get('user_id'),
                'title': note_data.get('title'),
                'content': note_data.get('content'),
                'date': note_data.get('date'),
                'timestamp': datetime.utcnow().isoformat()
            }
            
            # Створюємо текст повідомлення
            text = f"#нотатка_{note_data.get('id')}\n"
            text += f"<b>{self._escape_html(note_data.get('title', ''))}</b>\n\n"
            text += f"{self._escape_html(note_data.get('content', ''))}\n\n"
            text += f"👤 User: {note_data.get('user_id')}\n"
            text += f"📅 Created: {note_data.get('date')}\n\n"
            text += f"<code>{self._escape_html(json.dumps(message_data, ensure_ascii=False))}</code>"
            
            message = await self.bot.send_message(
                chat_id=self.channel_id,
                text=text,
                parse_mode='HTML'
            )
            
            logger.info(f"Нотатка {note_data.get('id')} надіслана в канал: {message.message_id}")
            return message.message_id
            
        except Exception as e:
            logger.error(f"Помилка надсилання в канал: {e}")
            return None
    
    async def update_note(self, note_data: Dict, message_id: int) -> bool:
        """Оновлення нотатки в каналі"""
        if not self.channel_id or not message_id:
            return False
            
        try:
            message_data = {
                'type': 'note',
                'action': 'update',
                'note_id': note_data.get('id'),
                'user_id': note_data.get('user_id'),
                'title': note_data.get('title'),
                'content': note_data.get('content'),
                'date': note_data.get('date'),
                'timestamp': datetime.utcnow().isoformat()
            }
            
            text = f"#нотатка_{note_data.get('id')} #оновлено\n"
            text += f"<b>{self._escape_html(note_data.get('title', ''))}</b>\n\n"
            text += f"{self._escape_html(note_data.get('content', ''))}\n\n"
            text += f"👤 User: {note_data.get('user_id')}\n"
            text += f"📅 Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            text += f"<code>{self._escape_html(json.dumps(message_data, ensure_ascii=False))}</code>"
            
            await self.bot.edit_message_text(
                chat_id=self.channel_id,
                message_id=message_id,
                text=text,
                parse_mode='HTML'
            )
            
            logger.info(f"Нотатка {note_data.get('id')} оновлена в каналі")
            return True
            
        except Exception as e:
            logger.error(f"Помилка оновлення в каналі: {e}")
            return False
    
    async def delete_note(self, note_id: str, message_id: int) -> bool:
        """Видалення нотатки з каналу"""
        logger.info(f"🗑️ Attempting to delete note {note_id} with message_id {message_id} from channel {self.channel_id}")
        
        if not self.channel_id:
            logger.warning("❌ No channel_id configured for deletion")
            return False
            
        if not message_id:
            logger.warning(f"❌ No message_id provided for note {note_id}")
            return False
            
        try:
            logger.info(f"📤 Sending delete_message request to Telegram API")
            result = await self.bot.delete_message(
                chat_id=self.channel_id,
                message_id=message_id
            )
            
            logger.info(f"✅ Successfully deleted note {note_id} from Telegram channel. API result: {result}")
            return True
            
        except TelegramError as e:
            logger.error(f"❌ Telegram API error while deleting message {message_id}: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ Unexpected error while deleting note {note_id} from channel: {e}")
            return False
            
    async def sync_from_channel(self) -> List[Dict]:
        """Синхронізація нотаток з каналу через файл"""
        if not self.channel_id:
            logger.warning("Немає ID каналу для синхронізації")
            return []
            
        try:
            logger.info(f"Починаю синхронізацію з каналом {self.channel_id}")
            
            # Отримуємо необроблені повідомлення з файлу
            unprocessed_messages = self.sync_manager.get_unprocessed_messages()
            notes = []
            
            for message_data in unprocessed_messages:
                try:
                    if message_data.get('type') == 'note_message':
                        # Парсимо дані нотатки з повідомлення
                        text = message_data.get('text', '')
                        
                        # Витягуємо JSON дані
                        code_start = text.find('<code>')
                        code_end = text.find('</code>')
                        
                        if code_start != -1 and code_end != -1:
                            json_str = text[code_start+6:code_end]
                            # Розшифровуємо HTML entities
                            json_str = (json_str.replace('&amp;', '&')
                                               .replace('&lt;', '<')
                                               .replace('&gt;', '>')
                                               .replace('&quot;', '"')
                                               .replace('&#x27;', "'"))
                            
                            note_data = json.loads(json_str)
                            if note_data.get('type') == 'note' and note_data.get('action') in ['create', 'update']:
                                notes.append({
                                    'id': note_data.get('note_id'),
                                    'user_id': str(note_data.get('user_id')),
                                    'title': note_data.get('title'),
                                    'content': note_data.get('content'),
                                    'date': note_data.get('date'),
                                    'message_id': message_data.get('message_id')
                                })
                                
                                # Позначаємо повідомлення як оброблене
                                self.sync_manager.mark_message_processed(message_data.get('message_id'))
                                
                                logger.info(f"Синхронізовано нотатку: {note_data.get('note_id')} від користувача {note_data.get('user_id')}")
                                
                except Exception as e:
                    logger.warning(f"Помилка парсингу повідомлення: {e}")
            
            # Для демонстрації - якщо немає реальних повідомлень, не створюємо тестові
            if not notes:
                logger.info("Немає нових повідомлень для синхронізації")
                
            logger.info(f"Синхронізовано {len(notes)} нотаток з каналу")
            return notes
            
        except Exception as e:
            logger.error(f"Помилка синхронізації з каналом: {e}")
            return []
    
    def save_channel_message(self, message_data: Dict):
        """Зберігає повідомлення з каналу для подальшої синхронізації"""
        self.sync_manager.save_channel_message(message_data)
    
    async def upload_image(self, file_path: str, filename: str, user_id: str) -> Optional[Dict]:
        """Завантажує зображення в Telegram канал"""
        if not self.channel_id:
            logger.warning("Немає ID каналу для завантаження зображення")
            return None
            
        try:
            # Відправляємо фото в канал
            with open(file_path, 'rb') as photo:
                message = await self.bot.send_photo(
                    chat_id=self.channel_id,
                    photo=photo,
                    caption=f"📷 Image upload\n👤 User: {user_id}\n📄 Filename: {filename}\n📅 Uploaded: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                )
            
            # Отримуємо інформацію про файл
            photo_info = message.photo[-1]  # Беремо найбільший розмір
            
            logger.info(f"Image uploaded to Telegram: {photo_info.file_id}")
            
            return {
                'file_id': photo_info.file_id,
                'file_unique_id': photo_info.file_unique_id,
                'width': photo_info.width,
                'height': photo_info.height,
                'file_size': photo_info.file_size,
                'message_id': message.message_id,
                'filename': filename
            }
            
        except Exception as e:
            logger.error(f"Помилка завантаження зображення в канал: {e}")
            return None
    
    async def get_image(self, file_id: str) -> Optional[Dict]:
        """Отримує зображення з Telegram за file_id"""
        try:
            logger.info(f"🔍 Trying to get image with file_id: {file_id}")
            
            # Отримуємо URL файлу
            file = await self.bot.get_file(file_id)
            file_path = file.file_path
            
            logger.info(f"📁 File path from Telegram: {file_path}")
            
            # Перевіряємо чи file_path вже містить повний URL
            if file_path.startswith('http'):
                download_url = file_path
            else:
                # Завантажуємо файл - file_path відносний шлях
                bot_token = self.bot.token
                download_url = f"https://api.telegram.org/file/bot{bot_token}/{file_path}"
            
            logger.info(f"🌐 Download URL: {download_url}")
            
            # Створюємо SSL контекст що ігнорує верифікацію (для локальної розробки)
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
            
            connector = aiohttp.TCPConnector(ssl=ssl_context)
            async with aiohttp.ClientSession(connector=connector) as session:
                async with session.get(download_url) as response:
                    logger.info(f"📥 Download response status: {response.status}")
                    
                    if response.status == 200:
                        content = await response.read()
                        content_type = response.headers.get('content-type', 'image/jpeg')
                        
                        logger.info(f"✅ Downloaded {len(content)} bytes, content-type: {content_type}")
                        
                        # Витягуємо розширення з file_path
                        file_extension = file_path.split('.')[-1] if '.' in file_path else 'jpg'
                        filename = f"image.{file_extension}"
                        
                        return {
                            'content': content,
                            'content_type': content_type,
                            'filename': filename,
                            'size': len(content)
                        }
                    else:
                        logger.error(f"❌ Failed to download image: HTTP {response.status}")
                        response_text = await response.text()
                        logger.error(f"❌ Response body: {response_text}")
                        return None
            
        except Exception as e:
            logger.error(f"❌ Помилка отримання зображення з Telegram: {e}")
            return None
