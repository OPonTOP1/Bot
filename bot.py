from flask import Flask, request
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, CommandHandler, ContextTypes
import yt_dlp
import os
import asyncio

TOKEN = os.getenv("TELEGRAM_TOKEN")
app = Flask(__name__)

application = Application.builder().token(TOKEN).build()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 مرحباً بك في بوت التحميل المتطور!\n\n"
        "أرسل أي رابط مباشرة وسأقوم بتحميله بأفضل جودة:\n"
        "• تيك توك (بدون علامة مائية)\n"
        "• إنستغرام (ريلز، بوست، ستوري)\n"
        "• سبوتيفاي (أغاني، ألبومات، قوائم)\n"
        "• يوتيوب، فيسبوك، تويتر/X، ريدميت، تيوتش، ساوندكلاود، فيميو وأكثر من 1800 موقع آخر.\n\n"
        "اكتب /help للمزيد من التفاصيل."
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🔰 كيفية الاستخدام:\n\n"
        "• فقط أرسل الرابط\n"
        "• يدعم القوائم والألبومات والتشغيل التلقائي\n"
        "• للموسيقى: ينزل MP3 بجودة 192kbps مع غلاف ومعلومات\n"
        "• للفيديوهات: أعلى جودة متاحة بدون watermark\n\n"
        "المواقع المدعومة: تيك توك، إنستغرام، سبوتيفاي، يوتيوب، فيسبوك، X، ريدميت، تيوتش، ساوندكلاود، وغيرها الكثير."
    )

async def download_media(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    
    # قائمة واسعة من الدومينات الشائعة
    supported_domains = [
        "tiktok.com", "instagram.com", "spotify.com", "youtube.com", "youtu.be",
        "facebook.com", "fb.watch", "x.com", "twitter.com", "reddit.com",
        "twitch.tv", "soundcloud.com", "vimeo.com", "dailymotion.com"
    ]
    
    if not any(domain in url.lower() for domain in supported_domains):
        await update.message.reply_text("❌ يرجى إرسال رابط صحيح من المواقع المدعومة (تيك توك، إنستغرام، سبوتيفاي، يوتيوب، فيسبوك، إلخ).")
        return

    processing_msg = await update.message.reply_text("⏳ جاري التحميل بأفضل جودة متاحة...")

    try:
        ydl_opts = {
            'outtmpl': '%(title)s.%(ext)s',
            'noplaylist': False,
            'quiet': True,
            'no_warnings': True,
            'ignoreerrors': True,
            'socket_timeout': 30,
        }

        # Spotify - موسيقى عالية الجودة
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
            await processing_msg.edit_text("🎵 جاري تحميل الموسيقى من سبوتيفاي...")

        # فيديوهات عامة (تيك توك، إنستغرام، يوتيوب، إلخ)
        else:
            ydl_opts.update({
                'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best',
                'merge_output_format': 'mp4',
            })
            await processing_msg.edit_text("📥 جاري تحميل الفيديو بأعلى جودة...")

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            if not info:
                await processing_msg.edit_text("❌ لم يتم العثور على المحتوى أو غير مدعوم حالياً.")
                return

            filename = ydl.prepare_filename(info)

            # التعامل مع حجم الملف (حد تليجرام 50MB)
            file_size = os.path.getsize(filename) if os.path.exists(filename) else 0
            
            if file_size > 48000000:
                await processing_msg.edit_text("⚠️ الملف كبير، يتم إرساله كمستند...")
                await update.message.reply_document(open(filename, 'rb'), caption=f"✅ {info.get('title', 'ملف')}")
            elif info.get('ext') == 'mp3' or "spotify" in url.lower():
                await update.message.reply_audio(open(filename, 'rb'), 
                                               caption=f"✅ {info.get('title', 'الأغنية')}")
            else:
                await update.message.reply_video(open(filename, 'rb'), 
                                               caption=f"✅ تم التحميل بنجاح")

        # تنظيف الملفات تلقائياً
        for f in os.listdir('.'):
            if os.path.isfile(f) and f.endswith(('.mp4', '.mp3', '.m4a', '.jpg', '.webp', '.png')):
                try:
                    os.remove(f)
                except:
                    pass

        await processing_msg.delete()

    except Exception as e:
        error_msg = str(e)[:250]
        try:
            await processing_msg.edit_text(f"❌ حدث خطأ: {error_msg}\nحاول مرة أخرى أو جرب رابط آخر.")
        except:
            await update.message.reply_text("❌ حدث خطأ أثناء المعالجة، يرجى المحاولة لاحقاً.")

application.add_handler(CommandHandler("start", start))
application.add_handler(CommandHandler("help", help_command))
application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, download_media))

@app.route('/' + TOKEN, methods=['POST'])
def webhook():
    update = Update.de_json(request.get_json(), application.bot)
    asyncio.create_task(application.process_update(update))
    return 'ok', 200

@app.route('/')
def home():
    return "✅ البوت يعمل بنجاح ويدعم أكثر من 1800 موقع"

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
