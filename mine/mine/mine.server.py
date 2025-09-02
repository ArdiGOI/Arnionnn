from storage import save_data, load_data, USERS, PAYMENTS
from multiprocessing import context
import random
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from storage import save_data
try:
    users_payments = load_data()
    if isinstance(users_payments, tuple) and len(users_payments) == 2:
        USERS, PAYMENTS = users_payments
    else:
        USERS, PAYMENTS = {}, []
except Exception:
    USERS, PAYMENTS = {}, []

# 📌 Цитаты
quotes = [
    "✨ Великие дела начинаются с маленьких шагов!",
    "🔥 Никогда не сдавайся, даже если трудно.",
    "💎 Улыбайся — это твоя суперсила!"
]

# 📌 Токен и админы
BOT_TOKEN = "8206948334:AAHtfbDAkaZ_jTnQcRMzN8MJ9s-dR_F8emM"
ADMINS = [7355958504, 7918938217]
ADMIN_ID = 7918938217

# 📌 Данные
USERS = {}     # {user_id: {"username": str, "balance": int, "role": str, "mc_nick": str}}
PAYMENTS = []  # [{"user_id": int, "amount": int}]
load_data()

# 📌 Фото и инфо
SERVER_PHOTO = "https://github.com/NUREKE178/cofee.BOT/blob/main/5285141181568778429_121.jpg?raw=true"

SERVER_INFO = """
⚡️ Arnion Minecraft Server ⚡️

🌍 Версия: 1.21.1
👥 admin: @nu4lan
👥 Онлайн: 50+
📜 Особенности:
   • Экономика и донат
   • PvP арены
   • Уникальные плагины
   • Кланы и войны

🎮 Подключайся: arnion.hopto.org:32779
"""

# ───────────────────── UI helpers ─────────────────────
async def safe_edit(query, text, reply_markup=None, parse_mode="Markdown"):
    try:
        if query.message and (query.message.caption is not None or query.message.photo):
            await query.edit_message_caption(caption=text, reply_markup=reply_markup, parse_mode=parse_mode)
        else:
            await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode=parse_mode)
    except Exception as e:
        logging.warning(f"safe_edit error: {e}")

# ───────────────────── START ─────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📜 Инфо о сервере", callback_data="info")],
        [InlineKeyboardButton("💳 Донат & Оплата или Вайтлист", callback_data="donate")],
        [InlineKeyboardButton("🌍 Как зайти?", callback_data="join")],
        [InlineKeyboardButton("👤 Профиль", callback_data="profile")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_photo(
        photo=SERVER_PHOTO,
        caption="🎮 Добро пожаловать в *Arnion Server Bot*!\n\nВыбери раздел 👇",
        parse_mode="Markdown",
        reply_markup=reply_markup
    )

# ───────────────────── PROFILE ─────────────────────
async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.callback_query:
        user = update.callback_query.from_user
        chat_id = user.id
    else:
        user = update.message.from_user
        chat_id = user.id

    username = user.username or "NoUsername"
    if chat_id not in USERS:
        USERS[chat_id] = {"username": username, "balance": 0, "role": "User", "mc_nick": ""}

    u = USERS[chat_id]

    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("⬅ Назад", callback_data="back")],
    ])

    text = (
        f"👤 Логин: @{u['username']}\n"
        f"💰 Баланс: {u['balance']}₸\n"
        f"🔑 Роль: {u['role']}\n"
        f"🎮 Ник: {u['mc_nick'] or '—'}"
    )

    if update.callback_query and (update.callback_query.message.caption is not None or update.callback_query.message.photo):
        await update.callback_query.edit_message_caption(caption=text, reply_markup=kb)
    elif update.callback_query:
        await update.callback_query.edit_message_text(text=text, reply_markup=kb)
    else:
        await update.message.reply_text(text, reply_markup=kb)

