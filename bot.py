import asyncio
import aiohttp
from aiogram import Bot, Dispatcher, types, BaseMiddleware, F, Router
from aiogram.filters import Command
import os
from dotenv import load_dotenv
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.enums import ChatMemberStatus
import logging

logging.basicConfig(level=logging.INFO)

# Инициализация хранилища состояний
storage = MemoryStorage()
dp = Dispatcher(storage=storage)
router = Router()
dp.include_router(router)


load_dotenv()
BOT_TOKEN = "8235585917:AAGBWZjYjDvGxxG63xaD-jNZzYQWEZC7tcc"
CHANNEL_ID = -1003731993094  # ID вашего канала
CHANNEL_IDEAS_ID = -1001234567890  # ID второго канала с идеями
YES_AI_KEY = "yes-c2cba579fc56cad5a2b65534b975d5cadb0d70cdc8a9d04122a3ce01daa0"
API_URL = "https://api.yesai.su/v2/google/nanobanana/generations"

# Инициализация бота
bot = Bot(token=BOT_TOKEN)

class UserBalance:
    def __init__(self):
        self.balances = {}

    async def update_balance(self, user_id, amount):
        if user_id in self.balances:
            self.balances[user_id] += amount
        else:
            self.balances[user_id] = amount

    async def get_balance(self, user_id):
        return self.balances.get(user_id, 0)

user_balance = UserBalance()

# Создание клавиатур
subscribe_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="Подписаться", url="https://t.me/imgremix")],
        [InlineKeyboardButton(text="Проверить", callback_data="check_subscription")]
    ]
)

main_menu_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="Генерация изображений", callback_data="generate_images")],
        [InlineKeyboardButton(text="Баланс и подписки", callback_data="balance_subscriptions")],
        [InlineKeyboardButton(text="Идеи для генерации", url="https://t.me/ваш_канал_с_идеи")]
    ]
)

subscriptions_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="1 генерация (25₽)", url="https://yookassa.ru/my/i/absfuX37r9kT/l")],
        [InlineKeyboardButton(text="5 генераций (109₽)", url="https://yookassa.ru/my/i/ссылка2")],
        [InlineKeyboardButton(text="10 генераций (199₽)", url="https://yookassa.ru/my/i/ссылка3")],
        [InlineKeyboardButton(text="50 генераций (799₽)", url="https://yookassa.ru/my/i/ссылка4")],
        [InlineKeyboardButton(text="Безлимит 1 месяц (1499₽)", url="https://yookassa.ru/my/i/ссылка5")],
        [InlineKeyboardButton(text="Безлимит 3 месяца (3999₽)", url="https://yookassa.ru/my/i/ссылка6")],
        [InlineKeyboardButton(text="Назад", callback_data="back_to_menu")]
    ]
)

# Обработчик команды /start
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        "Привет! Добро пожаловать в нашего бота! 👋\n"
        "Для доступа к функционалу нужно подписаться на канал:",
        reply_markup=subscribe_keyboard
    )
# Добавляем проверку подписки
async def check_subscription(callback_query: types.CallbackQuery):
    try:
        # Получаем информацию о членстве пользователя в канале
        chat_member = await bot.get_chat_member(CHANNEL_ID, callback_query.from_user.id)
        
        # Исправляем проверку статуса
        if chat_member.status in [
            ChatMemberStatus.MEMBER,
            ChatMemberStatus.CREATOR,
            ChatMemberStatus.ADMINISTRATOR
        ]:
            # Если пользователь подписан - показываем главное меню
            await callback_query.message.edit_text(
                "Добро пожаловать! Выберите действие:",
                reply_markup=main_menu_keyboard
            )
        else:
            # Если не подписан - отправляем сообщение с просьбой подписаться
            await callback_query.message.edit_text(
                "Для доступа к функционалу бота, пожалуйста, подпишитесь на канал:\n"
                "Нажмите кнопку 'Подписаться' ниже",
                reply_markup=subscribe_keyboard
            )
            
    except Exception as e:
        await callback_query.message.answer("Произошла ошибка при проверке подписки")
        logging.error(f"Ошибка при проверке подписки: {e}")

