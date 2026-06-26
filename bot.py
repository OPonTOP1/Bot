from flask import Flask, request
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, CommandHandler, ContextTypes
import yt_dlp
import os
import asyncio
import logging

logging.basicConfig(level=logging.INFO)

TOKEN = os.getenv("TELEGRAM_TOKEN")
PORT = int(os.getenv("PORT", 8080))

app = Flask(__name__)
application = Application.builder().token(TOKEN).build()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 مرحباً بك في ZzProBot!\n\n"
        "أرسل أي رابط وسأقوم بتحميله بأفضل جودة:\n"
        "• تيك توك (بدون علامة مائية)\n"
        "• إنستغرام (ريلز، بوست، ستوري)\n"
        "• سبوتيفاي (أغاني، ألبومات، قوائم)\n"
        "• يوتيوب، فيسبوك، تويتر، تيوتش، ساوندكلاود وأكثر"
    )

async def download_media(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    
    if not any(d in url.lower() for d in ["tiktok.com", "instagram.com", "spotify.com", "youtube.com", "youtu.be", "facebook.com", "x.com", "twitter.com", "twitch.tv", "soundcloud.com"]):
        await update.message.reply_text("❌ أرسل رابط صحيح من المواقع المدعومة")
        return

    processing_msg = await update.message.reply_text("⏳ جاري التحميل...")

    try:
        ydl_opts = {
            'outtmpl': '%(title)s.%(ext)s',
            'noplaylist': False,
            'quiet': True,
            'no_warnings': True,
            'ignoreerrors': True,
        }

        if "spotify.com" in url.lower():
            ydl_opts.update({
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'writethumbnail': True,
                'embedthumbnail': True,
                'addmetadata': True,
            })
        else:
            ydl_opts.update({
                'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best',
                'merge_output_format': 'mp4',
            })

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            if not info:
                await processing_msg.edit_text("❌ لم يتم العثور على المحتوى")
                return

            filename = ydl.prepare_filename(info)
            file_size = os.path.getsize(filename) if os.path.exists(filename) else 0

            if file_size > 48000000:
                await update.message.reply_document(open(filename, 'rb'), caption=f"✅ {info.get('title', 'ملف')}")
            elif info.get('ext') == 'mp3' or "spotify" in url.lower():
                await update.message.reply_audio(open(filename, 'rb'), caption=f"✅ {info.get('title', 'الأغنية')}")
            else:
                await update.message.reply_video(open(filename, 'rb'), caption="✅ تم التحميل بنجاح")

        # تنظيف الملفات
        for f in os.listdir('.'):
            if os.path.isfile(f) and f.endswith(('.mp4', '.mp3', '.m4a', '.jpg', '.webp')):
                try:
                    os.remove(f)
                except:
                    pass

        await processing_msg.delete()

    except Exception as e:
        try:
            await processing_msg.edit_text(f"❌ خطأ: {str(e)[:200]}")
        except:
            await update.message.reply_text("❌ حدث خطأ أثناء التحميل")

application.add_handler(CommandHandler("start", start))
application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, download_media))

@app.route('/' + TOKEN, methods=['POST'])
def webhook():
    update = Update.de_json(request.get_json(), application.bot)
    asyncio.create_task(application.process_update(update))
    return 'ok', 200

@app.route('/')
def home():
    return "✅ ZzProBot شغال 24/7"

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=PORT)
