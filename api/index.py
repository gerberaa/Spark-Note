import os
import sys
import json
import logging
import hashlib
import time
from datetime import datetime
from typing import Optional, List, Dict

# Додаємо шлях до backend модулів
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from fastapi import FastAPI, HTTPException, Query, File, UploadFile, Header, Request
from fastapi.responses import Response, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from mangum import Mangum
import httpx

# Logging
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
CHANNEL_ID = os.getenv("CHANNEL_ID", "")
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "")

# Vercel KV або файлове сховище (для простоти використовуємо /tmp)
DATA_DIR = "/tmp/data"
NOTES_FILE = os.path.join(DATA_DIR, "notes.json")
PASSWORDS_FILE = os.path.join(DATA_DIR, "passwords.json")
SHARED_NOTES_FILE = os.path.join(DATA_DIR, "shared_notes.json")

def ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)

def load_json(filepath: str) -> dict:
    ensure_data_dir()
    try:
        if os.path.exists(filepath):
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
    except:
        pass
    return {}

def save_json(filepath: str, data: dict):
    ensure_data_dir()
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# Simple in-memory storage for auth codes (Vercel KV recommended for production)
auth_codes: Dict[str, dict] = {}
passwords: Dict[str, str] = {}

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

# FastAPI App
app = FastAPI()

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

class NoteUpdate(BaseModel):
    user_id: str
    title: str
    content: str
    color: Optional[str] = "purple"
    images: Optional[List[dict]] = []

# Auth endpoints
@app.post("/api/auth/init")
async def init_auth():
    import random
    import string
    code = ''.join(random.choices(string.digits, k=6))
    auth_codes[code] = {
        'ts': time.time(),
        'status': 'pending',
        'user_id': None,
        'user_data': None
    }
    return {"code": code}

@app.get("/api/auth/status")
async def check_auth_status(code: str = Query(...)):
    if code not in auth_codes:
        raise HTTPException(status_code=404, detail="Code not found")
    return auth_codes[code]

# Notes endpoints
@app.get("/api/notes")
async def get_notes(user_id: str = Query(...)):
    data = load_json(NOTES_FILE)
    return data.get(str(user_id), [])

@app.post("/api/notes")
async def create_note(note: NoteCreate):
    data = load_json(NOTES_FILE)
    user_id = str(note.user_id)
    
    if user_id not in data:
        data[user_id] = []
    
    note_id = int(datetime.now().timestamp() * 1000)
    new_note = {
        'id': note_id,
        'user_id': user_id,
        'title': note.title,
        'content': note.content,
        'color': note.color,
        'date': datetime.now().isoformat(),
        'images': note.images or []
    }
    
    data[user_id].insert(0, new_note)
    save_json(NOTES_FILE, data)
    
    # Send to Telegram channel
    if CHANNEL_ID and BOT_TOKEN:
        await send_to_channel(new_note)
    
    return new_note

@app.put("/api/notes/{note_id}")
async def update_note(note_id: int, note: NoteUpdate):
    data = load_json(NOTES_FILE)
    user_id = str(note.user_id)
    
    if user_id not in data:
        raise HTTPException(status_code=404, detail="Note not found")
    
    for n in data[user_id]:
        if n['id'] == note_id:
            n['title'] = note.title
            n['content'] = note.content
            n['color'] = note.color
            n['date'] = datetime.now().isoformat()
            n['images'] = note.images or []
            save_json(NOTES_FILE, data)
            return n
    
    raise HTTPException(status_code=404, detail="Note not found")

@app.delete("/api/notes/{note_id}")
async def delete_note(note_id: int, user_id: str = Query(...)):
    data = load_json(NOTES_FILE)
    user_id = str(user_id)
    
    if user_id not in data:
        raise HTTPException(status_code=404, detail="Note not found")
    
    for i, n in enumerate(data[user_id]):
        if n['id'] == note_id:
            deleted = data[user_id].pop(i)
            save_json(NOTES_FILE, data)
            return {"success": True, "deleted": deleted}
    
    raise HTTPException(status_code=404, detail="Note not found")

# Share endpoints
@app.post("/api/notes/{note_id}/share")
async def share_note(note_id: int, request: Request, user_id: str = Header(..., alias="X-User-ID")):
    data = load_json(NOTES_FILE)
    user_notes = data.get(user_id, [])
    
    note = None
    for n in user_notes:
        if n.get('id') == note_id:
            note = n
            break
    
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    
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
    
    shared_notes = load_json(SHARED_NOTES_FILE)
    shared_notes[str(note_id)] = shared_note
    save_json(SHARED_NOTES_FILE, shared_notes)
    
    base_url = str(request.url).replace(str(request.url.path), "")
    share_url = f"{base_url}/shared/{note_id}"
    
    return {
        "success": True,
        "share_url": share_url,
        "share_id": str(note_id)
    }

