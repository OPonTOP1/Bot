from flask import Flask, request
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, CommandHandler, ContextTypes
import yt_dlp
import os
import asyncio

TOKEN = os.getenv("TELEGRAM_TOKEN")
PORT = int(os.getenv("PORT", 8080))

app = Flask(__name__)
application = Application.builder().token(TOKEN).build()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("👋 ZzProBot شغال ✅\nأرسل أي رابط للتحميل.")

async def download_media(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    await update.message.reply_text("⏳ جاري التحميل...")

    try:
        ydl_opts = {'outtmpl': '%(title)s.%(ext)s', 'quiet': True}

        if "spotify.com" in url.lower():
            ydl_opts['format'] = 'bestaudio/best'
            ydl_opts['postprocessors'] = [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '192'}]
        else:
            ydl_opts['format'] = 'best'

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)

            if "spotify" in url.lower():
                await update.message.reply_audio(open(filename, 'rb'), caption="✅ تم التحميل")
            else:
                await update.message.reply_video(open(filename, 'rb'), caption="✅ تم التحميل")

        # تنظيف
        for f in os.listdir('.'):
            if os.path.isfile(f) and f.endswith(('.mp4', '.mp3', '.jpg')):
                try: os.remove(f)
                except: pass

    except Exception as e:
        await update.message.reply_text(f"❌ خطأ: {str(e)[:150]}")

application.add_handler(CommandHandler("start", start))
application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, download_media))

@app.route('/' + TOKEN, methods=['POST'])
def webhook():
    update = Update.de_json(request.get_json(), application.bot)
    asyncio.create_task(application.process_update(update))
    return 'ok', 200

@app.route('/')
def home():
    return "✅ ZzProBot شغال"

if __name__ == "__main__":
    # تعيين Webhook
    async def set_webhook():
        try:
            public_url = os.getenv("RAILWAY_PUBLIC_DOMAIN")
            if public_url:
                webhook_url = f"https://{public_url}/{TOKEN}"
                await application.bot.set_webhook(webhook_url)
                print(f"✅ Webhook set: {webhook_url}")
            else:
                print("⚠️ No public domain found")
        except Exception as e:
            print("Webhook error:", e)

    asyncio.run(set_webhook())
    app.run(host='0.0.0.0', port=PORT)
