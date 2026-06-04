import asyncio
import os
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
import yt_dlp

# ВСТАВЬТЕ СВОЙ ТОКЕН СЮДА
TOKEN = "8968871825:AAHyWU8rF6Z2l3_iLx-LRRzLbh4T8AbXe5k"

bot = Bot(token=TOKEN)
dp = Dispatcher()

user_links = {}

def get_download_kb():
    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(text="🎬 1080p", callback_data="dl_1080"))
    builder.row(types.InlineKeyboardButton(text="🎬 720p", callback_data="dl_720"))
    builder.row(types.InlineKeyboardButton(text="🎬 480p", callback_data="dl_480"))
    builder.row(types.InlineKeyboardButton(text="🎵 Скачать звук", callback_data="dl_audio"))
    return builder.as_markup()

async def start_download_process(message: types.Message, user_id: int, quality: str):
    url = user_links.get(user_id)
    if not url:
        await message.answer("❌ Ссылка не найдена. Сначала отправьте мне ссылку на YouTube-видео!")
        return

    status_msg = await message.answer(f"⏳ Начинаю скачивание ({quality})... Это может занять время.")
    folder = f"downloads/{user_id}"
    os.makedirs(folder, exist_ok=True)
    
    if quality == "audio":
        opts = {
            'format': 'bestaudio/best',
            'outtmpl': f'{folder}/%(title)s.%(ext)s',
            'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '192'}],
        }
    else:
        opts = {
            'format': f'bestvideo[height<={quality}]+bestaudio/best',
            'outtmpl': f'{folder}/%(title)s.%(ext)s',
            'merge_output_format': 'mp4',
        }

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            file_path = ydl.prepare_filename(info)
            if quality == "audio":
                file_path = os.path.splitext(file_path) + ".mp3"

        # --- ПРОВЕРКА РАЗМЕРА ФАЙЛА ПЕРЕД ОТПРАВКОЙ ---
        file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
        
        if file_size_mb > 49.5:  # Оставляем небольшой запас до 50 МБ
            await message.answer(
                f"⚠️ К сожалению, файл получился слишком большим ({file_size_mb:.1f} МБ).\n"
                f"Стандартный лимит Telegram для ботов — 50 МБ. Попробуйте выбрать качество ниже (например, 480p)."
            )
            if os.path.exists(file_path):
                os.remove(file_path)
            return

        # Если файл проходит по лимитам, отправляем его
        file = types.FSInputFile(file_path)
        if quality == "audio":
            await message.answer_audio(file, caption="🎵 Ваш звук готов!")
        else:
            await message.answer_video(file, caption=f"🎬 Видео в качестве {quality}p")
        
        if os.path.exists(file_path):
            os.remove(file_path)
        
    except Exception as e:
        await message.answer(f"❌ Ошибка при обработке: {str(e)[:100]}...")
    finally:
        try:
            await status_msg.delete()
        except:
            pass

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer("Привет! Пришли мне ссылку на видео с YouTube, а затем выбери качество.")

@dp.message(Command("1080"))
async def cmd_1080(message: types.Message):
    await start_download_process(message, message.from_user.id, "1080")

@dp.message(Command("720"))
async def cmd_720(message: types.Message):
    await start_download_process(message, message.from_user.id, "720")

@dp.message(Command("480"))
async def cmd_480(message: types.Message):
    await start_download_process(message, message.from_user.id, "480")

@dp.message(Command("audio"))
async def cmd_audio(message: types.Message):
    await start_download_process(message, message.from_user.id, "audio")

@dp.message(F.text.contains("youtube.com") | F.text.contains("youtu.be"))
async def process_link(message: types.Message):
    user_links[message.from_user.id] = message.text
    await message.answer("Ссылка принята! Выберите качество:", reply_markup=get_download_kb())

@dp.callback_query(F.data.startswith("dl_"))
async def download_callback(callback: types.CallbackQuery):
    quality = callback.data.split("_")[1]
    await callback.message.delete()
    await start_download_process(callback.message, callback.from_user.id, quality)

async def main():
    print("Бот успешно перезапущен с защитой от больших файлов...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    await main()

