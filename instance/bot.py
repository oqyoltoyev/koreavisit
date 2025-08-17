import logging
from aiogram import Bot, Dispatcher, executor, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from aiogram.dispatcher.middlewares import BaseMiddleware
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import sqlite3
from werkzeug.security import generate_password_hash
import asyncio

# Bot tokenini o'rnatish
BOT_TOKEN = "6911203237:AAFlHBd3d9tpJCTx2hPJpkfad6a7mMXkR6g"  # Bot tokeningizni kiriting
AUTHORIZED_USER_ID = 5921733345  # Faqat shu user ishlatishi mumkin

# Logging sozlamalari
logging.basicConfig(level=logging.INFO)

# Bot va Dispatcher yaratish
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(bot, storage=storage)

# States
class AdminStates(StatesGroup):
    waiting_username = State()
    waiting_password = State()
    waiting_role = State()
    waiting_new_password = State()

# Database bilan bog'lanish
def get_db_connection():
    conn = sqlite3.connect('korea_center.db')
    conn.row_factory = sqlite3.Row
    return conn

# Faqat ruxsat berilgan user uchun middleware
class AuthMiddleware(BaseMiddleware):
    async def on_pre_process_message(self, message: types.Message, data: dict):
        if message.from_user.id != AUTHORIZED_USER_ID:
            await message.answer("❌ Sizga bu botdan foydalanishga ruxsat yo'q!")
            raise Exception("Unauthorized")

    async def on_pre_process_callback_query(self, query: types.CallbackQuery, data: dict):
        if query.from_user.id != AUTHORIZED_USER_ID:
            await query.answer("❌ Sizga bu botdan foydalanishga ruxsat yo'q!", show_alert=True)
            raise Exception("Unauthorized")

# Middleware'ni ro'yxatdan o'tkazamiz
dp.middleware.setup(AuthMiddleware())

# Main menu keyboard
def get_main_menu():
    keyboard = InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        InlineKeyboardButton("👥 Adminlar ro'yxati", callback_data="list_admins"),
        InlineKeyboardButton("➕ Admin qo'shish", callback_data="add_admin")
    )
    keyboard.add(
        InlineKeyboardButton("📊 Statistika", callback_data="statistics")
    )
    return keyboard

# Admin actions keyboard
def get_admin_actions_keyboard(admin_id):
    keyboard = InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        InlineKeyboardButton("🔑 Parolni o'zgartirish", callback_data=f"change_password_{admin_id}"),
        InlineKeyboardButton("❌ O'chirish", callback_data=f"delete_admin_{admin_id}")
    )
    keyboard.add(
        InlineKeyboardButton("🔙 Orqaga", callback_data="list_admins")
    )
    return keyboard

# Back to main menu keyboard
def get_back_keyboard():
    keyboard = InlineKeyboardMarkup()
    keyboard.add(InlineKeyboardButton("🔙 Bosh menyu", callback_data="main_menu"))
    return keyboard

# Role selection keyboard
def get_role_keyboard():
    keyboard = InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        InlineKeyboardButton("📋 Qabulxona", callback_data="role_qabulxona"),
        InlineKeyboardButton("👑 Super Admin", callback_data="role_admin")
    )
    keyboard.add(InlineKeyboardButton("🔙 Bekor qilish", callback_data="main_menu"))
    return keyboard

# Start command
@dp.message_handler(commands=['start'])
async def start_command(message: types.Message):
    await message.answer(
        "🤖 *Korea Center Admin Bot*\n\n"
        "Bu bot orqali adminlarni boshqarishingiz mumkin:\n"
        "• Yangi adminlar qo'shish\n"
        "• Mavjud adminlarni ko'rish\n"
        "• Parollarni yangilash\n"
        "• Adminlarni o'chirish\n\n"
        "Quyidagi tugmalardan birini tanlang:",
        parse_mode="Markdown",
        reply_markup=get_main_menu()
    )

# Main menu callback
@dp.callback_query_handler(text="main_menu")
async def main_menu_callback(call: types.CallbackQuery):
    await call.message.edit_text(
        "🤖 *Korea Center Admin Bot*\n\n"
        "Quyidagi tugmalardan birini tanlang:",
        parse_mode="Markdown",
        reply_markup=get_main_menu()
    )
    await call.answer()