# ───────────────────── MESSAGE (ник) ─────────────────────
async def save_nick(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Тек "киік" күтіп тұрғанда өңдейміз
    if not context.user_data.get("awaiting_nick"):
        return

    mc_nick = (update.message.text or "").strip()
    if not mc_nick:
        await update.message.reply_text("⚠ Отправьте никнейм текстом!")
        return

    user = update.message.from_user
    uid = user.id
    username = user.username or "NoUsername"

    # Создаем запись (немесе жаңартамыз)
    if uid not in USERS:
        USERS[uid] = {"username": username, "balance": 0, "role": "User", "mc_nick": mc_nick}
    else:
        USERS[uid]["mc_nick"] = mc_nick

    # Сохраняем данные
    try:
        save_data(USERS, PAYMENTS)
    except Exception as e:
        logging.warning(f"save_data failed: {e}")

    # Скидываем флаг ожидания
    context.user_data["awaiting_nick"] = False

    # Уведомляем админов
    for admin_id in ADMINS:
        try:
            await context.bot.send_message(
                admin_id,
                f"🆕 Новый ник!\n👤 @{username}\n🎮 Ник: {mc_nick}\nUID: {uid}"
            )
        except Exception as e:
            logging.warning(f"Не удалось отправить админ-уведомление {admin_id}: {e}")

    # Отправляем игроку кнопки выбора роли (ВАЖНО: используем kb здесь)
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("⭐ VIP – 450₽ / 2997₸", callback_data="buy_vip")],
        [InlineKeyboardButton("⚔ Duelist – 750₽ / 4995₸", callback_data="buy_duelist")],
        [InlineKeyboardButton("👑 Legend – 1500₽ / 9990₸", callback_data="buy_legend")],
        [InlineKeyboardButton("⬅ Назад", callback_data="back")]
    ])

    await update.message.reply_text(
        "✅ Никнейм сохранён!\n\nВыберите роль для покупки 👇",
        reply_markup=kb
    )

# ───────────────────── BUTTONS ─────────────────────
async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "info":
        await safe_edit(
            query,
            text=SERVER_INFO,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅ Назад", callback_data="back")]]),
            parse_mode="Markdown"
        )

    elif query.data == "donate":
        context.user_data["awaiting_nick"] = True
        await safe_edit(
            query,
            text="🎮 Введите свой никнейм в Minecraft:",
            reply_markup=None
        )

    elif query.data == "kaspi1":
        await safe_edit(
            query,
            text="💵 Kaspi перевод:\n\nКарта: Нұрлан Х.\n`4400 4300 4229 1788`",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅ Назад", callback_data="back")]]),
            parse_mode="Markdown"
        )

    elif query.data == "kaspi2":
        await safe_edit(
            query,
            text="💵 Kaspi перевод:\n\nКарта: Ардана Н.\n`4400 4303 0010 4319`",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅ Назад", callback_data="back")]]),
            parse_mode="Markdown"
        )

    elif query.data == "join":
        await safe_edit(
            query,
            text="🌍 Чтобы подключиться:\n"
                 "1. Скачай Minecraft 1.21.1\n"
                 "2. Добавь сервер: arnion.hopto.org:32779\n"
                 "3. Введи /register <пароль> <повторите пароль>\n"
                 "4. Играй с друзьями! 🎉",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅ Назад", callback_data="back")]]),
            parse_mode="Markdown"
        )

    elif query.data == "profile":
        await profile(update, context)

    elif query.data == "buy_vip":
        await safe_edit(
            query,
            text="⭐ Вы выбрали *VIP*\n\nЦена: 450₽ или 2997₸\n\nВыберите метод оплаты 👇",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("💎 TON", url="https://t.me/ard_9999")],
                [InlineKeyboardButton("🥝 QIWI", url="https://qiwi.com")],
                [InlineKeyboardButton("💵 Kaspi 1", callback_data="kaspi1")],
                [InlineKeyboardButton("💵 Kaspi 2", callback_data="kaspi2")],
                [InlineKeyboardButton("⬅ Назад", callback_data="back")]
            ]),
            parse_mode="Markdown"
        )

    elif query.data == "buy_duelist":
        await safe_edit(
            query,
            text="⚔ Вы выбрали *Duelist*\n\nЦена: 750₽ или 4995₸\n\nВыберите метод оплаты 👇",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("💎 TON", url="https://t.me/ard_9999")],
                [InlineKeyboardButton("🥝 QIWI", url="https://qiwi.com")],
                [InlineKeyboardButton("💵 Kaspi 1", callback_data="kaspi1")],
                [InlineKeyboardButton("💵 Kaspi 2", callback_data="kaspi2")],
                [InlineKeyboardButton("⬅ Назад", callback_data="back")]
            ]),
            parse_mode="Markdown"
        )

    elif query.data == "buy_legend":
        await safe_edit(
            query,
            text="👑 Вы выбрали *Legend*\n\nЦена: 1500₽ или 9990₸ (1 месяц)\n\nВыберите метод оплаты 👇",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("💎 TON", url="https://t.me/ard_9999")],
                [InlineKeyboardButton("🥝 QIWI", url="https://qiwi.com")],
                [InlineKeyboardButton("💵 Kaspi 1", callback_data="kaspi1")],
                [InlineKeyboardButton("💵 Kaspi 2", callback_data="kaspi2")],
                [InlineKeyboardButton("⬅ Назад", callback_data="back")]
            ]),
            parse_mode="Markdown"
        )

    elif query.data == "back":
        await safe_edit(
            query,
            text="🎮 Добро пожаловать в *Arnion Server Bot*!\n\nВыбери раздел 👇",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📜 Инфо о сервере", callback_data="info")],
                [InlineKeyboardButton("💳 Донат & Оплата", callback_data="donate")],
                [InlineKeyboardButton("🌍 Как зайти?", callback_data="join")],
                [InlineKeyboardButton("👤 Профиль", callback_data="profile")]
            ]),
            parse_mode="Markdown"
        )

