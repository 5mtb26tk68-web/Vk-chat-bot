import asyncio
from vkbottle import Bot, API
from vkbottle.bot import Message, MessageEvent
from database import AstraDatabase
from handlers.admin_commands import AdminHandlers
from handlers.user_commands import UserHandlers
from handlers.economy import EconomyHandlers
import config

# Инициализация бота и базы данных
bot = Bot(token=config.GROUP_TOKEN)
db = AstraDatabase()

# Инициализация обработчиков
admin_handlers = AdminHandlers(db, config)
user_handlers = UserHandlers(db, config)
economy_handlers = EconomyHandlers(db, config)

@bot.on.message()
async def message_handler(message: Message):
    """Обработчик всех сообщений"""
    
    # Проверка на тюрьму
    user = db.get_user(message.from_id)
    if user and user[10] == 1:  # is_jailed
        import time
        if user[11] > int(time.time()):  # jail_time
            return  # Пользователь в тюрьме, игнорируем сообщения
        else:
            db.release_user(message.from_id)
    
    # Регистрация нового пользователя
    if not user:
        user_info = await bot.api.users.get(user_ids=message.from_id)
        if user_info:
            db.add_user(
                message.from_id,
                user_info[0].first_name,
                user_info[0].last_name
            )
    
    # Начисление опыта за сообщение
    level_up = db.add_exp(message.from_id, config.EXP_PER_MESSAGE)
    if level_up:
        user = db.get_user(message.from_id)
        db.add_credits(message.from_id, config.CREDITS_PER_LEVEL)
        await message.answer(
            f"🎉 Поздравляем! Вы достигли {user[4]} уровня!\n"
            f"💰 Награда: +{config.CREDITS_PER_LEVEL} Astra Coins"
        )
    
    # Обработка команд
    text = message.text.lower()
    
    if text.startswith(config.PREFIX):
        command = text.split()[0][len(config.PREFIX):]
        args = text.split()[1:] if len(text.split()) > 1 else []
        
        # Команды админов
        if command in ["купать", "bathe", "clean"]:
            await admin_handlers.cmd_bathe(message, args)
        elif command in ["кормить", "feed"]:
            await admin_handlers.cmd_feed(message, args)
        elif command in ["выдать", "give"]:
            await admin_handlers.cmd_give(message, args)
        elif command in ["забрать", "take"]:
            await admin_handlers.cmd_take(message, args)
        elif command in ["тюрьма", "jail"]:
            await admin_handlers.cmd_jail(message, args)
        elif command in ["освободить", "free"]:
            await admin_handlers.cmd_free(message, args)
        elif command in ["предупреждение", "warn"]:
            await admin_handlers.cmd_warn(message, args)
        elif command in ["снятьпред", "unwarn"]:
            await admin_handlers.cmd_unwarn(message, args)
        elif command in ["назначитьадмина", "makeadmin"]:
            await admin_handlers.cmd_make_admin(message, args)
        elif command in ["снятьадмина", "removeadmin"]:
            await admin_handlers.cmd_remove_admin(message, args)
        
        # Команды участников
        elif command in ["профиль", "profile", "статус"]:
            await user_handlers.cmd_profile(message)
        elif command in ["инвентарь", "inventory", "инв"]:
            await user_handlers.cmd_inventory(message)
        elif command in ["использовать", "use"]:
            await user_handlers.cmd_use_item(message, args)
        elif command in ["топ", "top", "рейтинг"]:
            await user_handlers.cmd_top(message)
        
        # Экономика
        elif command in ["магазин", "shop", "маркет"]:
            await economy_handlers.cmd_shop(message)
        elif command in ["купить", "buy"]:
            await economy_handlers.cmd_buy(message, args)
        elif command in ["работа", "work"]:
            await economy_handlers.cmd_work(message)
        elif command in ["баланс", "balance", "монеты"]:
            await economy_handlers.cmd_balance(message)

if __name__ == "__main__":
    print("🚀 Astra • Чат менеджер запущен!")
    print("📡 Система онлайн. Ожидание команд...")
    bot.run_polling()
