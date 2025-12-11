import os
import logging
import sqlite']]
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, CallbackQueryHandler, MessageHandler, filters
import openai

TOKEN = os.getenv("TELEGRAM_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID", "7513078748")
openai.api_key = os.getenv("OPENAI_API_KEY", "")

logging.basicConfig(level=logging.INFO)

conn = sqlite3.connect("data.db", check_same_thread=False)
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY, user TEXT, service TEXT, phone TEXT, note TEXT, date TEXT)''')
c.execute('''CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY, name TEXT, price INTEGER, desc TEXT)''')
conn.commit()

# نمونه خدمات
if c.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
    c.executemany("INSERT INTO products VALUES (NULL,?,?,?)", [
        ("پرینت رنگی A4", 1500, "هر صفحه"),
        ("پرینت سیاه سفید", 500, "هر صفحه"),
        ("کپی", 300, "هر صفحه"),
        ("لمینت A4", 8000, ""),
        ("ثبت نام سجام", 85000, "کامل"),
        ("کارت سوخت", 120000, "المثنی"),
        ("ساخت ایمیل", 10000, ""),
        ("تایپ و ترجمه", 0, "توافقی")
    ])
    conn.commit()

def menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🛍 لیست خدمات", callback_data="list")],
        [InlineKeyboardButton("📝 ثبت سفارش", callback_data="order")],
        [InlineKeyboardButton("📦 پیگیری", callback_data="track")],
        [InlineKeyboardButton("🤖 چت هوش", callback_data="chat")],
        [InlineKeyboardButton("📞 پشتیبانی", callback_data="support")]
    ])

async def start(u: Update, c):
    await u.message.reply_text("سلام! به ربات خدمات کاوش خوش اومدی 🔥", reply_markup=menu())

async def btn(u: Update, c):
    q = u.callback_query; await q.answer(); d = q.data
    if d == "list":
        rows = c.execute("SELECT name, price, desc FROM products").fetchall()
        txt = "خدمات:\n\n" + "\n".join([f"• {n} → {p:,} تومان {desc}" for n,p,desc in rows])
        await q.edit_message_text(txt, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("منو", callback_data="back")]]))
    elif d == "order":
        rows = c.execute("SELECT id, name FROM products").fetchall()
        kb = [[InlineKeyboardButton(n, callback_data=f"sel_{i}")] for i,n in rows]
        kb += [[InlineKeyboardButton("منو", callback_data="back")]]
        await q.edit_message_text("کدام خدمت؟", reply_markup=InlineKeyboardMarkup(kb))
    elif d.startswith("sel_"):
        name = c.execute("SELECT name FROM products WHERE id=?", (d[4:],)).fetchone()[0]
        c.user_data["service"] = name
        await q.edit_message_text(f"خدمت: {name}\nشماره تماس رو بفرست:")
    elif d == "back":
        await q.edit_message_text("منو:", reply_markup=menu())

async def text(u: Update, c):
    if "service" in c.user_data:
        if "phone" not in c.user_data:
            c.user_data["phone"] = u.message.text
            await u.message.reply_text("توضیحات یا تعداد بنویس (یا 'ندارم'):")
            return
        note = u.message.text if u.message.text != "ندارم" else ""
        service = c.user_data["service"]
        phone = c.user_data["phone"]
        name = u.message.from_user.full_name
        c.execute("INSERT INTO orders VALUES (NULL,?,?,?,?,?)", (name, service, phone, note, datetime.now().strftime("%Y-%m-%d %H:%M")))
        conn.commit()
        oid = c.lastrowid
        await u.message.reply_text(f"سفارش ثبت شد! کد: #{oid} 🔥", reply_markup=menu())
        await c.bot.send_message(int(ADMIN_ID), f"سفارش جدید #{oid}\nاز: {name}\nخدمت: {service}\nتماس: {phone}\nتوضیح: {note}")
        c.user_data.clear()
        return
    await u.message.reply_text("از منو استفاده کن!", reply_markup=menu())

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(btn))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text))
app.run_polling()
