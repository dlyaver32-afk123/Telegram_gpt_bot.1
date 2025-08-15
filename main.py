from telethon import TelegramClient, events
import openai
import asyncio
import tempfile
import os

# === Данные ===
api_id = 21608896
api_hash = "d29791e8a9a7c7eb11fe182d671c73b6"
openai.api_key = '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'

GROUP_ID = -1002660989705  # твоя группа

client = TelegramClient("session_name", api_id, api_hash)

# История сообщений
history = {}

# === Запрос к GPT с памятью ===
def ask_gpt(user_id, prompt):
    if user_id not in history:
        history[user_id] = []

    history[user_id].append({"role": "user", "content": prompt})
    history[user_id] = history[user_id][-10:]  # последние 10 сообщений

    try:
        response = openai.ChatCompletion.create(
            model="gpt-4o-mini",
            messages=history[user_id]
        )
    except openai.error.RateLimitError:
        return "Извините, я перегружен( попробуйте ещё раз через минуту!)"
    except Exception as e:
        return f"Ошибка: {e}"

    answer = response.choices[0].message.content
    history[user_id].append({"role": "assistant", "content": answer})
    return answer

# === Распознавание голосовых ===
async def transcribe_voice(file_path):
    with open(file_path, "rb") as audio_file:
        transcript = openai.Audio.transcriptions.create(
            model="whisper-1",
            file=audio_file
        )
    return transcript["text"]

# === Обработчик сообщений (ЛС + группа) ===
@client.on(events.NewMessage(incoming=True))
async def reply_ai(event):
    # Игнорируем ботов
    sender = await event.get_sender()
    if sender.bot:
        return

    # Разрешаем только ЛС и указанную группу
    if not (event.is_private or event.chat_id == GROUP_ID):
        return

    user_id = event.sender_id

    # Обработка голосовых
    if event.message.voice or event.message.audio:
        with tempfile.NamedTemporaryFile(delete=False) as tmp_file:
            await event.download_media(tmp_file.name)
            text = await transcribe_voice(tmp_file.name)
            os.remove(tmp_file.name)
    else:
        text = event.message.message.strip()

    if not text:
        return

    answer = await asyncio.to_thread(ask_gpt, user_id, text)
    await asyncio.sleep(20)  # задержка 20 сек
    await event.reply(answer)

client.start()
print("Бот запущен!")
client.run_until_disconnected()