# Обработчик callback-запросов
@dp.callback_query(lambda c: True)
async def process_callback(callback_query: types.CallbackQuery):
    await callback_query.answer()
    
    if callback_query.data == "check_subscription":
        await check_subscription(callback_query)
    elif callback_query.data == "generate_images":
        balance = await user_balance.get_balance(callback_query.from_user.id)
        if balance > 0:
            await callback_query.message.answer(
                "Для генерации изображения отправьте:\n"
                "1. Фото (до 4 МБ)\n"
                "2. Промт (описание того, что хотите получить)"
            )
        else:
            await callback_query.message.answer("На балансе недостаточно генераций. Пополните баланс.")
    
    elif callback_query.data == "balance_subscriptions":
        balance = await user_balance.get_balance(callback_query.from_user.id)
        await callback_query.message.answer(
            f"Ваш баланс: {balance} генераций\n\n"
            "Выберите подписку:",
            reply_markup=subscriptions_keyboard
        )
    
    # Обработка оплаты
    elif callback_query.data.startswith("payment_"):
        payment_type = callback_query.data.split('_')[1]
        amount = 0
        
        if payment_type == "1":
            amount = 1
        elif payment_type == "5":
            amount = 5
        elif payment_type == "10":
            amount = 10
        elif payment_type == "50":
            amount = 50
        elif payment_type == "unlimited_1m":
            amount = 9999
        elif payment_type == "unlimited_3m":
            amount = 9999
            
        await user_balance.update_balance(callback_query.from_user.id, amount)
        await callback_query.message.answer(
            f"Баланс пополнен на {amount} генераций!\n"
            f"Текущий баланс: {await user_balance.get_balance(callback_query.from_user.id)}"
        )

    elif callback_query.data == "back_to_menu":  # Добавляем обработку кнопки назад
        await callback_query.message.edit_text(
            "Добро пожаловать! Выберите действие:",
            reply_markup=main_menu_keyboard
        )
@dp.message(Command("check_payment"))
async def check_payment(message: Message):
    try:
        payment_id = message.text.split()[1]  # Получаем ID из сообщения
        payment = Payment.find(payment_id)
        
        if payment.status == 'succeeded':
            # Логика обновления баланса как выше
            await user_balance.update_balance(message.from_user.id, generations)
            await message.answer("Баланс успешно обновлен!")
        else:
            await message.answer("Платеж еще не обработан или отклонен")
    except Exception as e:
        await message.answer("Ошибка при проверке платежа")

@router.message(F.photo)
async def handle_photo(message: types.Message, state: FSMContext):
    # Проверяем баланс перед обработкой
    balance = await user_balance.get_balance(message.from_user.id)
    if balance <= 0:
        await message.answer("На балансе недостаточно генераций. Пополните баланс.")
        return
    
    # Сохраняем фото в состоянии
    await state.update_data(photo_message=message)
    await message.answer("Теперь отправьте промт для генерации")


@router.message(F.text)
async def handle_prompt(message: types.Message, state: FSMContext):
    try:
        data = await state.get_data()
        
        # Проверяем наличие фото
        if 'photo_message' not in data:
            await message.answer("Сначала отправьте фото для генерации!")
            return
        
        photo_message = data['photo_message']
        prompt_message = message.text
        
        # Загружаем фото
        photo_id = photo_message.photo[-1].file_id
        photo = await bot.get_file(photo_id)
        photo_path = await bot.download_file(photo.file_path)
        
        # Читаем содержимое файла
        with open(photo_path, 'rb') as f:
            image_data = f.read()
        
        # Отправляем запрос на генерацию
        async with aiohttp.ClientSession() as session:
            headers = {
                'Authorization': f'Bearer {YES_AI_KEY}',
                'Content-Type': 'multipart/form-data'
            }
            
            files = {
                'image': image_data,
                'prompt': prompt_message
            }
            
            async with session.post(API_URL, headers=headers, data=files) as response:
                if response.status == 200:
                    data = await response.json()
                    generated_image_url = data.get('result')
                    
                    if generated_image_url:
                        # Уменьшаем баланс
                        await user_balance.update_balance(message.from_user.id, -1)
                        
                        await message.answer("Генерация завершена! 🎯")
                        await bot.send_photo(
                            chat_id=message.chat.id,
                            photo=generated_image_url
                        )
                        
                        # Показываем оставшийся баланс
                        balance = await user_balance.get_balance(message.from_user.id)
                        await message.answer(f"Оставшийся баланс: {balance} генераций")
                    else:
                        await message.answer("Ошибка при получении результата генерации.")
                else:
                    await message.answer(f"Ошибка при генерации: {response.status}")
        
        # Очищаем состояние
        await state.finish()
        
    except Exception as e:
        await message.answer(f"Произошла ошибка: {str(e)}")
        await state.finish()
    finally:
        # Удаляем временный файл
        if os.path.exists(photo_path):
            os.remove(photo_path)

async def error_handler(update: types.Update, error: Exception):
    logging.error(f"Произошла ошибка: {error}")
    if update.message:
        await update.message.answer("Произошла ошибка на сервере. Попробуйте позже.")
    elif update.callback_query:
        await update.callback_query.answer("Произошла ошибка на сервере. Попробуйте позже.")

dp.errors.handlers.append(error_handler)
# Основной асинхронный запуск
async def main():
    try:
        # Проверяем корректность токена
        me = await bot.get_me()
        print(f"Бот запущен: {me.username}")
        
        
        # Запускаем поллинг
        await dp.start_polling(bot)
    except Exception as e:
        logging.error(f"Критическая ошибка: {e}")
    finally:
        # Закрываем сессию
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())