# ───────────────────── ADMIN ─────────────────────
async def users(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return await update.message.reply_text("⛔ Доступ запрещён")

    if not USERS:
        return await update.message.reply_text("👥 Пользователи: пока пусто")

    lines = ["👥 Пользователи:"]
    for uid, data in USERS.items():
        lines.append(f"• @{data['username']} | Баланс: {data['balance']}₸ | Роль: {data['role']} | Ник: {data.get('mc_nick','—')}")
    await update.message.reply_text("\n".join(lines))

async def payments(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMINS:
        return await update.message.reply_text("⛔ Доступ запрещён")

    if not PAYMENTS:
        return await update.message.reply_text("💳 Платежи: пока пусто")

    lines = ["💳 Платежи:"]
    for p in PAYMENTS:
        lines.append(f"UID {p['user_id']} → {p['amount']}₸")
    await update.message.reply_text("\n".join(lines))

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMINS:
        return await update.message.reply_text("⛔ Доступ запрещён")

    total_users = len(USERS)
    total_payments = sum(p["amount"] for p in PAYMENTS)
    await update.message.reply_text(f"📊 Статистика:\n👥 Пользователей: {total_users}\n💳 Всего оплат: {total_payments}₸")

async def set_role(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return await update.message.reply_text("❌ У вас нет прав.")

    try:
        args = context.args
        if len(args) < 2:
            return await update.message.reply_text("⚠ Использование: /setrole @username ROLE")

        username = args[0].replace("@", "")
        role = args[1]

        user_id = None
        for uid, data in USERS.items():
            if data["username"] == username:
                user_id = uid
                break

        if not user_id:
            return await update.message.reply_text(f"❌ Пользователь @{username} не найден.")

        USERS[user_id]["role"] = role
        await update.message.reply_text(f"✅ Пользователю @{username} назначена роль: {role}")
    except Exception as e:
        await update.message.reply_text(f"⚠ Ошибка: {e}")

async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"Твой ID: {update.effective_user.id}")

# ───────────────────── MAIN ─────────────────────
def main():
    logging.basicConfig(level=logging.INFO)
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("profile", profile))
    app.add_handler(CommandHandler("users", users))
    app.add_handler(CommandHandler("payments", payments))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("setrole", set_role))
    app.add_handler(CommandHandler("myid", myid))

    app.add_handler(CallbackQueryHandler(button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, save_nick))

    print("✅ Бот запущен...")
    app.run_polling()

if __name__ == "__main__":
    main()