@app.get("/api/notes/shared/{share_id}")
async def get_shared_note(share_id: str):
    shared_notes = load_json(SHARED_NOTES_FILE)
    
    if share_id not in shared_notes:
        raise HTTPException(status_code=404, detail="Shared note not found")
    
    return {"success": True, "note": shared_notes[share_id]}

@app.post("/api/notes/shared/{share_id}/copy")
async def copy_shared_note(share_id: str, user_id: str = Header(..., alias="X-User-ID")):
    shared_notes = load_json(SHARED_NOTES_FILE)
    
    if share_id not in shared_notes:
        raise HTTPException(status_code=404, detail="Shared note not found")
    
    shared_note = shared_notes[share_id]
    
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
    
    data = load_json(NOTES_FILE)
    if user_id not in data:
        data[user_id] = []
    data[user_id].insert(0, copied_note)
    save_json(NOTES_FILE, data)
    
    return {
        "success": True,
        "note": copied_note,
        "message": "Нотатка скопійована"
    }

# User data endpoints
@app.get("/api/user/data")
async def get_user_data(user_id: str = Query(...)):
    for code_data in auth_codes.values():
        if (code_data.get('user_id') == user_id and 
            code_data.get('status') == 'authenticated' and
            code_data.get('user_data')):
            return code_data['user_data']
    return None

# Telegram webhook endpoint
@app.post("/webhook")
async def telegram_webhook(request: Request):
    try:
        update = await request.json()
        await process_telegram_update(update)
        return {"ok": True}
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return {"ok": False, "error": str(e)}

async def process_telegram_update(update: dict):
    """Обробка оновлень від Telegram"""
    if 'message' not in update:
        return
    
    message = update['message']
    chat_id = message['chat']['id']
    text = message.get('text', '')
    user = message.get('from', {})
    user_id = str(user.get('id', ''))
    
    # Команда /start з кодом
    if text.startswith('/start '):
        code = text.split(' ')[1] if ' ' in text else ''
        await handle_start_with_code(chat_id, user_id, user, code)
    elif text == '/start':
        await send_telegram_message(chat_id, f"Привіт, {user.get('first_name', '')}! 👋\n\nЯ твій персональний записник! 📔")

async def handle_start_with_code(chat_id: int, user_id: str, user: dict, code: str):
    """Обробка команди /start з кодом авторизації"""
    global passwords
    passwords = load_json(PASSWORDS_FILE)
    
    if code not in auth_codes:
        await send_telegram_message(chat_id, "❌ Код застарів або невірний.")
        return
    
    # Для простоти - автоматична авторизація без пароля на Vercel
    # (можна додати пароль через Vercel KV для повноцінної роботи)
    user_data = {
        'id': user.get('id'),
        'first_name': user.get('first_name', ''),
        'last_name': user.get('last_name', ''),
        'username': user.get('username', ''),
        'language_code': user.get('language_code', 'uk'),
    }
    
    auth_codes[code]['status'] = 'authenticated'
    auth_codes[code]['user_id'] = user_id
    auth_codes[code]['user_data'] = user_data
    
    await send_telegram_message(chat_id, "✅ Успішна авторизація! Тепер ти можеш користуватися сайтом.")

async def send_telegram_message(chat_id: int, text: str):
    """Відправка повідомлення через Telegram API"""
    if not BOT_TOKEN:
        return
    
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    async with httpx.AsyncClient() as client:
        await client.post(url, json={
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML"
        })

async def send_to_channel(note: dict):
    """Відправка нотатки в канал"""
    if not BOT_TOKEN or not CHANNEL_ID:
        return
    
    text = f"#нотатка_{note['id']}\n"
    text += f"<b>{note['title']}</b>\n\n"
    text += f"{note['content']}\n\n"
    text += f"👤 User: {note['user_id']}\n"
    text += f"📅 Created: {note['date']}"
    
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    async with httpx.AsyncClient() as client:
        await client.post(url, json={
            "chat_id": CHANNEL_ID,
            "text": text,
            "parse_mode": "HTML"
        })

# Setup webhook on startup
@app.on_event("startup")
async def setup_webhook():
    if BOT_TOKEN and WEBHOOK_URL:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook"
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json={"url": f"{WEBHOOK_URL}/webhook"})
            logger.info(f"Webhook setup: {response.json()}")

# Mangum handler for Vercel
handler = Mangum(app, lifespan="off")
