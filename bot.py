import asyncio
import logging
import os
from typing import Dict, Any

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    Message,
    CallbackQuery
)

# ------------------------------------------------------------------
# CONFIGURATION & LOGGING
# ------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - [%(levelname)s] - %(name)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Токен необходимо получить у @BotFather в Telegram
BOT_TOKEN = os.getenv("BOT_TOKEN", "ВАШ_ТОКЕН_СЮДА")

if BOT_TOKEN == "8919893392:AAGGIh9pI9HoBgALYMrAlQMMoq5USfU0Am4":
    logger.warning("Внимание: Вы используете дефолтный токен. Замените его на настоящий!")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
router = Router()

# ------------------------------------------------------------------
# STATES (FSM)
# ------------------------------------------------------------------
class MedicalForm(StatesGroup):
    waiting_for_symptoms = State()
    waiting_for_duration = State()
    waiting_for_age = State()

# ------------------------------------------------------------------
# KEYBOARDS (Интерфейс)
# ------------------------------------------------------------------
def get_main_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🚨 Первая помощь"), KeyboardButton(text="📋 Симптом-чекер")],
            [KeyboardButton(text="📞 Важные контакты"), KeyboardButton(text="ℹ️ О боте")]
        ],
        resize_keyboard=True,
        input_field_placeholder="Выберите действие..."
    )

def get_emergency_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🩸 Сильное кровотечение", callback_query_data="aid_bleeding")],
            [InlineKeyboardButton(text="🫁 Ожоги", callback_query_data="aid_burns")],
            [InlineKeyboardButton(text="🧠 Потеря сознания", callback_query_data="aid_unconscious")],
            [InlineKeyboardButton(text="❌ Назад в меню", callback_query_data="to_main")]
        ]
    )

def get_cancel_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Отменить опрос")]],
        resize_keyboard=True
    )

# ------------------------------------------------------------------
# COMMAND HANDLERS
# ------------------------------------------------------------------
@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    welcome_text = (
        f"Приветствую, {message.from_user.full_name}! 👋\n\n"
        "Я — ваш цифровой медицинский помощник. 🩺\n"
        "Я могу помочь определить серьезность симптомов или подсказать правила первой помощи.\n\n"
        "⚠️ **Важно:** Я всего лишь бот. Если у вас экстренная ситуация, немедленно звоните в скорую (112)!"
    )
    await message.answer(welcome_text, reply_markup=get_main_keyboard(), parse_mode="Markdown")

@router.message(Command("help"))
@router.message(F.text == "ℹ️ О боте")
async def cmd_help(message: Message):
    help_text = (
        "🤖 **Медицинский ассистент v1.0**\n\n"
        "• Данный бот создан для информационной поддержки.\n"
        "• Он **не заменяет** профессионального врача и не ставит диагнозы.\n\n"
        "Используйте нижнее меню для навигации."
    )
    await message.answer(help_text, parse_mode="Markdown")

@router.message(F.text == "📞 Важные контакты")
async def cmd_contacts(message: Message):
    contacts = (
        "📞 **Экстренные службы:**\n"
        "• **112** — Единый номер экстренных служб\n"
        "• **103** — Скорая медицинская помощь\n\n"
        "🩺 Если вам нужна плановая консультация, пожалуйста, обратитесь в вашу поликлинику по месту жительства."
    )
    await message.answer(contacts, parse_mode="Markdown")

# ------------------------------------------------------------------
# FIRST AID LOGIC (Первая помощь)
# ------------------------------------------------------------------
@router.message(F.text == "🚨 Первая помощь")
async def process_emergency(message: Message):
    await message.answer(
        "Выберите категорию для получения краткой инструкции по первой помощи:",
        reply_markup=get_emergency_keyboard()
    )

