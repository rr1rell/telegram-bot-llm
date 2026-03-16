#!/usr/bin/env python3
"""
Telegram бот с интеграцией LLM через OpenRouter API
"""

import os
import logging
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, types
from aiogram.contrib.middlewares.logging import LoggingMiddleware
from aiogram.utils import executor
from openai import OpenAI

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Конфигурация
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "nvidia/nemotron-3-super-120b-a12b:free")

# Проверка наличия токенов
if not TELEGRAM_TOKEN:
    logger.error("TELEGRAM_TOKEN не найден в .env файле")
    exit(1)

if not OPENROUTER_API_KEY:
    logger.error("OPENROUTER_API_KEY не найден в .env файле")
    exit(1)

# Инициализация OpenAI клиента для OpenRouter
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY,
)

# Инициализация бота
bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher(bot)
dp.middleware.setup(LoggingMiddleware())

# Словарь для хранения истории диалогов
user_conversations = {}

# Команда /start
@dp.message_handler(commands=['start'])
async def cmd_start(message: types.Message):
    """Обработчик команды /start"""
    user_name = message.from_user.first_name
    welcome_text = (
        f"👋 Привет, {user_name}!\n\n"
        f"Я AI-бот, работающий через OpenRouter API. "
        f"Я использую модель {OPENROUTER_MODEL}.\n\n"
        f"Просто напиши мне что-нибудь, и я отвечу!\n"
        f"Команды:\n"
        f"/help - показать справку\n"
        f"/clear - очистить историю диалога"
    )
    await message.reply(welcome_text)

# Команда /help
@dp.message_handler(commands=['help'])
async def cmd_help(message: types.Message):
    """Обработчик команды /help"""
    help_text = (
        "🤖 **Как пользоваться ботом:**\n\n"
        "1. Просто отправь любое сообщение\n"
        "2. Бот отправит твой запрос в AI модель\n"
        "3. Получишь ответ от нейросети\n\n"
        "**Команды:**\n"
        "/start - начать работу\n"
        "/help - показать это сообщение\n"
        "/clear - очистить историю диалога\n\n"
        f"**Текущая модель:** {OPENROUTER_MODEL}"
    )
    await message.reply(help_text, parse_mode="Markdown")

# Команда /clear для очистки истории
@dp.message_handler(commands=['clear'])
async def cmd_clear(message: types.Message):
    """Очистка истории диалога"""
    user_id = message.from_user.id
    if user_id in user_conversations:
        del user_conversations[user_id]
    await message.reply("🧹 История диалога очищена!")

# Обработка текстовых сообщений (не команд)
@dp.message_handler()
async def handle_message(message: types.Message):
    """Обработчик текстовых сообщений"""
    user_id = message.from_user.id
    user_input = message.text
    
    # Показываем "печатает..."
    await bot.send_chat_action(message.chat.id, "typing")
    
    try:
        # Подготовка сообщений для API
        messages = []
        
        # Добавляем системное сообщение
        messages.append({
            "role": "system",
            "content": "Ты полезный AI-ассистент. Отвечай на русском языке."
        })
        
        # Добавляем историю диалога (последние 10 сообщений)
        if user_id in user_conversations:
            history = user_conversations[user_id][-10:]
            messages.extend(history)
        
        # Добавляем текущее сообщение пользователя
        messages.append({
            "role": "user",
            "content": user_input
        })
        
        # Отправка запроса к OpenRouter API
        logger.info(f"Отправка запроса к OpenRouter для пользователя {user_id}")
        
        completion = client.chat.completions.create(
            model=OPENROUTER_MODEL,
            messages=messages,
            temperature=0.7,
            max_tokens=1000
        )
        
        # Получение ответа
        ai_response = completion.choices[0].message.content
        
        # Сохранение в историю
        if user_id not in user_conversations:
            user_conversations[user_id] = []
        
        user_conversations[user_id].append({
            "role": "user",
            "content": user_input
        })
        user_conversations[user_id].append({
            "role": "assistant",
            "content": ai_response
        })
        
        # Ограничиваем историю до 20 сообщений
        if len(user_conversations[user_id]) > 20:
            user_conversations[user_id] = user_conversations[user_id][-20:]
        
        # Отправка ответа пользователю
        await message.reply(ai_response)
        
        logger.info(f"Ответ отправлен пользователю {user_id}")
        
    except Exception as e:
        logger.error(f"Ошибка при обращении к OpenRouter: {e}")
        error_message = (
            "😔 Произошла ошибка при обращении к AI.\n"
            f"Детали: {str(e)[:100]}..."
        )
        await message.reply(error_message)

# Запуск бота
if __name__ == '__main__':
    logger.info(f"Запуск бота с моделью {OPENROUTER_MODEL}")
    logger.info("Бот запущен...")
    executor.start_polling(dp, skip_updates=True)
