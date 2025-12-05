import os
import logging
import uuid
import aiofiles
import tempfile
import time
from datetime import datetime
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Query, File, UploadFile, Header, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import Response, JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
from telegram.ext import Application
from telegram.error import Conflict
from dotenv import load_dotenv

from bot import setup_bot
from storage import NotesStorage
from supabase_storage import SupabaseStorage
from telegram_service import TelegramService
from auth_manager import AuthManager
from reminder_service import ReminderService

# Load environment variables
# Explicitly load .env from the backend directory
env_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(env_path)

# Configuration
BOT_TOKEN = os.getenv("BOT_TOKEN", "8190656593:AAGDoWrEyrO5U9Jfew0bp_Im0VgfrfyiMZw")
CHANNEL_ID = os.getenv("CHANNEL_ID") # Add this to .env
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
NOTES_FILE = os.path.join(DATA_DIR, "notes.json")

# Logging
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# Services
if SUPABASE_URL and SUPABASE_KEY:
    storage = SupabaseStorage(SUPABASE_URL, SUPABASE_KEY)
    logger.info("Using Supabase Storage")
else:
    storage = NotesStorage(NOTES_FILE)
    logger.info("Using Local File Storage")

auth_manager = AuthManager()
bot_app = Application.builder().token(BOT_TOKEN).build()
tg_service = TelegramService(bot_app.bot, CHANNEL_ID)
reminder_service = ReminderService(bot_app.bot, storage, CHANNEL_ID)

# Pass services to bot context
bot_app.bot_data['storage'] = storage
bot_app.bot_data['tg_service'] = tg_service
bot_app.bot_data['auth_manager'] = auth_manager
bot_app.bot_data['channel_id'] = CHANNEL_ID
bot_app.bot_data['reminder_service'] = reminder_service

setup_bot(bot_app)

