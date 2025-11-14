#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Телеграм-бот "Создатель ботов".
Интерактивно спрашивает параметры и возвращает .py файл с шаблоном
под выбранную библиотеку (python-telegram-bot или aiogram).
"""

import io
import logging
from telegram import Update, __version__ as ptb_version
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# Состояния для ConversationHandler
CHOOSE_LIB, BOT_NAME, FEATURES, EXTRA, CONFIRM = range(5)

INTRO = (
    "Привет! Я помогу сгенерировать шаблон твоего телеграм-бота.\n\n"
    "Шаги:\n"
    "1) Выбери библиотеку (python-telegram-bot / aiogram).\n"
    "2) Введи имя бота (оно станет именем файла и класса).\n"
    "3) Опиши, какие базовые функции нужны (echo, commands, buttons и т.д.).\n"
    "4) Получи готовый .py файл.\n\n"
    "Начнём! Отправь /create"
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(INTRO)


async def create(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "Выбери библиотеку для шаблона:\n"
        "1 — python-telegram-bot (рекомендуется, современный)\n"
        "2 — aiogram\n\n"
        "Отправь '1' или '2'."
    )
    await update.message.reply_text(text)
    return CHOOSE_LIB


async def choose_lib(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = update.message.text.strip()
    if txt == "1":
        context.user_data["lib"] = "ptb"
        await update.message.reply_text("Выбрана python-telegram-bot.\nКак назвать бота? (пример: MyCoolBot)")
        return BOT_NAME
    elif txt == "2":
        context.user_data["lib"] = "aiogram"
        await update.message.reply_text("Выбран aiogram.\nКак назвать бота? (пример: MyCoolBot)")
        return BOT_NAME
    else:
        await update.message.reply_text("Пожалуйста, пришли '1' или '2'.")
        return CHOOSE_LIB


async def bot_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = update.message.text.strip()
    if not name.isidentifier():
        await update.message.reply_text(
            "Имя должно быть допустичным идентификатором Python (буквы/цифры/_) без пробелов. Попробуй ещё."
        )
        return BOT_NAME
    context.user_data["bot_name"] = name
    await update.message.reply_text(
        "Опиши, какие базовые функции ты хочешь (коротко):\n"
        "- echo (повторяет сообщения)\n"
        "- /start и /help\n"
        "- keyboard (кнопки)\n"
        "- commands (несколько команд)\n\n"
        "Пример: echo, start, keyboard"
    )
    return FEATURES


async def features(update: Update, context: ContextTypes.DEFAULT_TYPE):
    feats = update.message.text.strip().lower()
    context.user_data["features"] = [f.strip() for f in feats.split(",") if f.strip()]
    await update.message.reply_text(
        "Дополнительно (опционально): хочешь ли подключить логи/файлы/ответы через OpenAI? "
        "Напиши кратко (или 'нет')."
    )
    return EXTRA


async def extra(update: Update, context: ContextTypes.DEFAULT_TYPE):
    extra = update.message.text.strip()
    context.user_data["extra"] = extra
    # Показать краткое резюме и спросить подтвердить
    lib = "python-telegram-bot" if context.user_data["lib"] == "ptb" else "aiogram"
    name = context.user_data["bot_name"]
    feats = ", ".join(context.user_data["features"]) or "ничего"
    summary = f"Сводка:\nБиблиотека: {lib}\nИмя: {name}\nФункции: {feats}\nДополнительно: {extra}\n\nОтправь 'да' чтобы получить файл, или 'отмена'."
    await update.message.reply_text(summary)
    return CONFIRM


async def confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = update.message.text.strip().lower()
    if txt not in ("да", "yes", "y"):
        await update.message.reply_text("Отменено. Если хочешь начать заново — отправь /create.")
        return ConversationHandler.END

    # Генерируем код
    lib = context.user_data["lib"]
    name = context.user_data["bot_name"]
    features = context.user_data["features"]
    extra = context.user_data.get("extra", "")

    if lib == "ptb":
        code = generate_ptb_template(name, features, extra)
    else:
        code = generate_aiogram_template(name, features, extra)

    filename = f"{name}_template.py"
    bio = io.BytesIO(code.encode("utf-8"))
    bio.name = filename
    bio.seek(0)

    await update.message.reply_document(document=bio, filename=filename, caption="Вот твой шаблон. Замени PLACEHOLDER_TOKEN на токен бота и запусти.")
    await update.message.reply_text(
        "Файл отправлен. Если хочешь ещё шаблон — /create. Чтобы выйти — /cancel."
    )
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Операция отменена. Если нужно — /create")
    return ConversationHandler.END


def generate_ptb_template(name: str, features: list, extra: str) -> str:
    """Вернёт строку с кодом шаблона для python-telegram-bot v20+."""
    # Блоки функций в зависимости от features
    handlers = []
    imports_extra = ""
    commands_list = []

    if "start" in features or "help" in features or "commands" in features:
        commands_list.append("/start — приветствие")
        handlers.append(
            '''async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Привет! Я бот на python-telegram-bot.")'''
        )

    if "echo" in features:
        handlers.append(
            '''async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    await update.message.reply_text(f"Echo: {text}")'''
        )

    if "keyboard" in features or "buttons" in features:
        imports_extra += "from telegram import ReplyKeyboardMarkup\n"
        handlers.append(
            '''async def keyboard_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    kb = ReplyKeyboardMarkup([["/start", "Echo"]], resize_keyboard=True)
    await update.message.reply_text("Клавиатура:", reply_markup=kb)'''
        )

    # Compose file
    code = f'''#!/usr/bin/env python3
# generated template — python-telegram-bot v20+
# Замените PLACEHOLDER_TOKEN на токен вашего бота

import logging
import asyncio
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
{imports_extra}

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

{"\\n\\n".join(handlers) if handlers else "async def noop(update: Update, context: ContextTypes.DEFAULT_TYPE):\\n    pass"}

async def main():
    app = ApplicationBuilder().token("PLACEHOLDER_TOKEN").build()

    # handlers
'''
    # attach handlers
    if any("start(" in h for h in handlers):
        code += '    app.add_handler(CommandHandler("start", start))\\n'
    if any("echo(" in h for h in handlers):
        code += "    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, echo))\\n"
    if any("keyboard_handler" in h for h in handlers):
        code += '    app.add_handler(CommandHandler("keyboard", keyboard_handler))\\n'

    code += '''
    print("Bot started (press Ctrl+C to stop)")
    await app.run_polling()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Stopping")
'''
    return code


def generate_aiogram_template(name: str, features: list, extra: str) -> str:
    """Вернёт строку с кодом шаблона для aiogram."""
    handlers = []
    imports_extra = ""

    if "start" in features or "help" in features:
        handlers.append(
            '''@dp.message_handler(commands=["start"])
async def cmd_start(message: types.Message):
    await message.answer("Привет! Я бот на aiogram.")'''
        )

    if "echo" in features:
        handlers.append(
            '''@dp.message_handler(lambda message: True)
async def echo(message: types.Message):
    await message.answer(f"Echo: {message.text}")'''
        )

    if "keyboard" in features:
        imports_extra += "from aiogram.types import ReplyKeyboardMarkup\n"
        handlers.append(
            '''@dp.message_handler(commands=["keyboard"])
async def keyboard_handler(message: types.Message):
    kb = ReplyKeyboardMarkup(resize_keyboard=True).add("/start").add("Echo")
    await message.answer("Клавиатура:", reply_markup=kb)'''
        )

    code = f'''#!/usr/bin/env python3
# generated template — aiogram
# Замените PLACEHOLDER_TOKEN на токен вашего бота

import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.utils import executor
{imports_extra}

bot = Bot(token="PLACEHOLDER_TOKEN")
dp = Dispatcher(bot)

{"\\n\\n".join(handlers) if handlers else "async def noop():\\n    pass"}

if __name__ == "__main__":
    try:
        print("Bot (aiogram) started")
        executor.start_polling(dp, skip_updates=True)
    except KeyboardInterrupt:
        print("Stopping")'''
    return code


def main_app(token: str):
    app = ApplicationBuilder().token(token).build()

    conv = ConversationHandler(
        entry_points=[CommandHandler("create", create)],
        states={
            CHOOSE_LIB: [MessageHandler(filters.TEXT & ~filters.COMMAND, choose_lib)],
            BOT_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, bot_name)],
            FEATURES: [MessageHandler(filters.TEXT & ~filters.COMMAND, features)],
            EXTRA: [MessageHandler(filters.TEXT & ~filters.COMMAND, extra)],
            CONFIRM: [MessageHandler(filters.TEXT & ~filters.COMMAND, confirm)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        name="bot_creator_conv",
        persistent=False,
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(conv)
    app.add_handler(CommandHandler("cancel", cancel))

    return app


if __name__ == "__main__":
    import os
    token = os.environ.get("8238997125:AAFlFHooGAYPGRZ3TIv4M9FoKFVtHG1pkYE") or "8238997125:AAFlFHooGAYPGRZ3TIv4M9FoKFVtHG1pkYE"
    app = main_app(token)
    print(f"python-telegram-bot version: {ptb_version}")
    app.run_polling()