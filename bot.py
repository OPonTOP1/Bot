from flask import Flask, request
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
import yt_dlp
import os
import asyncio

TOKEN = os.getenv("TELEGRAM_TOKEN")
app = Flask(__name__)

application = Application.builder().token(TOKEN).build()

async def download_media(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    
    if not any(domain in url.lower() for domain in ["tiktok.com", "instagram.com", "spotify.com", "youtu"]):
        await update.message.reply_text("❌ أرسل رابط من: تيك توك، إنستغرام، أو سبوتيفاي")
        return

    await update.message.reply_text("⏳ جاري التحميل...")

    try:
        # إعدادات yt-dlp الذكية
        ydl_opts = {
            'outtmpl': '%(title)s.%(ext)s',
            'noplaylist': False,  # يدعم playlists
            'quiet': True,
        }

        # Spotify → MP3
        if "spotify.com" in url.lower():
            ydl_opts.update({
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'writethumbnail': True,
            })
            await update.message.reply_text("🎵 جاري تحميل الأغنية/القائمة من Spotify...")
        
        # TikTok + Instagram
        else:
            ydl_opts.update({
                'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best',
            })

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)

            # إرسال الفيديو أو الصوت
            if info.get('ext') == 'mp3' or "spotify" in url.lower():
                await update.message.reply_audio(open(filename, 'rb'), 
                                               caption=f"✅ تم التحميل: {info.get('title', 'ملف')}")
            else:
                await update.message.reply_video(open(filename, 'rb'), 
                                               caption=f"✅ تم التحميل بدون watermark")

        # تنظيف الملفات
        if os.path.exists(filename):
            os.remove(filename)
        # حذف الصور المصغرة إذا وجدت
        for f in os.listdir('.'):
            if f.endswith('.jpg') or f.endswith('.webp'):
                os.remove(f)

    except Exception as e:
        await update.message.reply_text(f"❌ خطأ: {str(e)[:300]}")

# إضافة الـ Handler
application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, download_media))

# Webhook لـ Render
@app.route('/' + TOKEN, methods=['POST'])
def webhook():
    update = Update.de_json(request.get_json(), application.bot)
    asyncio.create_task(application.process_update(update))
    return 'ok', 200

@app.route('/')
def home():
    return "✅ البوت شغال - يدعم TikTok + Instagram + Spotify"

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