@asynccontextmanager
async def lifespan(app: FastAPI):
    import asyncio
    
    # Startup
    logger.info("Starting Bot...")
    try:
        # Агресивно очищуємо webhook та чекаємо
        try:
            await bot_app.bot.delete_webhook(drop_pending_updates=True)
            logger.info("Webhook deleted (if existed)")
            await asyncio.sleep(3)  # Чекаємо щоб Telegram обробив видалення
        except Exception as e:
            logger.warning(f"Could not delete webhook: {e}")
        
        await bot_app.initialize()
        await bot_app.start()
        
        # Запускаємо polling з очищенням старих оновлень
        max_retries = 3
        for attempt in range(max_retries):
            try:
                await bot_app.updater.start_polling(
                    allowed_updates=["message", "callback_query"],
                    drop_pending_updates=True
                )
                logger.info("Bot polling started successfully")
                break
            except Conflict as e:
                logger.error(f"Bot conflict error (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    logger.info("Waiting for other instance to stop...")
                    await bot_app.bot.delete_webhook(drop_pending_updates=True)
                    await asyncio.sleep(10)  # Чекаємо довше щоб інший екземпляр зупинився
                else:
                    logger.error("Max retries reached, continuing without bot polling")
                    # Не зупиняємо сервер, тільки бот не працюватиме
                    break
            except Exception as e:
                logger.error(f"Unexpected error starting polling: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(5)
                else:
                    logger.error("Failed to start bot after all retries")
                    break
    
    except Exception as e:
        logger.error(f"Error starting bot: {e}")
        # Не зупиняємо сервер, але логуємо помилку
    
    # Запускаємо reminder service в фоні
    logger.info("Starting Reminder Service...")
    reminder_task = asyncio.create_task(reminder_service.start())
    
    yield
    
    # Shutdown
    logger.info("Stopping Reminder Service...")
    await reminder_service.stop()
    reminder_task.cancel()
    
    logger.info("Stopping Bot...")
    try:
        await bot_app.updater.stop()
        await bot_app.stop()
        await bot_app.shutdown()
    except Exception as e:
        logger.error(f"Error stopping bot: {e}")

app = FastAPI(lifespan=lifespan)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Models
class NoteCreate(BaseModel):
    user_id: str
    title: str
    content: str
    color: Optional[str] = "purple"
    images: Optional[List[dict]] = []
    reminder_time: Optional[str] = None

class NoteUpdate(BaseModel):
    user_id: str
    title: str
    content: str
    color: Optional[str] = "purple"
    images: Optional[List[dict]] = []
    reminder_time: Optional[str] = None

class ReminderCreate(BaseModel):
    user_id: str
    note_id: int
    reminder_time: str

# Auth Routes
@app.post("/api/auth/init")
async def init_auth():
    code = auth_manager.create_code()
    return {"code": code}

@app.get("/api/auth/status")
async def check_auth_status(code: str = Query(...)):
    status = auth_manager.get_status(code)
    if not status:
        raise HTTPException(status_code=404, detail="Code not found or expired")
    return status

@app.get("/api/user/photo")
async def get_user_photo(user_id: str = Query(...)):
    """Проксі для отримання фото користувача"""
    try:
        # Спочатку перевіряємо довгострокове сховище
        user_data = auth_manager.get_user_data(user_id)
        
        # Якщо немає в довгостроковому, перевіряємо активні сесії
        if not user_data:
            for code_data in auth_manager.pending_codes.values():
                if (code_data.get('user_id') == user_id and 
                    code_data.get('status') == 'authenticated' and
                    code_data.get('user_data')):
                    user_data = code_data['user_data']
                    # Зберігаємо в довгостроковому сховищі
                    auth_manager.update_user_data(user_id, user_data)
                    break
        
        if user_data and user_data.get('photo_url'):
            bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
            photo_path = user_data['photo_url']
            
            # Перевіряємо, чи це вже повний URL чи відносний шлях
            if photo_path.startswith('https://'):
                photo_url = photo_path
            else:
                photo_url = f"https://api.telegram.org/file/bot{bot_token}/{photo_path}"
            
            logger.info(f"Trying to fetch photo from: {photo_url}")
            
            # Проксуємо фото
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.get(photo_url)
                if response.status_code == 200:
                    return Response(
                        content=response.content,
                        media_type="image/jpeg",
                        headers={"Cache-Control": "max-age=3600"}
                    )
                else:
                    logger.warning(f"Failed to fetch photo: {response.status_code} {response.text}")
    except Exception as e:
        logger.error(f"Error getting user photo: {e}")
    
    # Повертаємо 404 якщо фото не знайдено
    raise HTTPException(status_code=404, detail="Photo not found")

@app.get("/api/user/data")
async def get_user_data(user_id: str = Query(...)):
    """Отримання актуальних даних користувача"""
    try:
        logger.info(f"Getting user data for user_id: {user_id}")
        
        # Використовуємо новий метод для отримання даних користувача
        user_data = auth_manager.get_user_data(user_id)
        logger.info(f"User data from long-term storage: {user_data}")
        
        if user_data:
            return user_data
            
        # Якщо даних немає в довгостроковому сховищі, перевіряємо активні сесії
        logger.info("Checking active sessions...")
        for code_data in auth_manager.pending_codes.values():
            if (code_data.get('user_id') == user_id and 
                code_data.get('status') == 'authenticated' and
                code_data.get('user_data')):
                logger.info(f"Found user data in active session: {code_data['user_data']}")
                # Зберігаємо дані в довгостроковому сховищі
                auth_manager.update_user_data(user_id, code_data['user_data'])
                return code_data['user_data']
                
        logger.info("No user data found")
    except Exception as e:
        logger.error(f"Error getting user data: {e}")
    
    # Якщо даних немає, повертаємо None
    return None

@app.delete("/api/user/data")
async def clear_user_data(user_id: str = Query(...)):
    """Тимчасовий ендпоінт для очищення даних користувача (для відладки)"""
    try:
        if user_id in auth_manager.user_sessions:
            del auth_manager.user_sessions[user_id]
            logger.info(f"Cleared user data for user_id: {user_id}")
            return {"message": "User data cleared"}
    except Exception as e:
        logger.error(f"Error clearing user data: {e}")
    return {"message": "No data to clear"}

@app.get("/api/user/photo")
async def get_user_photo(user_id: str = Query(...)):
    """Отримання фото користувача через безпечний проксі"""
    try:
        # Отримуємо дані користувача
        user_data = auth_manager.get_user_data(user_id)
        
        if not user_data:
            # Перевіряємо активні сесії
            for code_data in auth_manager.pending_codes.values():
                if (code_data.get('user_id') == user_id and 
                    code_data.get('status') == 'authenticated' and
                    code_data.get('user_data')):
                    user_data = code_data['user_data']
                    break
        
        if not user_data or not user_data.get('photo_url'):
            raise HTTPException(status_code=404, detail="User photo not found")
        
        photo_url = user_data['photo_url']
        
        # Завантажуємо фото з Telegram
        import aiohttp
        async with aiohttp.ClientSession() as session:
            async with session.get(photo_url) as response:
                if response.status == 200:
                    photo_data = await response.read()
                    content_type = response.headers.get('content-type', 'image/jpeg')
                    
                    return Response(
                        content=photo_data,
                        media_type=content_type,
                        headers={
                            "Cache-Control": "public, max-age=3600",
                            "Content-Disposition": f"inline; filename=avatar_{user_id}.jpg"
                        }
                    )
                else:
                    raise HTTPException(status_code=404, detail="Photo not accessible")
                    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user photo: {e}")
        raise HTTPException(status_code=500, detail="Error loading photo")

@app.post("/api/sync")
async def sync_with_channel():
    """Мануальна синхронізація з Telegram каналом"""
    if not tg_service:
        raise HTTPException(status_code=503, detail="Telegram service not available")
        
    try:
        # Отримуємо нотатки з каналу
        channel_notes = await tg_service.sync_from_channel()
        
        # Синхронізуємо з локальним сховищем
        await storage.sync_with_channel(channel_notes)
        
        return {
            "message": f"Synced {len(channel_notes)} notes from channel",
            "notes_count": len(channel_notes)
        }
        
    except Exception as e:
        logger.error(f"Error syncing with channel: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Reminder Routes
@app.post("/api/reminders")
async def create_reminder(reminder: ReminderCreate):
    """Створення нагадування для нотатки"""
    try:
        success = await reminder_service.schedule_reminder(
            reminder.user_id, 
            reminder.note_id, 
            reminder.reminder_time
        )
        if success:
            return {"success": True, "message": "Нагадування створено"}
        else:
            raise HTTPException(status_code=404, detail="Нотатка не знайдена")
    except Exception as e:
        logger.error(f"Error creating reminder: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/reminders/{note_id}")
async def delete_reminder(note_id: int, user_id: str = Query(...)):
    """Видалення нагадування"""
    try:
        success = await reminder_service.cancel_reminder(user_id, note_id)
        if success:
            return {"success": True, "message": "Нагадування скасовано"}
        else:
            raise HTTPException(status_code=404, detail="Нотатка не знайдена")
    except Exception as e:
        logger.error(f"Error deleting reminder: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/reminders")
async def get_reminders(user_id: str = Query(...)):
    """Отримання списку нагадувань користувача"""
    try:
        reminders = reminder_service.get_pending_reminders(user_id)
        return {"reminders": reminders}
    except Exception as e:
        logger.error(f"Error getting reminders: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# API Routes
@app.get("/api/notes")
async def get_notes(user_id: str = Query(...)):
    return await storage.get_notes(user_id)

@app.post("/api/notes")
async def create_note(note: NoteCreate):
    try:
        logger.info(f"Creating note for user_id: {note.user_id}")
        new_note = await storage.create_note(note.user_id, note.title, note.content, note.color, None, note.images, note.reminder_time)
        logger.info(f"Note created: {new_note}")
        
        # Синхронізація з Telegram каналом
        if tg_service:
            message_id = await tg_service.send_note(new_note)
            if message_id:
                # Оновлюємо нотатку з message_id
                new_note = await storage.update_note(
                    note.user_id, new_note['id'], new_note['title'], 
                    new_note['content'], message_id, new_note.get('color', 'purple'), new_note.get('images', [])
                )
                
        return new_note
    except Exception as e:
        logger.error(f"Error creating note: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/notes/{note_id}")
async def update_note(note_id: int, note: NoteUpdate):
    try:
        updated_note = await storage.update_note(note.user_id, note_id, note.title, note.content, None, note.color, note.images, note.reminder_time)
        if not updated_note:
            raise HTTPException(status_code=404, detail="Note not found")
        
        # Синхронізація з Telegram каналом
        if tg_service and updated_note.get('message_id'):
            await tg_service.update_note(updated_note, updated_note['message_id'])
            
        return updated_note
    except Exception as e:
        logger.error(f"Error updating note: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/notes/{note_id}")
async def delete_note(note_id: int, user_id: str = Query(...)):
    try:
        logger.info(f"Attempting to delete note {note_id} for user {user_id}")
        
        # Отримуємо нотатку перед видаленням
        note = await storage.get_note(user_id, note_id)
        if not note:
            logger.warning(f"Note {note_id} not found for user {user_id}")
            raise HTTPException(status_code=404, detail="Note not found")
            
        logger.info(f"Found note to delete: {note}")
            
        # Видаляємо з Telegram каналу
        if tg_service and note.get('message_id'):
            try:
                logger.info(f"🗑️ Attempting Telegram deletion for note {note_id} with message_id {note['message_id']}")
                telegram_deleted = await tg_service.delete_note(str(note_id), note['message_id'])
                if telegram_deleted:
                    logger.info(f"✅ Successfully deleted note from Telegram channel")
                else:
                    logger.warning(f"⚠️ Failed to delete note from Telegram channel")
            except Exception as tg_error:
                logger.error(f"❌ Exception during Telegram deletion: {tg_error}")
        elif not note.get('message_id'):
            logger.warning(f"⚠️ Note {note_id} has no message_id, skipping Telegram deletion")
        else:
            logger.warning(f"⚠️ No Telegram service available for deletion")
            
        # Видаляємо локально
        deleted = await storage.delete_note(user_id, note_id)
        if deleted:
            logger.info(f"Note {note_id} successfully deleted")
            return {"success": True, "deleted": deleted}
        else:
            logger.error(f"Failed to delete note {note_id} from storage")
            raise HTTPException(status_code=500, detail="Failed to delete note")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting note {note_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Image upload endpoint
@app.post("/api/images/upload")
async def upload_image(file: UploadFile = File(...), user_id: str = Query(...)):
    try:
        # Validate file type
        if not file.content_type.startswith('image/'):
            raise HTTPException(status_code=400, detail="File must be an image")
        
        # Validate file size (max 10MB)
        contents = await file.read()
        if len(contents) > 10 * 1024 * 1024:  # 10MB
            raise HTTPException(status_code=400, detail="File too large (max 10MB)")
        
        # Generate unique filename
        file_id = str(uuid.uuid4())
        file_extension = file.filename.split('.')[-1].lower() if '.' in file.filename else 'jpg'
        filename = f"{file_id}.{file_extension}"
        
        # Send image to Telegram channel
        if tg_service:
            try:
                # Save temporarily using system temp directory
                with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_extension}") as temp_file:
                    temp_path = temp_file.name
                    temp_file.write(contents)
                
                # Upload to Telegram
                telegram_file_info = await tg_service.upload_image(temp_path, filename, user_id)
                
                # Clean up temp file
                if os.path.exists(temp_path):
                    os.remove(temp_path)
                
                if telegram_file_info:
                    return JSONResponse({
                        "success": True,
                        "file_id": telegram_file_info['file_id'],
                        "file_unique_id": telegram_file_info['file_unique_id'],
                        "telegram_url": telegram_file_info.get('url'),
                        "filename": filename,
                        "size": len(contents),
                        "content_type": file.content_type
                    })
                else:
                    raise HTTPException(status_code=500, detail="Failed to upload to Telegram")
            except Exception as e:
                logger.error(f"Error uploading image to Telegram: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        else:
            raise HTTPException(status_code=500, detail="Telegram service not available")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading image: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/images/{file_id}")
async def get_image(file_id: str):
    """Get image by Telegram file_id"""
    try:
        if tg_service:
            image_data = await tg_service.get_image(file_id)
            if image_data:
                return Response(
                    content=image_data['content'],
                    media_type=image_data['content_type'],
                    headers={
                        "Cache-Control": "public, max-age=31536000",
                        "Content-Disposition": f"inline; filename={image_data['filename']}"
                    }
                )
            else:
                raise HTTPException(status_code=404, detail="Image not found")
        else:
            raise HTTPException(status_code=500, detail="Telegram service not available")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting image {file_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Share notes endpoints
@app.post("/api/notes/{note_id}/share")
async def share_note(note_id: int, request: Request, user_id: str = Header(..., alias="X-User-ID")):
    try:
        # Отримуємо всі нотатки користувача правильним способом
        data = storage._load_raw()
        user_notes = data.get(user_id, [])
        note = None
        
        for n in user_notes:
            if n.get('id') == note_id:
                note = n
                break
        
        if not note:
            raise HTTPException(status_code=404, detail="Note not found")
        
        # Створюємо публічну нотатку
        shared_note = {
            'id': note_id,
            'user_id': user_id,
            'title': note['title'],
            'content': note['content'],
            'color': note.get('color', 'purple'),
            'images': note.get('images', []),
            'date': note.get('date'),
            'shared_at': datetime.now().isoformat()
        }
        
        # Зберігаємо в окремий файл для публічних нотаток
        shared_notes = storage.get_shared_notes()
        shared_notes[str(note_id)] = shared_note
        storage.save_shared_notes(shared_notes)
        
        # Генеруємо посилання (використовуємо request для отримання base URL)
        base_url = str(request.url).replace(str(request.url.path), "")
        share_url = f"{base_url}/shared/{note_id}"
        
        return {
            "success": True,
            "share_url": share_url,
            "share_id": str(note_id)
        }
    except Exception as e:
        logger.error(f"Error sharing note: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error sharing note: {str(e)}")

@app.get("/api/notes/shared/{share_id}")
async def get_shared_note(share_id: str):
    try:
        shared_notes = storage.get_shared_notes()
        
        if share_id not in shared_notes:
            raise HTTPException(status_code=404, detail="Shared note not found")
        
        note = shared_notes[share_id]
        return {
            "success": True,
            "note": note
        }
    except Exception as e:
        logger.error(f"Error getting shared note: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error getting shared note: {str(e)}")

@app.post("/api/notes/shared/{share_id}/copy")
async def copy_shared_note(share_id: str, user_id: str = Header(..., alias="X-User-ID")):
    try:
        shared_notes = storage.get_shared_notes()
        
        if share_id not in shared_notes:
            raise HTTPException(status_code=404, detail="Shared note not found")
        
        shared_note = shared_notes[share_id]
        
        # Створюємо копію нотатки для користувача
        new_note_id = int(time.time() * 1000)
        copied_note = {
            'id': new_note_id,
            'user_id': user_id,
            'title': f"Копія: {shared_note['title']}",
            'content': shared_note['content'],
            'color': shared_note.get('color', 'purple'),
            'images': shared_note.get('images', []),
            'date': datetime.now().isoformat()
        }
        
        # Додаємо до нотаток користувача
        storage.add_note(user_id, copied_note)
        
        return {
            "success": True,
            "note": copied_note,
            "message": "Нотатка скопійована до ваших нотаток"
        }
    except Exception as e:
        logger.error(f"Error copying shared note: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error copying shared note: {str(e)}")

@app.get("/shared/{share_id}")
async def shared_note_page(share_id: str):
    """Serve the shared note HTML page"""
    shared_html_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "shared.html")
    if os.path.exists(shared_html_path):
        return FileResponse(shared_html_path)
    else:
        raise HTTPException(status_code=404, detail="Shared note page not found")

# Static Files (Frontend)
frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    import socket
    
    # Get port from environment (for Koyeb/Railway/etc)
    port = int(os.getenv("PORT", 8000))
    
    # Get local IP
    hostname = socket.gethostname()
    local_ip = socket.gethostbyname(hostname)
    
    print(f"\nServer running at:")
    print(f"   Local:   http://localhost:{port}")
    print(f"   Network: http://{local_ip}:{port}\n")
    
    uvicorn.run(app, host="0.0.0.0", port=port)
