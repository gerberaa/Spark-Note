import logging
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove, KeyboardButton
from telegram.ext import ContextTypes, ConversationHandler, CommandHandler, MessageHandler, filters, Application
from datetime import datetime
from storage import NotesStorage
from telegram_service import TelegramService
from auth_manager import AuthManager

logger = logging.getLogger(__name__)

# Стани для ConversationHandler
WAITING_TITLE, WAITING_CONTENT, WAITING_EDIT, WAITING_DELETE, WAITING_SEARCH, WAITING_EDIT_CONTENT = range(6)
WAITING_PASSWORD, WAITING_NEW_PASSWORD, WAITING_CONFIRM_PASSWORD = range(6, 9)

async def get_user_photo_url(context: ContextTypes.DEFAULT_TYPE, user_id: int):
    """Отримання відносного шляху до фото користувача"""
    try:
        user_profile_photos = await context.bot.get_user_profile_photos(user_id, limit=1)
        if user_profile_photos.total_count > 0:
            photo = user_profile_photos.photos[0][-1]
            file = await context.bot.get_file(photo.file_id)
            return file.file_path
    except Exception as e:
        logger.warning(f"Помилка отримання фото користувача: {e}")
    return None

def get_main_menu():
    keyboard = [
        [KeyboardButton("📝 Нова нотатка"), KeyboardButton("📋 Мої нотатки")],
        [KeyboardButton("✏️ Редагувати"), KeyboardButton("🗑️ Видалити")],
        [KeyboardButton("🔍 Пошук"), KeyboardButton("ℹ️ Допомога")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    args = context.args
    
    # Перевіряємо чи є код авторизації в команді /start
    if args and len(args) > 0:
        code = args[0]
        auth_manager: AuthManager = context.bot_data['auth_manager']
        user_id = str(user.id)
        
        # Перевіряємо чи код валідний
        if not auth_manager.is_code_valid(code):
            await update.message.reply_text("❌ Код застарів або невірний. Спробуй отримати новий код на сайті.")
            return
        
        # Перевіряємо чи користувач вже зареєстрований
        if auth_manager.is_registered(user_id):
            # Користувач зареєстрований - запитуємо пароль
            auth_manager.set_pending_password(user_id, code, 'login')
            await update.message.reply_text(
                "🔐 Введи свій пароль для входу:",
                reply_markup=ReplyKeyboardRemove()
            )
            return WAITING_PASSWORD
        else:
            # Новий користувач - реєстрація з паролем
            auth_manager.set_pending_password(user_id, code, 'register')
            await update.message.reply_text(
                "👋 Вітаю! Це твій перший вхід.\n\n"
                "🔐 Створи пароль для захисту своїх нотаток.\n"
                "Введи новий пароль (мінімум 4 символи):",
                reply_markup=ReplyKeyboardRemove()
            )
            return WAITING_NEW_PASSWORD

    await update.message.reply_text(
        f"Привіт, {user.first_name}! 👋\n\nЯ твій персональний записник! 📔",
        reply_markup=get_main_menu()
    )
    return ConversationHandler.END

async def handle_password_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обробка введення пароля для логіну"""
    user = update.effective_user
    user_id = str(user.id)
    password = update.message.text
    
    # Видаляємо повідомлення з паролем для безпеки
    try:
        await update.message.delete()
    except:
        pass
    
    auth_manager: AuthManager = context.bot_data['auth_manager']
    pending = auth_manager.get_pending_password(user_id)
    
    if not pending:
        await update.message.reply_text("❌ Сесія авторизації закінчилась. Спробуй знову.", reply_markup=get_main_menu())
        return ConversationHandler.END
    
    if auth_manager.verify_password(user_id, password):
        # Пароль вірний - завершуємо авторизацію
        code = pending['code']
        photo_url = await get_user_photo_url(context, user.id)
        
        user_data = {
            'id': user.id,
            'first_name': user.first_name or '',
            'last_name': user.last_name or '',
            'username': user.username or '',
            'language_code': user.language_code or 'uk',
            'is_premium': getattr(user, 'is_premium', False),
            'photo_url': photo_url
        }
        
        auth_manager.verify_code(code, user_id, user_data)
        auth_manager.clear_pending_password(user_id)
        
        await update.message.reply_text(
            "✅ Успішна авторизація! Тепер ти можеш користуватися сайтом.",
            reply_markup=get_main_menu()
        )
    else:
        await update.message.reply_text(
            "❌ Невірний пароль. Спробуй ще раз:",
            reply_markup=ReplyKeyboardRemove()
        )
        return WAITING_PASSWORD
    
    return ConversationHandler.END

async def handle_new_password(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обробка введення нового пароля при реєстрації"""
    user = update.effective_user
    user_id = str(user.id)
    password = update.message.text
    
    # Видаляємо повідомлення з паролем
    try:
        await update.message.delete()
    except:
        pass
    
    # Перевірка довжини пароля
    if len(password) < 4:
        await update.message.reply_text(
            "❌ Пароль занадто короткий. Мінімум 4 символи.\n"
            "Введи новий пароль:",
            reply_markup=ReplyKeyboardRemove()
        )
        return WAITING_NEW_PASSWORD
    
    # Зберігаємо пароль тимчасово для підтвердження
    context.user_data['new_password'] = password
    
    await update.message.reply_text(
        "✅ Добре! Тепер підтверди пароль - введи його ще раз:",
        reply_markup=ReplyKeyboardRemove()
    )
    return WAITING_CONFIRM_PASSWORD

async def handle_confirm_password(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Підтвердження нового пароля"""
    user = update.effective_user
    user_id = str(user.id)
    password = update.message.text
    
    # Видаляємо повідомлення з паролем
    try:
        await update.message.delete()
    except:
        pass
    
    auth_manager: AuthManager = context.bot_data['auth_manager']
    pending = auth_manager.get_pending_password(user_id)
    
    if not pending:
        await update.message.reply_text("❌ Сесія авторизації закінчилась. Спробуй знову.", reply_markup=get_main_menu())
        return ConversationHandler.END
    
    new_password = context.user_data.get('new_password')
    
    if password != new_password:
        await update.message.reply_text(
            "❌ Паролі не співпадають. Введи новий пароль ще раз:",
            reply_markup=ReplyKeyboardRemove()
        )
        context.user_data.pop('new_password', None)
        return WAITING_NEW_PASSWORD
    
    # Реєструємо пароль
    auth_manager.register_password(user_id, password)
    
    # Завершуємо авторизацію
    code = pending['code']
    photo_url = await get_user_photo_url(context, user.id)
    
    user_data = {
        'id': user.id,
        'first_name': user.first_name or '',
        'last_name': user.last_name or '',
        'username': user.username or '',
        'language_code': user.language_code or 'uk',
        'is_premium': getattr(user, 'is_premium', False),
        'photo_url': photo_url
    }
    
    auth_manager.verify_code(code, user_id, user_data)
    auth_manager.clear_pending_password(user_id)
    context.user_data.pop('new_password', None)
    
    await update.message.reply_text(
        "🎉 Реєстрацію завершено! Пароль збережено.\n\n"
        "✅ Тепер ти можеш користуватися сайтом.",
        reply_markup=get_main_menu()
    )
    
    return ConversationHandler.END

async def cancel_auth(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Скасування авторизації"""
    user_id = str(update.effective_user.id)
    auth_manager: AuthManager = context.bot_data['auth_manager']
    auth_manager.clear_pending_password(user_id)
    context.user_data.pop('new_password', None)
    
    await update.message.reply_text("Авторизацію скасовано.", reply_markup=get_main_menu())
    return ConversationHandler.END

async def login_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /login для авторизації з кодом"""
    if not context.args:
        await update.message.reply_text("Використання: /login <код>")
        return ConversationHandler.END
    
    code = context.args[0]
    auth_manager: AuthManager = context.bot_data['auth_manager']
    user = update.effective_user
    user_id = str(user.id)
    
    if not auth_manager.is_code_valid(code):
        await update.message.reply_text("❌ Невірний або застарілий код.")
        return ConversationHandler.END
    
    if auth_manager.is_registered(user_id):
        auth_manager.set_pending_password(user_id, code, 'login')
        await update.message.reply_text(
            "🔐 Введи свій пароль:",
            reply_markup=ReplyKeyboardRemove()
        )
        return WAITING_PASSWORD
    else:
        auth_manager.set_pending_password(user_id, code, 'register')
        await update.message.reply_text(
            "👋 Це твій перший вхід. Створи пароль (мінімум 4 символи):",
            reply_markup=ReplyKeyboardRemove()
        )
        return WAITING_NEW_PASSWORD

async def change_password_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /changepassword для зміни пароля"""
    user_id = str(update.effective_user.id)
    auth_manager: AuthManager = context.bot_data['auth_manager']
    
    if not auth_manager.is_registered(user_id):
        await update.message.reply_text("❌ Ти ще не зареєстрований. Спочатку авторизуйся через сайт.")
        return
    
    await update.message.reply_text(
        "🔐 Зміна пароля\n\n"
        "Введи свій поточний пароль:",
        reply_markup=ReplyKeyboardRemove()
    )
    context.user_data['changing_password'] = True
    return WAITING_PASSWORD

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📔 *Spark Notes Bot*\n\n"
        "Використовуй меню для керування нотатками.\n\n"
        "*Команди:*\n"
        "/start - Почати роботу\n"
        "/login <код> - Авторизація на сайті\n"
        "/changepassword - Змінити пароль\n"
        "/help - Допомога\n"
        "/cancel - Скасувати поточну дію",
        parse_mode='Markdown',
        reply_markup=get_main_menu()
    )

async def new_note(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📝 Введи заголовок нотатки:", reply_markup=ReplyKeyboardRemove())
    return WAITING_TITLE

async def get_title(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['title'] = update.message.text
    await update.message.reply_text("Тепер введи текст нотатки:")
    return WAITING_CONTENT

async def get_content(update: Update, context: ContextTypes.DEFAULT_TYPE):
    storage: NotesStorage = context.bot_data['storage']
    tg_service: TelegramService = context.bot_data['tg_service']
    user_id = str(update.effective_user.id)
    
    note = await storage.create_note(
        user_id, 
        context.user_data['title'], 
        update.message.text
    )
    
    msg_id = await tg_service.send_note(note)
    if msg_id:
        await storage.update_note(user_id, note['id'], note['title'], note['content'], message_id=msg_id)

    await update.message.reply_text(f"✅ Нотатка збережена!", reply_markup=get_main_menu())
    context.user_data.clear()
    return ConversationHandler.END

async def view_notes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    storage: NotesStorage = context.bot_data['storage']
    user_id = str(update.effective_user.id)
    notes = await storage.get_notes(user_id)
    
    if not notes:
        await update.message.reply_text("📭 Немає нотаток.", reply_markup=get_main_menu())
        return

    message = "📋 <b>Твої нотатки:</b>\n\n"
    for note in notes[:10]:  # Показуємо максимум 10
        title = note['title'][:30] + "..." if len(note['title']) > 30 else note['title']
        content = note['content'][:50] + "..." if len(note['content']) > 50 else note['content']
        message += f"• <b>{title}</b>\n{content}\n\n"
    
    if len(notes) > 10:
        message += f"... та ще {len(notes) - 10} нотаток"
    
    await update.message.reply_text(message, parse_mode='HTML', reply_markup=get_main_menu())

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("Скасовано.", reply_markup=get_main_menu())
    return ConversationHandler.END

async def handle_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "📝 Нова нотатка": 
        return await new_note(update, context)
    elif text == "📋 Мої нотатки": 
        await view_notes(update, context)
    elif text == "ℹ️ Допомога": 
        await help_command(update, context)
    else: 
        await update.message.reply_text("Використовуй меню.", reply_markup=get_main_menu())
    return ConversationHandler.END

async def handle_channel_post(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обробник повідомлень з каналу для автоматичної синхронізації"""
    if not update.channel_post:
        return
        
    message = update.channel_post
    channel_id = message.chat.id
    expected_channel_id = int(context.bot_data.get('channel_id', '0'))
    
    if channel_id != expected_channel_id:
        return
    
    if not (message.text and '#нотатка_' in message.text):
        return
    
    try:
        logger.info(f"Отримано повідомлення з каналу {channel_id}: {message.message_id}")
        
        tg_service: TelegramService = context.bot_data.get('tg_service')
        if tg_service:
            message_data = {
                'type': 'note_message',
                'message_id': message.message_id,
                'chat_id': channel_id,
                'text': message.text,
                'date': message.date.isoformat() if message.date else None
            }
            tg_service.save_channel_message(message_data)
            logger.info(f"Повідомлення збережено для синхронізації")
        
    except Exception as e:
        logger.error(f"Помилка обробки повідомлення з каналу: {e}")

def setup_bot(application: Application):
    # Обробник авторизації з паролем
    auth_handler = ConversationHandler(
        entry_points=[
            CommandHandler("start", start),
            CommandHandler("login", login_command),
        ],
        states={
            WAITING_PASSWORD: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_password_input)
            ],
            WAITING_NEW_PASSWORD: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_new_password)
            ],
            WAITING_CONFIRM_PASSWORD: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_confirm_password)
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel_auth)],
        allow_reentry=True
    )
    
    # Обробник створення нотатки
    create_note_handler = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^📝 Нова нотатка$"), new_note)],
        states={
            WAITING_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_title)],
            WAITING_CONTENT: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_content)],
        },
        fallbacks=[CommandHandler("cancel", cancel)]
    )
    
    application.add_handler(auth_handler)
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("changepassword", change_password_command))
    application.add_handler(create_note_handler)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_menu))
    application.add_handler(MessageHandler(filters.ChatType.CHANNEL, handle_channel_post))