# List admins
@dp.callback_query_handler(text="list_admins")
async def list_admins_callback(call: types.CallbackQuery):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT * FROM admin ORDER BY created_at DESC")
        admins = cursor.fetchall()
    except Exception as e:
        await call.answer("❌ Ma'lumotlarni olishda xatolik!", show_alert=True)
        return
    finally:
        conn.close()
    
    if not admins:
        await call.message.edit_text(
            "❌ Hech qanday admin topilmadi!",
            reply_markup=get_back_keyboard()
        )
        await call.answer()
        return
    
    text = "👥 *Adminlar ro'yxati:*\n\n"
    keyboard = InlineKeyboardMarkup(row_width=1)
    
    for admin in admins:
        created_date = admin['created_at'][:10] if admin['created_at'] else "Noma'lum"  # YYYY-MM-DD format
        text += f"👤 *{admin['username']}* ({admin['role']})\n"
        text += f"📅 Yaratilgan: {created_date}\n\n"
        
        keyboard.add(
            InlineKeyboardButton(
                f"⚙️ {admin['username']} - Boshqarish", 
                callback_data=f"manage_admin_{admin['id']}"
            )
        )
    
    keyboard.add(InlineKeyboardButton("🔙 Bosh menyu", callback_data="main_menu"))
    
    await call.message.edit_text(
        text,
        parse_mode="Markdown",
        reply_markup=keyboard
    )
    await call.answer()

# Manage specific admin
@dp.callback_query_handler(lambda c: c.data.startswith('manage_admin_'))
async def manage_admin_callback(call: types.CallbackQuery):
    admin_id = call.data.split('_')[2]
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT * FROM admin WHERE id = ?", (admin_id,))
        admin = cursor.fetchone()
    except Exception as e:
        await call.answer("❌ Ma'lumotlarni olishda xatolik!", show_alert=True)
        return
    finally:
        conn.close()
    
    if not admin:
        await call.answer("❌ Admin topilmadi!", show_alert=True)
        return
    
    text = f"👤 *Admin ma'lumotlari:*\n\n"
    text += f"🏷 Username: `{admin['username']}`\n"
    text += f"👑 Role: `{admin['role']}`\n"
    text += f"📅 Yaratilgan: `{admin['created_at'][:10] if admin['created_at'] else 'Nomalum'}`\n\n"
    text += "Quyidagi amallardan birini tanlang:"
    
    await call.message.edit_text(
        text,
        parse_mode="Markdown",
        reply_markup=get_admin_actions_keyboard(admin_id)
    )
    await call.answer()

# Add admin callback
@dp.callback_query_handler(text="add_admin")
async def add_admin_callback(call: types.CallbackQuery, state: FSMContext):
    await call.message.edit_text(
        "➕ *Yangi admin qo'shish*\n\n"
        "Admin username kiriting:",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup().add(
            InlineKeyboardButton("🔙 Bekor qilish", callback_data="main_menu")
        )
    )
    await AdminStates.waiting_username.set()
    await call.answer()

# Handle username input
@dp.message_handler(state=AdminStates.waiting_username)
async def handle_username(message: types.Message, state: FSMContext):
    username = message.text.strip()
    
    # Check if username already exists
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT id FROM admin WHERE username = ?", (username,))
        existing_admin = cursor.fetchone()
    except Exception as e:
        await message.answer("❌ Ma'lumotlarni tekshirishda xatolik!")
        return
    finally:
        conn.close()
    
    if existing_admin:
        await message.answer(
            "❌ Bu username allaqachon mavjud! Boshqa username kiriting:",
            reply_markup=InlineKeyboardMarkup().add(
                InlineKeyboardButton("🔙 Bekor qilish", callback_data="main_menu")
            )
        )
        return
    
    await state.update_data(username=username)
    await message.answer(
        f"✅ Username: `{username}`\n\n"
        "Endi parol kiriting:",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup().add(
            InlineKeyboardButton("🔙 Bekor qilish", callback_data="main_menu")
        )
    )
    await AdminStates.waiting_password.set()

# Handle password input
@dp.message_handler(state=AdminStates.waiting_password)
async def handle_password(message: types.Message, state: FSMContext):
    password = message.text.strip()
    
    if len(password) < 6:
        await message.answer(
            "❌ Parol kamida 6 ta belgidan iborat bo'lishi kerak! Qaytadan kiriting:",
            reply_markup=InlineKeyboardMarkup().add(
                InlineKeyboardButton("🔙 Bekor qilish", callback_data="main_menu")
            )
        )
        return
    
    await state.update_data(password=password)
    await message.answer(
        "🔑 Parol saqlandi!\n\n"
        "Admin rolini tanlang:",
        reply_markup=get_role_keyboard()
    )
    await AdminStates.waiting_role.set()

