import json
import os
from datetime import datetime
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, ConversationHandler, filters
import logging

# Налаштування логування
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Токен бота
BOT_TOKEN = "8190656593:AAGDoWrEyrO5U9Jfew0bp_Im0VgfrfyiMZw"

# Файл для збереження нотаток
# Визначаємо шлях до файлу відносно скрипта: ../../data/notes.json
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NOTES_FILE = os.path.join(BASE_DIR, 'data', 'notes.json')

# Стани для ConversationHandler
WAITING_TITLE, WAITING_CONTENT, WAITING_EDIT, WAITING_DELETE, WAITING_SEARCH, WAITING_EDIT_CONTENT = range(6)

# Завантаження нотаток з файлу
def load_notes():
    if os.path.exists(NOTES_FILE):
        try:
            with open(NOTES_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}

# Збереження нотаток у файл
def save_notes(notes):
    with open(NOTES_FILE, 'w', encoding='utf-8') as f:
        json.dump(notes, f, ensure_ascii=False, indent=2)

# Створення головного меню
def get_main_menu():
    keyboard = [
        [KeyboardButton("📝 Нова нотатка"), KeyboardButton("📋 Мої нотатки")],
        [KeyboardButton("✏️ Редагувати"), KeyboardButton("🗑️ Видалити")],
        [KeyboardButton("🔍 Пошук"), KeyboardButton("ℹ️ Допомога")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

# Початок роботи з ботом
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    await update.message.reply_text(
        f"Привіт, {user.first_name}! 👋\n\n"
        "Я твій персональний записник! 📔\n\n"
        "Використовуй меню нижче для роботи з нотатками.",
        reply_markup=get_main_menu()
    )

# Допомога
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = """
📖 <b>Допомога по використанню бота:</b>

<b>Основні команди:</b>
• <code>/start</code> - Початок роботи
• <code>/help</code> - Ця довідка

<b>Функції меню:</b>
• 📝 <b>Нова нотатка</b> - Створити нову нотатку
• 📋 <b>Мої нотатки</b> - Переглянути всі нотатки
• ✏️ <b>Редагувати</b> - Змінити існуючу нотатку
• 🗑️ <b>Видалити</b> - Видалити нотатку
• 🔍 <b>Пошук</b> - Знайти нотатки за ключовими словами

<b>Як створити нотатку:</b>
1. Натисни "📝 Нова нотатка"
2. Введи заголовок
3. Введи текст нотатки

<b>Як редагувати:</b>
1. Натисни "✏️ Редагувати"
2. Введи номер нотатки
3. Введи новий текст
"""
    await update.message.reply_text(help_text, parse_mode='HTML', reply_markup=get_main_menu())

# Початок створення нотатки
async def new_note(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📝 Створення нової нотатки\n\nВведи заголовок нотатки:",
        reply_markup=ReplyKeyboardRemove()
    )
    return WAITING_TITLE

# Отримання заголовка
async def get_title(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['title'] = update.message.text
    await update.message.reply_text("Тепер введи текст нотатки:")
    return WAITING_CONTENT

# Отримання вмісту та збереження
async def get_content(update: Update, context: ContextTypes.DEFAULT_TYPE):
    notes = load_notes()
    user_id = str(update.effective_user.id)
    
    if user_id not in notes:
        notes[user_id] = []
    
    note_id = len(notes[user_id]) + 1
    new_note = {
        'id': note_id,
        'title': context.user_data['title'],
        'content': update.message.text,
        'date': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    notes[user_id].append(new_note)
    save_notes(notes)
    
    await update.message.reply_text(
        f"✅ Нотатка збережена!\n\n"
        f"📌 Заголовок: {new_note['title']}\n"
        f"📅 Дата: {new_note['date']}",
        reply_markup=get_main_menu()
    )
    
    context.user_data.clear()
    return ConversationHandler.END

# Перегляд всіх нотаток
async def view_notes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    notes = load_notes()
    user_id = str(update.effective_user.id)
    
    if user_id not in notes or len(notes[user_id]) == 0:
        await update.message.reply_text(
            "📭 У тебе поки що немає нотаток.\n\nСтвори першу нотатку!",
            reply_markup=get_main_menu()
        )
        return
    
    user_notes = notes[user_id]
    message = "📋 <b>Твої нотатки:</b>\n\n"
    
    for note in user_notes:
        message += f"<b>{note['id']}. {note['title']}</b>\n"
        message += f"📅 {note['date']}\n"
        content_preview = note['content'][:50] + "..." if len(note['content']) > 50 else note['content']
        message += f"📄 {content_preview}\n\n"
    
    # Розділяємо повідомлення якщо воно занадто довге
    if len(message) > 4000:
        chunks = [message[i:i+4000] for i in range(0, len(message), 4000)]
        for chunk in chunks:
            await update.message.reply_text(chunk, parse_mode='HTML')
    else:
        await update.message.reply_text(message, parse_mode='HTML', reply_markup=get_main_menu())

# Початок редагування
async def edit_note(update: Update, context: ContextTypes.DEFAULT_TYPE):
    notes = load_notes()
    user_id = str(update.effective_user.id)
    
    if user_id not in notes or len(notes[user_id]) == 0:
        await update.message.reply_text(
            "📭 У тебе немає нотаток для редагування.",
            reply_markup=get_main_menu()
        )
        return ConversationHandler.END
    
    # Показуємо список нотаток
    user_notes = notes[user_id]
    message = "✏️ <b>Оберіть нотатку для редагування:</b>\n\n"
    for note in user_notes:
        message += f"{note['id']}. {note['title']}\n"
    
    message += "\nВведи номер нотатки:"
    await update.message.reply_text(message, parse_mode='HTML', reply_markup=ReplyKeyboardRemove())
    return WAITING_EDIT

# Отримання нового вмісту для редагування
async def get_edit_content(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        note_id = int(update.message.text)
        notes = load_notes()
        user_id = str(update.effective_user.id)
        
        if user_id not in notes:
            await update.message.reply_text("❌ Помилка!", reply_markup=get_main_menu())
            return ConversationHandler.END
        
        # Знаходимо нотатку
        note_found = False
        for note in notes[user_id]:
            if note['id'] == note_id:
                context.user_data['edit_id'] = note_id
                await update.message.reply_text(
                    f"📝 Редагування нотатки: <b>{note['title']}</b>\n\n"
                    f"Поточний текст:\n{note['content']}\n\n"
                    "Введи новий текст:",
                    parse_mode='HTML'
                )
                note_found = True
                return WAITING_EDIT_CONTENT
        
        if not note_found:
            await update.message.reply_text("❌ Нотатку не знайдено!", reply_markup=get_main_menu())
            return ConversationHandler.END
            
    except ValueError:
        await update.message.reply_text("❌ Будь ласка, введи правильний номер!", reply_markup=get_main_menu())
        return ConversationHandler.END

# Збереження відредагованої нотатки
async def save_edited_note(update: Update, context: ContextTypes.DEFAULT_TYPE):
    notes = load_notes()
    user_id = str(update.effective_user.id)
    note_id = context.user_data.get('edit_id')
    
    for note in notes[user_id]:
        if note['id'] == note_id:
            note['content'] = update.message.text
            note['date'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            save_notes(notes)
            await update.message.reply_text(
                f"✅ Нотатка <b>{note['title']}</b> успішно оновлена!",
                parse_mode='HTML',
                reply_markup=get_main_menu()
            )
            context.user_data.clear()
            return ConversationHandler.END

# Початок видалення
async def delete_note(update: Update, context: ContextTypes.DEFAULT_TYPE):
    notes = load_notes()
    user_id = str(update.effective_user.id)
    
    if user_id not in notes or len(notes[user_id]) == 0:
        await update.message.reply_text(
            "📭 У тебе немає нотаток для видалення.",
            reply_markup=get_main_menu()
        )
        return ConversationHandler.END
    
    # Показуємо список нотаток
    user_notes = notes[user_id]
    message = "🗑️ <b>Оберіть нотатку для видалення:</b>\n\n"
    for note in user_notes:
        message += f"{note['id']}. {note['title']}\n"
    
    message += "\nВведи номер нотатки:"
    await update.message.reply_text(message, parse_mode='HTML', reply_markup=ReplyKeyboardRemove())
    return WAITING_DELETE

# Підтвердження та видалення
async def confirm_delete(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        note_id = int(update.message.text)
        notes = load_notes()
        user_id = str(update.effective_user.id)
        
        if user_id not in notes:
            await update.message.reply_text("❌ Помилка!", reply_markup=get_main_menu())
            return ConversationHandler.END
        
        # Знаходимо та видаляємо нотатку
        note_found = False
        for i, note in enumerate(notes[user_id]):
            if note['id'] == note_id:
                deleted_title = note['title']
                notes[user_id].pop(i)
                save_notes(notes)
                await update.message.reply_text(
                    f"✅ Нотатка <b>{deleted_title}</b> видалена!",
                    parse_mode='HTML',
                    reply_markup=get_main_menu()
                )
                note_found = True
                break
        
        if not note_found:
            await update.message.reply_text("❌ Нотатку не знайдено!", reply_markup=get_main_menu())
            
    except ValueError:
        await update.message.reply_text("❌ Будь ласка, введи правильний номер!", reply_markup=get_main_menu())
    
    return ConversationHandler.END

# Пошук нотаток
async def search_notes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🔍 Введи ключове слово для пошуку:",
        reply_markup=ReplyKeyboardRemove()
    )
    return WAITING_SEARCH

# Виконання пошуку
async def perform_search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    search_term = update.message.text.lower()
    notes = load_notes()
    user_id = str(update.effective_user.id)
    
    if user_id not in notes or len(notes[user_id]) == 0:
        await update.message.reply_text(
            "📭 Нотаток не знайдено.",
            reply_markup=get_main_menu()
        )
        return ConversationHandler.END
    
    found_notes = []
    for note in notes[user_id]:
        if (search_term in note['title'].lower() or 
            search_term in note['content'].lower()):
            found_notes.append(note)
    
    if not found_notes:
        await update.message.reply_text(
            f"❌ Нічого не знайдено за запитом: {update.message.text}",
            reply_markup=get_main_menu()
        )
        return ConversationHandler.END
    
    message = f"🔍 <b>Знайдено {len(found_notes)} нотаток:</b>\n\n"
    for note in found_notes:
        message += f"<b>{note['id']}. {note['title']}</b>\n"
        message += f"📅 {note['date']}\n"
        content_preview = note['content'][:50] + "..." if len(note['content']) > 50 else note['content']
        message += f"📄 {content_preview}\n\n"
    
    if len(message) > 4000:
        chunks = [message[i:i+4000] for i in range(0, len(message), 4000)]
        for chunk in chunks:
            await update.message.reply_text(chunk, parse_mode='HTML')
    else:
        await update.message.reply_text(message, parse_mode='HTML', reply_markup=get_main_menu())
    
    return ConversationHandler.END

# Обробка текстових повідомлень (меню)
async def handle_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    
    if text == "📝 Нова нотатка":
        return await new_note(update, context)
    elif text == "📋 Мої нотатки":
        await view_notes(update, context)
    elif text == "✏️ Редагувати":
        return await edit_note(update, context)
    elif text == "🗑️ Видалити":
        return await delete_note(update, context)
    elif text == "🔍 Пошук":
        return await search_notes(update, context)
    elif text == "ℹ️ Допомога":
        await help_command(update, context)
    else:
        await update.message.reply_text(
            "Використовуй кнопки меню або команди!",
            reply_markup=get_main_menu()
        )

# Скасування операції
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Операцію скасовано.",
        reply_markup=get_main_menu()
    )
    context.user_data.clear()
    return ConversationHandler.END

def main():
    # Створення додатку
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Обробник створення нотатки
    create_note_handler = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^📝 Нова нотатка$"), new_note)],
        states={
            WAITING_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_title)],
            WAITING_CONTENT: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_content)],
        },
        fallbacks=[CommandHandler("cancel", cancel)]
    )
    
    # Обробник редагування
    edit_note_handler = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^✏️ Редагувати$"), edit_note)],
        states={
            WAITING_EDIT: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_edit_content)],
            WAITING_EDIT_CONTENT: [MessageHandler(filters.TEXT & ~filters.COMMAND, save_edited_note)],
        },
        fallbacks=[CommandHandler("cancel", cancel)]
    )
    
    # Обробник видалення
    delete_note_handler = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^🗑️ Видалити$"), delete_note)],
        states={
            WAITING_DELETE: [MessageHandler(filters.TEXT & ~filters.COMMAND, confirm_delete)],
        },
        fallbacks=[CommandHandler("cancel", cancel)]
    )
    
    # Обробник пошуку
    search_handler = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^🔍 Пошук$"), search_notes)],
        states={
            WAITING_SEARCH: [MessageHandler(filters.TEXT & ~filters.COMMAND, perform_search)],
        },
        fallbacks=[CommandHandler("cancel", cancel)]
    )
    
    # Додавання обробників
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(create_note_handler)
    application.add_handler(edit_note_handler)
    application.add_handler(delete_note_handler)
    application.add_handler(search_handler)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_menu))
    
    # Запуск бота
    logger.info("Бот запущено!")
    # drop_pending_updates=True автоматично видаляє webhook та очищає очікуючі оновлення
    application.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)

if __name__ == '__main__':
    main()

