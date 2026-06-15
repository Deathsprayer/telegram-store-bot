from telegram import Update, LabeledPrice
from telegram.ext import Application, CommandHandler, PreCheckoutQueryHandler, MessageHandler, ContextTypes, filters
import os
import psycopg2
from datetime import datetime, timedelta

BOT_TOKEN = os.getenv("8986261566:AAGinNYTo3zVXgre56C5vEmLly4Gf3B-_hc")
DATABASE_URL = os.getenv("DATABASE_URL")

# Create table on startup
def init_db():
    conn = psycopg2.connect(DATABASE_URL, sslmode='require')
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS premium_users (
            user_id BIGINT PRIMARY KEY,
            expiry_date TIMESTAMP
        )
    """)
    conn.commit()
    cur.close()
    conn.close()

def add_premium(user_id, days=30):
    expiry = datetime.now() + timedelta(days=days)
    conn = psycopg2.connect(DATABASE_URL, sslmode='require')
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO premium_users (user_id, expiry_date)
        VALUES (%s, %s)
        ON CONFLICT (user_id)
        DO UPDATE SET expiry_date = %s
    """, (user_id, expiry, expiry))
    conn.commit()
    cur.close()
    conn.close()

def is_premium(user_id):
    conn = psycopg2.connect(DATABASE_URL, sslmode='require')
    cur = conn.cursor()
    cur.execute("SELECT expiry_date FROM premium_users WHERE user_id = %s", (user_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if row:
        return row[0] > datetime.now()
    return False

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    status = "Premium" if is_premium(update.effective_user.id) else "Free"
    await update.message.reply_text(f"Hi! Status: {status}\nSend /buy to unlock Premium for 100 Stars")

async def buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_invoice(
        chat_id=update.effective_chat.id,
        title="Premium Access",
        description="Unlock unlimited bot usage for 1 month",
        payload="premium_1_month",
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice("1 Month Premium", 100)]
    )

async def precheckout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.pre_checkout_query.answer(ok=True)

async def payment_success(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    add_premium(user_id, days=30) # gives 30 days premium
    await update.message.reply_text("Payment received! You’re Premium for 1 month.")

async def secret_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_premium(update.effective_user.id):
        await update.message.reply_text("This is a premium feature. Use /buy")
        return
    await update.message.reply_text("Welcome to premium features!")

def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("buy", buy))
    app.add_handler(CommandHandler("secret", secret_command))
    app.add_handler(PreCheckoutQueryHandler(precheckout))
    app.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, payment_success))

    app.run_polling()

if __name__ == "__main__":
    main()