# Handle role selection
@dp.callback_query_handler(lambda c: c.data.startswith('role_'), state=AdminStates.waiting_role)
async def handle_role_selection(call: types.CallbackQuery, state: FSMContext):
    role = call.data.split('_')[1]
    
    data = await state.get_data()
    username = data['username']
    password = data['password']
    
    # Save admin to database
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        password_hash = generate_password_hash(password)
        cursor.execute(
            "INSERT INTO admin (username, password_hash, role) VALUES (?, ?, ?)",
            (username, password_hash, role)
        )
        conn.commit()
        success = True
    except Exception as e:
        success = False
        logging.error(f"Admin qo'shishda xatolik: {e}")
    finally:
        conn.close()
    
    await state.finish()
    
    if success:
        role_text = "Qabulxona" if role == "qabulxona" else "Super Admin"
        await call.message.edit_text(
            f"✅ *Admin muvaffaqiyatli qo'shildi!*\n\n"
            f"👤 Username: `{username}`\n"
            f"🔑 Parol: `{password}`\n"
            f"👑 Role: `{role_text}`\n\n"
            f"⚠️ Parolni xavfsiz joyda saqlang!",
            parse_mode="Markdown",
            reply_markup=get_back_keyboard()
        )
    else:
        await call.message.edit_text(
            "❌ Admin qo'shishda xatolik yuz berdi!",
            reply_markup=get_back_keyboard()
        )
    
    await call.answer()

# Change password callback
@dp.callback_query_handler(lambda c: c.data.startswith('change_password_'))
async def change_password_callback(call: types.CallbackQuery, state: FSMContext):
    admin_id = call.data.split('_')[2]
    
    await state.update_data(admin_id=admin_id)
    
    await call.message.edit_text(
        "🔑 *Parolni o'zgartirish*\n\n"
        "Yangi parolni kiriting (kamida 6 ta belgi):",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup().add(
            InlineKeyboardButton("🔙 Bekor qilish", callback_data=f"manage_admin_{admin_id}")
        )
    )
    await AdminStates.waiting_new_password.set()
    await call.answer()

# Handle new password
@dp.message_handler(state=AdminStates.waiting_new_password)
async def handle_new_password(message: types.Message, state: FSMContext):
    new_password = message.text.strip()
    
    if len(new_password) < 6:
        await message.answer(
            "❌ Parol kamida 6 ta belgidan iborat bo'lishi kerak! Qaytadan kiriting:",
            reply_markup=InlineKeyboardMarkup().add(
                InlineKeyboardButton("🔙 Bekor qilish", callback_data="main_menu")
            )
        )
        return
    
    data = await state.get_data()
    admin_id = data['admin_id']
    
    # Update password in database
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        password_hash = generate_password_hash(new_password)
        cursor.execute("UPDATE admin SET password_hash = ? WHERE id = ?", (password_hash, admin_id))
        
        # Get admin info
        cursor.execute("SELECT username FROM admin WHERE id = ?", (admin_id,))
        admin = cursor.fetchone()
        
        conn.commit()
        success = True
    except Exception as e:
        success = False
        admin = None
        logging.error(f"Parol yangilashda xatolik: {e}")
    finally:
        conn.close()
    
    await state.finish()
    
    if success and admin:
        await message.answer(
            f"✅ *Parol muvaffaqiyatli o'zgartirildi!*\n\n"
            f"👤 Admin: `{admin['username']}`\n"
            f"🔑 Yangi parol: `{new_password}`\n\n"
            f"⚠️ Parolni xavfsiz joyda saqlang!",
            parse_mode="Markdown",
            reply_markup=get_back_keyboard()
        )
    else:
        await message.answer(
            "❌ Parol yangilashda xatolik yuz berdi!",
            reply_markup=get_back_keyboard()
        )

# Delete admin callback
@dp.callback_query_handler(lambda c: c.data.startswith('delete_admin_'))
async def delete_admin_callback(call: types.CallbackQuery):
    admin_id = call.data.split('_')[2]
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT username FROM admin WHERE id = ?", (admin_id,))
        admin = cursor.fetchone()
    except Exception as e:
        await call.answer("❌ Ma'lumotlarni olishda xatolik!", show_alert=True)
        return
    finally:
        conn.close()
    
    if not admin:
        await call.answer("❌ Admin topilmadi!", show_alert=True)
        return
    
    keyboard = InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        InlineKeyboardButton("✅ Ha, o'chirish", callback_data=f"confirm_delete_{admin_id}"),
        InlineKeyboardButton("❌ Yo'q, bekor qilish", callback_data=f"manage_admin_{admin_id}")
    )
    
    await call.message.edit_text(
        f"⚠️ *Diqqat!*\n\n"
        f"Siz `{admin['username']}` adminni o'chirishni xohlaysizmi?\n\n"
        f"Bu amal qaytarib bo'lmaydi!",
        parse_mode="Markdown",
        reply_markup=keyboard
    )
    await call.answer()

