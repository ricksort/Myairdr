 import sqlite3
import time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes

conn = sqlite3.connect('airdrops.db', check_same_thread=False)
cursor = conn.cursor()

cursor.execute('''
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    points INTEGER DEFAULT 0,
    last_checkin INTEGER DEFAULT 0,
    referred_by INTEGER DEFAULT NULL
)
''')
conn.commit()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    args = context.args
    referred_by = None

    if args:
        try:
            referred_by = int(args[0])
        except:
            referred_by = None

    cursor.execute('SELECT user_id FROM users WHERE user_id=?', (user.id,))
    if cursor.fetchone() is None:
        cursor.execute('INSERT INTO users (user_id, username, referred_by) VALUES (?, ?, ?)',
                       (user.id, user.username, referred_by))
        conn.commit()

        if referred_by:
            cursor.execute('UPDATE users SET points = points + 10 WHERE user_id=?', (referred_by,))
            conn.commit()

    keyboard = [
        [InlineKeyboardButton("✅ Daily Check-in", callback_data='checkin')],
        [InlineKeyboardButton("⭐ My Points", callback_data='mypoints')],
        [InlineKeyboardButton("📢 Join Channels", callback_data='join_channels')],
        [InlineKeyboardButton("👥 Invite Friends", callback_data='referral')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text("Welcome to the Airdrop Bot!", reply_markup=reply_markup)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    await query.answer()

    if query.data == 'checkin':
        now = int(time.time())
        cursor.execute('SELECT last_checkin, points FROM users WHERE user_id=?', (user_id,))
        row = cursor.fetchone()

        if not row:
            await query.edit_message_text("Please register first by sending /start.")
            return

        last_checkin, points = row

        if now - last_checkin < 86400:
            await query.edit_message_text("You have already checked in today. Try again tomorrow!")
            return

        points += 5
        cursor.execute('UPDATE users SET points=?, last_checkin=? WHERE user_id=?', (points, now, user_id))
        conn.commit()
        await query.edit_message_text(f"Check-in successful! Your points: {points}")

    elif query.data == 'mypoints':
        cursor.execute('SELECT points FROM users WHERE user_id=?', (user_id,))
        row = cursor.fetchone()
        if row:
            points = row[0]
            await query.edit_message_text(f"Your current points: {points}")
        else:
            await query.edit_message_text("Please register first by sending /start.")

    elif query.data == 'join_channels':
        text = "Please join the following channels:\n"
        text += "\n".join([
            "👉 @YSDT_Official",
            "👉 https://t.me/YSDT_Official"
        ])
        await query.edit_message_text(text)

    elif query.data == 'referral':
        bot_username = context.bot.username
        ref_link = f"https://t.me/{bot_username}?start={user_id}"
        await query.edit_message_text(f"Your referral link:\n{ref_link}")

def main():
    TOKEN = "7570375179:AAGjmn5sYuQ4eszUt2NvE2t6lJX8LgW1csA"
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))

    app.run_polling()

if __name__ == '__main__':
    main()
