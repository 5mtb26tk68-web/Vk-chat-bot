from vkbottle.bot import Message
from database import AstraDatabase
import time
import random

class EconomyHandlers:
    def __init__(self, db: AstraDatabase, config):
        self.db = db
        self.config = config

    async def cmd_shop(self, message: Message):
        """Команда: Показать магазин"""
        items = self.db.get_shop_items()
        
        if not items:
            await message.answer("🛒 Магазин пуст!")
            return

        text = "🛒 **Магазин Astra**\n━━━━━━━━━━━━━━━━━━━━━\n\n"
        
        for item in items:
            item_id, name, description, price, effect_type, effect_value = item
            text += f"**{name}** - 💰 {price} монет\n"
            text += f"   {description}\n\n"
        
        text += "━━━━━━━━━━━━━━━━━━━━━\n"
        text += "💡 Используйте: /купить [название предмета]"
        
        await message.answer(text)

    async def cmd_buy(self, message: Message, args: list):
        """Команда: Купить предмет"""
        if not args:
            await message.answer("💡 Использование: /купить [название предмета]")
            return

        item_name = " ".join(args)
        items = self.db.get_shop_items()
        
        # Поиск предмета
        target_item = None
        for item in items:
            if item_name.lower() in item[1].lower():
                target_item = item
                break
        
        if not target_item:
            await message.answer(f"❌ Предмет '{item_name}' не найден в магазине!")
            return

        item_id, name, description, price, effect_type, effect_value = target_item
        
        # Проверка баланса
        user = self.db.get_user(message.from_id)
        if not user or user[3] < price:
            await message.answer(f"❌ Недостаточно монет! Нужно: 💰 {price}, у вас: 💰 {user[3] if user else 0}")
            return

        # Покупка
        if self.db.remove_credits(message.from_id, price):
            self.db.add_item_to_inventory(message.from_id, name)
            await message.answer(
                f"✅ Вы купили '{name}' за 💰 {price} монет!\n"
                f"🎒 Предмет добавлен в инвентарь."
            )
        else:
            await message.answer("❌ Ошибка при покупке!")

    async def cmd_work(self, message: Message):
        """Команда: Работа (получить монеты)"""
        user = self.db.get_user(message.from_id)
        if not user:
            await message.answer("❌ Ваш профиль не найден!")
            return

        current_time = int(time.time())
        last_work = user[14]
        
        # Кулдаун 1 час
        if current_time - last_work < 3600:
            remaining = 3600 - (current_time - last_work)
            minutes = remaining // 60
            await message.answer(f"⏰ Вы уже работали! Следующая работа через {minutes} минут.")
            return

        # Проверка энергии
        if user[8] < 20:
            await message.answer("⚡ Недостаточно энергии! Отдохните или используйте энергетик.")
            return

        # Расчет награды
        reward = random.randint(self.config.WORK_MIN_REWARD, self.config.WORK_MAX_REWARD)
        reward = int(reward * (user[4] * 0.1 + 1))  # Бонус за уровень
        
        self.db.add_credits(message.from_id, reward)
        self.db.update_user_stat(message.from_id, "energy", "-20")
        self.db.update_user_stat(message.from_id, "last_work", current_time)
        
        work_messages = [
            "💼 Вы поработали менеджером",
            "🔧 Вы починили сервер",
            "📝 Вы написали отчет",
            "🎨 Вы создали дизайн",
            "📊 Вы проанализировали данные"
        ]
        
        await message.answer(
            f"{random.choice(work_messages)}!\n"
            f"💰 Заработано: {reward} Astra Coins\n"
            f"⚡ Энергия: -20"
        )

    async def cmd_balance(self, message: Message):
        """Команда: Показать баланс"""
        user = self.db.get_user(message.from_id)
        if not user:
            await message.answer("❌ Ваш профиль не найден!")
            return

        await message.answer(
            f"💰 **Ваш баланс:**\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"💎 Astra Coins: {user[3]}\n"
            f"📈 Уровень: {user[4]}\n"
            f"━━━━━━━━━━━━━━━━━━━━━"
        )