# Confirm delete admin
@dp.callback_query_handler(lambda c: c.data.startswith('confirm_delete_'))
async def confirm_delete_callback(call: types.CallbackQuery):
    admin_id = call.data.split('_')[2]
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT username FROM admin WHERE id = ?", (admin_id,))
        admin = cursor.fetchone()
        
        if admin:
            cursor.execute("DELETE FROM admin WHERE id = ?", (admin_id,))
            conn.commit()
            success = True
        else:
            success = False
    except Exception as e:
        success = False
        admin = None
        logging.error(f"Admin o'chirishda xatolik: {e}")
    finally:
        conn.close()
    
    if success and admin:
        await call.message.edit_text(
            f"✅ *Admin muvaffaqiyatli o'chirildi!*\n\n"
            f"👤 O'chirilgan admin: `{admin['username']}`",
            parse_mode="Markdown",
            reply_markup=get_back_keyboard()
        )
    else:
        await call.message.edit_text(
            "❌ Admin o'chirishda xatolik yuz berdi!",
            reply_markup=get_back_keyboard()
        )
    
    await call.answer()

# Statistics callback
@dp.callback_query_handler(text="statistics")
async def statistics_callback(call: types.CallbackQuery):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Get statistics
        cursor.execute("SELECT COUNT(*) as total FROM admin")
        total_admins = cursor.fetchone()['total']
        
        cursor.execute("SELECT COUNT(*) as total FROM admin WHERE role = 'qabulxona'")
        qabulxona_admins = cursor.fetchone()['total']
        
        cursor.execute("SELECT COUNT(*) as total FROM admin WHERE role = 'admin'")
        super_admins = cursor.fetchone()['total']
        
        cursor.execute("SELECT COUNT(*) as total FROM course_application")
        total_applications = cursor.fetchone()['total']
        
        cursor.execute("SELECT COUNT(*) as total FROM course_application WHERE status = 'pending'")
        pending_applications = cursor.fetchone()['total']
        
        cursor.execute("SELECT COUNT(*) as total FROM contact_message")
        total_messages = cursor.fetchone()['total']
        
        cursor.execute("SELECT COUNT(*) as total FROM contact_message WHERE status = 'unread'")
        unread_messages = cursor.fetchone()['total']
        
        cursor.execute("SELECT COUNT(*) as total FROM news")
        total_news = cursor.fetchone()['total']
        
        cursor.execute("SELECT COUNT(*) as total FROM testimonial WHERE is_approved = 1")
        approved_testimonials = cursor.fetchone()['total']
        
        text = "📊 *Statistika*\n\n"
        text += f"👥 *Adminlar:*\n"
        text += f"• Jami: {total_admins}\n"
        text += f"• Qabulxona: {qabulxona_admins}\n"
        text += f"• Super Admin: {super_admins}\n\n"
        text += f"📝 *Arizalar:*\n"
        text += f"• Jami: {total_applications}\n"
        text += f"• Kutilayotgan: {pending_applications}\n\n"
        text += f"💌 *Xabarlar:*\n"
        text += f"• Jami: {total_messages}\n"
        text += f"• O'qilmagan: {unread_messages}\n\n"
        text += f"📰 *Yangiliklar:* {total_news}\n"
        text += f"⭐ *Tasdiqlangan fikrlar:* {approved_testimonials}"
        
    except Exception as e:
        text = "❌ Statistikalarni olishda xatolik yuz berdi!"
        logging.error(f"Statistika xatoligi: {e}")
    finally:
        conn.close()
    
    await call.message.edit_text(
        text,
        parse_mode="Markdown",
        reply_markup=get_back_keyboard()
    )
    await call.answer()

# Cancel any ongoing state
@dp.callback_query_handler(text="main_menu", state="*")
async def cancel_state(call: types.CallbackQuery, state: FSMContext):
    await state.finish()
    await main_menu_callback(call)

# Handle state cancellation on callback
@dp.callback_query_handler(text="main_menu")
async def main_menu_state_handler(call: types.CallbackQuery, state: FSMContext):
    current_state = await state.get_state()
    if current_state:
        await state.finish()
    await main_menu_callback(call)

if __name__ == '__main__':
    print("Bot ishga tushmoqda...")
    executor.start_polling(dp, skip_updates=True)