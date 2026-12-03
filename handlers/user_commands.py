from vkbottle.bot import Message
from database import AstraDatabase
import json

class UserHandlers:
    def __init__(self, db: AstraDatabase, config):
        self.db = db
        self.config = config

    async def cmd_profile(self, message: Message):
        """Команда: Показать профиль"""
        user = self.db.get_user(message.from_id)
        if not user:
            await message.answer("❌ Ваш профиль не найден!")
            return

        user_id, first_name, last_name, credits, level, exp, mood, hygiene, energy, inventory, is_admin, is_jailed, jail_time, warnings, last_work = user
        
        exp_to_next = int(100 * (1.5 ** (level - 1)))
        
        status = "👑 Владелец" if user_id == self.config.OWNER_ID else "🛡️ Админ" if is_admin else "👤 Участник"
        jail_status = " 🔒 В тюрьме" if is_jailed else ""
        
        text = f"""
📊 **Профиль пользователя**
━━━━━━━━━━━━━━━━━━━━━
👤 Имя: {first_name} {last_name}
🎖️ Статус: {status}{jail_status}

📈 **Характеристики:**
├ 💎 Уровень: {level}
├ 📊 Опыт: {exp}/{exp_to_next}
├ 💰 Монеты: {credits}
├ 😊 Настроение: {mood}/100
├ 🛁 Гигиена: {hygiene}/100
├ ⚡ Энергия: {energy}/100
└ ⚠️ Предупреждения: {warnings}/3

🎒 Инвентарь: {len(json.loads(inventory))} предметов
━━━━━━━━━━━━━━━━━━━━━
"""
        await message.answer(text)

    async def cmd_inventory(self, message: Message):
        """Команда: Показать инвентарь"""
        user = self.db.get_user(message.from_id)
        if not user:
            await message.answer("❌ Ваш профиль не найден!")
            return

        inventory = json.loads(user[9]) if user[9] else []
        
        if not inventory:
            await message.answer("🎒 Ваш инвентарь пуст!")
            return

        items_text = "\n".join([f"• {item}" for item in inventory])
        await message.answer(
            f"🎒 **Ваш инвентарь:**\n\n{items_text}\n\n"
            f"💡 Используйте /использовать [предмет] для использования"
        )

    async def cmd_use_item(self, message: Message, args: list):
        """Команда: Использовать предмет"""
        if not args:
            await message.answer("💡 Использование: /использовать [предмет]")
            return

        item_name = " ".join(args)
        user = self.db.get_user(message.from_id)
        if not user:
            await message.answer("❌ Ваш профиль не найден!")
            return

        inventory = json.loads(user[9]) if user[9] else []
        
        if item_name not in inventory:
            await message.answer(f"❌ У вас нет предмета '{item_name}'!")
            return

        # Эффекты предметов
        effects = {
            "мыло 🧼": ("hygiene", 30),
            "бургер 🍔": ("mood", 20),
            "энергетик ⚡": ("energy", 50),
            "опыт 📚": ("exp", 100)
        }

        if item_name in effects:
            stat, value = effects[item_name]
            if stat == "exp":
                self.db.add_exp(message.from_id, value)
            else:
                self.db.update_user_stat(message.from_id, stat, f"+{value}")
            
            self.db.remove_item_from_inventory(message.from_id, item_name)
            await message.answer(
                f"✅ Вы использовали '{item_name}'!\n"
                f"📈 {stat.capitalize()}: +{value}"
            )
        else:
            await message.answer(f"❌ Предмет '{item_name}' нельзя использовать!")

    async def cmd_top(self, message: Message):
        """Команда: Показать топ пользователей"""
        top_users = self.db.get_top_users(10)
        
        if not top_users:
            await message.answer("📊 Список лидеров пуст!")
            return

        text = "🏆 **Топ-10 пользователей Astra**\n━━━━━━━━━━━━━━━━━━━━━\n"
        
        medals = ["🥇", "🥈", "🥉"] + ["🏅"] * 7
        
        for i, user in enumerate(top_users):
            user_id, first_name, last_name, level, credits = user
            medal = medals[i]
            text += f"{medal} {i+1}. [id{user_id}|{first_name} {last_name}] - Уровень {level} | 💰 {credits}\n"
        
        await message.answer(text)
