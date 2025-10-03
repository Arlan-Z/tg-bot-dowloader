import os
import yt_dlp
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text('Привет! Отправь мне ссылку на YouTube видео или плейлист, и я его скачаю.')

async def download_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text
    chat_id = update.message.chat_id
    message = await update.message.reply_text('Получил ссылку. Начинаю обработку...')

    try:

        ydl_opts = {
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            'outtmpl': '%(title)s.%(ext)s', 
            'noplaylist': True, 
            'quiet': True,
            'merge_output_format': 'mp4'
        }

        if 'playlist' in url:
            await message.edit_text('Обнаружен плейлист. Получаю информацию о видео...')
            with yt_dlp.YoutubeDL({'extract_flat': True, 'quiet': True}) as ydl:
                playlist_info = ydl.extract_info(url, download=False)
            
            if 'entries' in playlist_info:
                for i, video_info in enumerate(playlist_info['entries'], 1):
                    video_url = video_info['url']
                    video_title = video_info.get('title', 'Без названия')
                    await message.edit_text(f'Скачиваю видео {i} из {len(playlist_info["entries"])}: {video_title}')
                    
                    try:
                        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                            info = ydl.extract_info(video_url, download=True)
                            filename = ydl.prepare_filename(info)
                        
                        await context.bot.send_video(chat_id=chat_id, video=open(filename, 'rb'), supports_streaming=True, caption=video_title)
                        os.remove(filename) 
                    except Exception as e:
                        await update.message.reply_text(f'Не удалось скачать видео "{video_title}". Ошибка: {e}')

                await message.edit_text('Все видео из плейлиста скачаны!')
            else:
                await message.edit_text('Не удалось найти видео в этом плейлисте.')

        else: 
            await message.edit_text('Начинаю скачивание видео...')
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                filename = ydl.prepare_filename(info)

            await message.edit_text(f'Видео "{info.get("title")}" скачано. Отправляю...')

            await context.bot.send_video(chat_id=chat_id, video=open(filename, 'rb'), supports_streaming=True, caption=info.get("title"))
            os.remove(filename)
    
    except yt_dlp.utils.DownloadError as e:
        await message.edit_text(f'Ошибка скачивания: Убедитесь, что ссылка верна и видео доступно.')
    except Exception as e:
        await message.edit_text(f'Произошла непредвиденная ошибка: {e}')

def main():
    application = ApplicationBuilder().token(TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, download_video))
    application.run_polling()

if __name__ == '__main__':
    main()