@router.callback_query(F.data.startswith("aid_"))
async def process_aid_callback(callback: CallbackQuery):
    action = callback.data.split("_")[1]
    
    instructions = {
        "bleeding": (
            "🩸 **Первая помощь при кровотечении:**\n\n"
            "1. **Безопасность:** Убедитесь, что вам ничего не угрожает (наденьте перчатки, если есть).\n"
            "2. **Прямое давление:** Зажмите рану стерильной салфеткой или чистой тканью.\n"
            "3. **Приподнимание:** Если рана на конечности, поднимите её выше уровня сердца.\n"
            "4. **Давящая повязка:** Наложите тугую повязку. Если кровь просачивается, не снимайте её, наложите вторую сверху.\n"
            "⚠️ *Жгут накладывается только при артериальном кровотечении (пульсирующая алая струя) выше раны!*"
        ),
        "burns": (
            "🫁 **Первая помощь при ожогах:**\n\n"
            "1. **Охлаждение:** Немедленно подставьте место ожога под прохладную (не ледяную!) проточную воду на 15–20 минут.\n"
            "2. **Защита:** Аккуратно прикройте ожог стерильным бинтом или чистой влажной тканью.\n"
            "3. **Запрещено:**\n"
            "   ❌ Не мажьте ожог маслом, кремами, мазями или сметаной.\n"
            "   ❌ Не прокалывайте пузыри."
        ),
        "unconscious": (
            "🧠 **Если человек без сознания:**\n\n"
            "1. **Проверьте пульс и дыхание:** Послушайте дыхание у рта, посмотрите на движения грудной клетки.\n"
            "2. **Если дышит:** Аккуратно поверните человека на бок (устойчивое боковое положение), чтобы не запал язык.\n"
            "3. **Если НЕ дышит:** Немедленно вызывайте 112 и начинайте сердечно-легочную реанимацию (30 нажатий на грудину — 2 вдоха).\n"
            "4. Не оставляйте человека одного до приезда скорой."
        )
    }
    
    text = instructions.get(action, "Инструкция не найдена.")
    # Обновляем сообщение, добавляя кнопку возврата
    await callback.message.edit_text(
        text=text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад к категориям", callback_query_data="back_to_aid")]]
        )
    )
    await callback.answer()

@router.callback_query(F.data == "back_to_aid")
async def back_to_aid(callback: CallbackQuery):
    await callback.message.edit_text(
        "Выберите категорию для получения краткой инструкции по первой помощи:",
        reply_markup=get_emergency_keyboard()
    )
    await callback.answer()

@router.callback_query(F.data == "to_main")
async def inline_to_main(callback: CallbackQuery):
    await callback.message.delete()
    await callback.message.answer("Вы вернулись в главное меню.", reply_markup=get_main_keyboard())
    await callback.answer()

# ------------------------------------------------------------------
# SYMPTOM CHECKER (Опросник / Триаж)
# ------------------------------------------------------------------
@router.message(F.text == "📋 Симптом-чекер")
async def start_checker(message: Message, state: FSMContext):
    await state.set_state(MedicalForm.waiting_for_symptoms)
    await message.answer(
        "Опишите ваши симптомы (например: 'болит голова и тошнит' или 'высокая температура'):",
        reply_markup=get_cancel_keyboard()
    )

@router.message(F.text == "❌ Отменить опрос")
async def cancel_fsm(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Опрос отменен. Вы вернулись в главное меню.", reply_markup=get_main_keyboard())

@router.message(MedicalForm.waiting_for_symptoms)
async def process_symptoms(message: Message, state: FSMContext):
    if len(message.text) < 4:
        await message.answer("Пожалуйста, опишите симптомы подробнее.")
        return
        
    await state.update_data(symptoms=message.text)
    await state.set_state(MedicalForm.waiting_for_duration)
    await message.answer("Как давно у вас появились эти симптомы? (например: '2 дня', 'с сегодняшнего утра')")

@router.message(MedicalForm.waiting_for_duration)
async def process_duration(message: Message, state: FSMContext):
    await state.update_data(duration=message.text)
    await state.set_state(MedicalForm.waiting_for_age)
    await message.answer("Укажите возраст пациента (полных лет):")

@router.message(MedicalForm.waiting_for_age)
async def process_age(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Пожалуйста, введите число (возраст).")
        return
        
    await state.update_data(age=int(message.text))
    user_data = await state.get_data()
    await state.clear()
    
    # Логика анализа (Триаж)
    symptoms_lower = user_data['symptoms'].lower()
    
    # Базовые маркеры опасности (Ред-флаги)
    red_flags = ["острая боль", "грудь", "задыхаюсь", "не могу дышать", "кровь", "сознание", "парализовало"]
    is_emergency = any(flag in symptoms_lower for flag in red_flags)
    
    summary = (
        "📊 **Результаты первичного сбора информации:**\n\n"
        f"• **Возраст:** {user_data['age']}\n"
        f"• **Длительность:** {user_data['duration']}\n"
        f"• **Симптомы:** {user_data['symptoms']}\n\n"
        "---"
    )
    
    if is_emergency:
        summary += (
            "\n🚨 **ВНИМАНИЕ!** Обнаружены симптомы, которые могут требовать неотложной помощи.\n"
            "Рекомендуется немедленно обратиться в службу скорой помощи (**103** или **112**)."
        )
    else:
        summary += (
            "\n📋 **Рекомендация:** Данные симптомы не выглядят критическими на первый взгляд, "
            "однако мы рекомендуем записаться на плановый прием к терапевту или профильному специалисту в ближайшее время."
        )
        
    await message.answer(summary, reply_markup=get_main_keyboard(), parse_mode="Markdown")

# ------------------------------------------------------------------
# MAIN RUNNER
# ------------------------------------------------------------------
async def main():
    dp.include_router(router)
    logger.info("Бот запускается...")
    # Пропускаем накопившиеся сообщения во время оффлайна
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Бот остановлен.")
  
