from vkbottle.bot import Message
from database import AstraDatabase
import config
import time

class AdminHandlers:
    def __init__(self, db: AstraDatabase, config):
        self.db = db
        self.config = config

    def is_admin(self, user_id: int) -> bool:
        """Проверка является ли пользователь админом"""
        if user_id == self.config.OWNER_ID:
            return True
        user = self.db.get_user(user_id)
        return user and user[10] == 1  # is_admin

    async def cmd_bathe(self, message: Message, args: list):
        """Команда: Искупать пользователя"""
        if not self.is_admin(message.from_id):
            await message.answer("❌ У вас нет прав администратора!")
            return

        if not args:
            await message.answer("🛁 Укажите пользователя: /купать @user")
            return

        # Получение ID пользователя из упоминания
        target_id = await self._get_user_id_from_args(message, args[0])
        if not target_id:
            await message.answer("❌ Пользователь не найден!")
            return

        self.db.update_user_stat(target_id, "hygiene", 100)
        self.db.update_user_stat(target_id, "mood", "+10")
        
        await message.answer(
            f"🛁 Пользователь [id{target_id}|искупан]!\n"
            f"✨ Гигиена: 100%\n"
            f"😊 Настроение: +10"
        )

    async def cmd_feed(self, message: Message, args: list):
        """Команда: Покормить пользователя"""
        if not self.is_admin(message.from_id):
            await message.answer("❌ У вас нет прав администратора!")
            return

        if len(args) < 2:
            await message.answer("🍔 Использование: /кормить @user [еда]")
            return

        target_id = await self._get_user_id_from_args(message, args[0])
        if not target_id:
            await message.answer("❌ Пользователь не найден!")
            return

        food = args[1].lower()
        
        food_effects = {
            "бургер": ("mood", 20, "🍔 Бургер"),
            "пицца": ("mood", 30, "🍕 Пицца"),
            "суп": ("energy", 25, "🍲 Суп"),
            "кофе": ("energy", 40, "☕ Кофе")
        }

        if food in food_effects:
            stat, value, name = food_effects[food]
            self.db.update_user_stat(target_id, stat, f"+{value}")
            await message.answer(
                f"{name} выдан пользователю [id{target_id}|пользователь]!\n"
                f"📈 {stat.capitalize()}: +{value}"
            )
        else:
            await message.answer(f"❌ Еда '{food}' не найдена в меню!")

    async def cmd_give(self, message: Message, args: list):
        """Команда: Выдать предмет/валюту"""
        if not self.is_admin(message.from_id):
            await message.answer("❌ У вас нет прав администратора!")
            return

        if len(args) < 3:
            await message.answer("🎁 Использование: /выдать @user [предмет/монеты] [кол-во]")
            return

        target_id = await self._get_user_id_from_args(message, args[0])
        if not target_id:
            await message.answer("❌ Пользователь не найден!")
            return

        item_type = args[1].lower()
        try:
            amount = int(args[2])
        except ValueError:
            await message.answer("❌ Количество должно быть числом!")
            return

        if item_type in ["монеты", "credits", "coins"]:
            self.db.add_credits(target_id, amount)
            await message.answer(
                f"💰 Пользователю [id{target_id}|пользователь] выдано {amount} Astra Coins!"
            )
        else:
            item_name = " ".join(args[1:])
            self.db.add_item_to_inventory(target_id, item_name)
            await message.answer(
                f"🎁 Пользователю [id{target_id}|пользователь] выдан предмет: {item_name}!"
            )

    async def cmd_take(self, message: Message, args: list):
        """Команда: Забрать предмет/валюту"""
        if not self.is_admin(message.from_id):
            await message.answer("❌ У вас нет прав администратора!")
            return

        if len(args) < 3:
            await message.answer("🚫 Использование: /забрать @user [предмет/монеты] [кол-во]")
            return

        target_id = await self._get_user_id_from_args(message, args[0])
        if not target_id:
            await message.answer("❌ Пользователь не найден!")
            return

        item_type = args[1].lower()
        try:
            amount = int(args[2])
        except ValueError:
            await message.answer("❌ Количество должно быть числом!")
            return

        if item_type in ["монеты", "credits", "coins"]:
            if self.db.remove_credits(target_id, amount):
                await message.answer(
                    f"💸 У пользователя [id{target_id}|пользователь] изъято {amount} Astra Coins!"
                )
            else:
                await message.answer("❌ У пользователя недостаточно монет!")
        else:
            item_name = " ".join(args[1:])
            if self.db.remove_item_from_inventory(target_id, item_name):
                await message.answer(
                    f"🚫 У пользователя [id{target_id}|пользователь] изъят предмет: {item_name}!"
                )
            else:
                await message.answer("❌ У пользователя нет такого предмета!")

    async def cmd_jail(self, message: Message, args: list):
        """Команда: Посадить в тюрьму"""
        if not self.is_admin(message.from_id):
            await message.answer("❌ У вас нет прав администратора!")
            return

        if len(args) < 2:
            await message.answer("🔒 Использование: /тюрьма @user [время в минутах]")
            return

        target_id = await self._get_user_id_from_args(message, args[0])
        if not target_id:
            await message.answer("❌ Пользователь не найден!")
            return

        try:
            minutes = int(args[1])
        except ValueError:
            await message.answer("❌ Время должно быть числом!")
            return

        duration = minutes * 60
        self.db.jail_user(target_id, duration)
        self.db.add_punishment(target_id, message.from_id, "jail", "Посадка в тюрьму", duration)
        
        await message.answer(
            f"🔒 Пользователь [id{target_id}|пользователь] посажен в тюрьму на {minutes} минут!\n"
            f"⚠️ Он не сможет писать в чат."
        )

    async def cmd_free(self, message: Message, args: list):
        """Команда: Освободить из тюрьмы"""
        if not self.is_admin(message.from_id):
            await message.answer("❌ У вас нет прав администратора!")
            return

        if not args:
            await message.answer("🔓 Использование: /освободить @user")
            return

        target_id = await self._get_user_id_from_args(message, args[0])
        if not target_id:
            await message.answer("❌ Пользователь не найден!")
            return

        self.db.release_user(target_id)
        await message.answer(
            f"🔓 Пользователь [id{target_id}|пользователь] освобожден из тюрьмы!"
        )

    async def cmd_warn(self, message: Message, args: list):
        """Команда: Выдать предупреждение"""
        if not self.is_admin(message.from_id):
            await message.answer("❌ У вас нет прав администратора!")
            return

        if len(args) < 2:
            await message.answer("⚠️ Использование: /предупреждение @user [причина]")
            return

        target_id = await self._get_user_id_from_args(message, args[0])
        if not target_id:
            await message.answer("❌ Пользователь не найден!")
            return

        reason = " ".join(args[1:])
        self.db.update_user_stat(target_id, "warnings", "+1")
        self.db.add_punishment(target_id, message.from_id, "warn", reason)
        
        user = self.db.get_user(target_id)
        warns = user[13] if user else 0
        
        await message.answer(
            f"⚠️ Пользователю [id{target_id}|пользователь] выдано предупреждение!\n"
            f"📝 Причина: {reason}\n"
            f"🔢 Всего предупреждений: {warns}/3"
        )

        # Автоматическая тюрьма при 3 предупреждениях
        if warns >= 3:
            self.db.jail_user(target_id, 3600)  # 1 час
            self.db.update_user_stat(target_id, "warnings", 0)
            await message.answer(
                f"🔒 Пользователь [id{target_id}|пользователь] получил 3 предупреждения и посажен в тюрьму на 1 час!"
            )

    async def cmd_unwarn(self, message: Message, args: list):
        """Команда: Снять предупреждение"""
        if not self.is_admin(message.from_id):
            await message.answer("❌ У вас нет прав администратора!")
            return

        if not args:
            await message.answer("✅ Использование: /снятьпред @user")
            return

        target_id = await self._get_user_id_from_args(message, args[0])
        if not target_id:
            await message.answer("❌ Пользователь не найден!")
            return

        user = self.db.get_user(target_id)
        if user and user[13] > 0:
            self.db.update_user_stat(target_id, "warnings", "-1")
            await message.answer(
                f"✅ У пользователя [id{target_id}|пользователь] снято одно предупреждение!"
            )
        else:
            await message.answer("❌ У пользователя нет предупреждений!")

    async def cmd_make_admin(self, message: Message, args: list):
        """Команда: Назначить админом"""
        if message.from_id != self.config.OWNER_ID:
            await message.answer("❌ Только владелец может назначать админов!")
            return

        if not args:
            await message.answer("👑 Использование: /назначитьадмина @user")
            return

        target_id = await self._get_user_id_from_args(message, args[0])
        if not target_id:
            await message.answer("❌ Пользователь не найден!")
            return

        self.db.update_user_stat(target_id, "is_admin", 1)
        await message.answer(
            f"👑 Пользователь [id{target_id}|пользователь] назначен администратором!"
        )

    async def cmd_remove_admin(self, message: Message, args: list):
        """Команда: Снять админа"""
        if message.from_id != self.config.OWNER_ID:
            await message.answer("❌ Только владелец может снимать админов!")
            return

        if not args:
            await message.answer("🚫 Использование: /снятьадмина @user")
            return

        target_id = await self._get_user_id_from_args(message, args[0])
        if not target_id:
            await message.answer("❌ Пользователь не найден!")
            return

        self.db.update_user_stat(target_id, "is_admin", 0)
        await message.answer(
            f"🚫 Пользователь [id{target_id}|пользователь] снят с должности администратора!"
        )

    async def _get_user_id_from_args(self, message: Message, arg: str) -> int:
        """Извлечение ID пользователя из аргумента"""
        # Если это упоминание [id123|name]
        if arg.startswith("[id") and "|" in arg:
            try:
                return int(arg.split("[id")[1].split("|")[0])
            except:
                pass
        
        # Если это просто ID
        try:
            return int(arg)
        except:
            pass
        
        return None
