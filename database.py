import sqlite3
import json
from typing import Optional, List, Dict

class AstraDatabase:
    def __init__(self, db_name="astra_database.db"):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.create_tables()

    def create_tables(self):
        """Создание таблиц базы данных"""
        
        # Таблица пользователей
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                first_name TEXT NOT NULL,
                last_name TEXT DEFAULT '',
                credits INTEGER DEFAULT 100,
                level INTEGER DEFAULT 1,
                exp INTEGER DEFAULT 0,
                mood INTEGER DEFAULT 100,
                hygiene INTEGER DEFAULT 100,
                energy INTEGER DEFAULT 100,
                inventory TEXT DEFAULT '[]',
                is_admin INTEGER DEFAULT 0,
                is_jailed INTEGER DEFAULT 0,
                jail_time INTEGER DEFAULT 0,
                warnings INTEGER DEFAULT 0,
                last_work INTEGER DEFAULT 0
            )
        ''')

        # Таблица магазина
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS shop_items (
                item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                price INTEGER NOT NULL,
                effect_type TEXT,
                effect_value INTEGER
            )
        ''')

        # Таблица наказаний
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS punishments (
                punishment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                admin_id INTEGER,
                punishment_type TEXT,
                reason TEXT,
                timestamp INTEGER,
                duration INTEGER
            )
        ''')

        self.conn.commit()
        self.add_default_shop_items()

    def add_default_shop_items(self):
        """Добавление стандартных предметов в магазин"""
        self.cursor.execute("SELECT COUNT(*) FROM shop_items")
        if self.cursor.fetchone()[0] == 0:
            items = [
                ("Мыло 🧼", "Повышает гигиену на +30", 50, "hygiene", 30),
                ("Бургер 🍔", "Восстанавливает настроение на +20", 30, "mood", 20),
                ("Энергетик ⚡", "Дает +50 энергии", 40, "energy", 50),
                ("Опыт 📚", "Дает +100 опыта", 100, "exp", 100),
                ("Щит 🛡️", "Защищает от одного наказания", 200, "shield", 1),
                ("VIP статус 👑", "Повышает статус в беседе", 500, "role", 1)
            ]
            self.cursor.executemany(
                "INSERT INTO shop_items (name, description, price, effect_type, effect_value) VALUES (?, ?, ?, ?, ?)",
                items
            )
            self.conn.commit()

    def add_user(self, user_id: int, first_name: str, last_name: str = ""):
        """Добавление нового пользователя"""
        self.cursor.execute(
            "INSERT OR IGNORE INTO users (user_id, first_name, last_name) VALUES (?, ?, ?)",
            (user_id, first_name, last_name)
        )
        self.conn.commit()

    def get_user(self, user_id: int) -> Optional[tuple]:
        """Получение данных пользователя"""
        self.cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        return self.cursor.fetchone()

    def update_user_stat(self, user_id: int, stat: str, value):
        """Обновление статистики пользователя"""
        if isinstance(value, str) and value.startswith('+'):
            val = int(value[1:])
            self.cursor.execute(f"UPDATE users SET {stat} = {stat} + ? WHERE user_id = ?", (val, user_id))
        else:
            self.cursor.execute(f"UPDATE users SET {stat} = ? WHERE user_id = ?", (value, user_id))
        self.conn.commit()

    def add_credits(self, user_id: int, amount: int):
        """Добавление монет"""
        self.cursor.execute("UPDATE users SET credits = credits + ? WHERE user_id = ?", (amount, user_id))
        self.conn.commit()

    def remove_credits(self, user_id: int, amount: int) -> bool:
        """Списание монет (возвращает False если недостаточно)"""
        user = self.get_user(user_id)
        if user and user[3] >= amount:
            self.cursor.execute("UPDATE users SET credits = credits - ? WHERE user_id = ?", (amount, user_id))
            self.conn.commit()
            return True
        return False

    def add_exp(self, user_id: int, amount: int) -> bool:
        """Добавление опыта и проверка повышения уровня"""
        user = self.get_user(user_id)
        if not user:
            return False
        
        current_level = user[4]
        current_exp = user[5]
        exp_to_next = int(100 * (1.5 ** (current_level - 1)))
        
        new_exp = current_exp + amount
        
        # Проверка повышения уровня
        if new_exp >= exp_to_next:
            new_level = current_level + 1
            new_exp = new_exp - exp_to_next
            self.cursor.execute(
                "UPDATE users SET level = ?, exp = ? WHERE user_id = ?",
                (new_level, new_exp, user_id)
            )
            self.conn.commit()
            return True  # Уровень повышен
        
        self.cursor.execute("UPDATE users SET exp = ? WHERE user_id = ?", (new_exp, user_id))
        self.conn.commit()
        return False

    def add_item_to_inventory(self, user_id: int, item_name: str):
        """Добавление предмета в инвентарь"""
        user = self.get_user(user_id)
        if user:
            inventory = json.loads(user[9]) if user[9] else []
            inventory.append(item_name)
            self.cursor.execute(
                "UPDATE users SET inventory = ? WHERE user_id = ?",
                (json.dumps(inventory, ensure_ascii=False), user_id)
            )
            self.conn.commit()

    def remove_item_from_inventory(self, user_id: int, item_name: str) -> bool:
        """Удаление предмета из инвентаря"""
        user = self.get_user(user_id)
        if user:
            inventory = json.loads(user[9]) if user[9] else []
            if item_name in inventory:
                inventory.remove(item_name)
                self.cursor.execute(
                    "UPDATE users SET inventory = ? WHERE user_id = ?",
                    (json.dumps(inventory, ensure_ascii=False), user_id)
                )
                self.conn.commit()
                return True
        return False

    def jail_user(self, user_id: int, duration: int):
        """Посадить пользователя в тюрьму"""
        import time
        jail_time = int(time.time()) + duration
        self.cursor.execute(
            "UPDATE users SET is_jailed = 1, jail_time = ? WHERE user_id = ?",
            (jail_time, user_id)
        )
        self.conn.commit()

    def release_user(self, user_id: int):
        """Освободить пользователя из тюрьмы"""
        self.cursor.execute(
            "UPDATE users SET is_jailed = 0, jail_time = 0 WHERE user_id = ?",
            (user_id,)
        )
        self.conn.commit()

    def add_punishment(self, user_id: int, admin_id: int, punishment_type: str, reason: str, duration: int = 0):
        """Записать наказание в историю"""
        import time
        self.cursor.execute(
            "INSERT INTO punishments (user_id, admin_id, punishment_type, reason, timestamp, duration) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, admin_id, punishment_type, reason, int(time.time()), duration)
        )
        self.conn.commit()

    def get_shop_items(self) -> List[tuple]:
        """Получить все предметы магазина"""
        self.cursor.execute("SELECT * FROM shop_items")
        return self.cursor.fetchall()

    def get_top_users(self, limit: int = 10) -> List[tuple]:
        """Получить топ пользователей по уровню"""
        self.cursor.execute(
            "SELECT user_id, first_name, last_name, level, credits FROM users ORDER BY level DESC, credits DESC LIMIT ?",
            (limit,)
        )
        return self.cursor.fetchall()
