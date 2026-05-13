import telebot
from telebot.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
import random
import json
import time
import os
from datetime import datetime, timedelta, timezone
import threading

# === НАСТРОЙКИ ===
TOKEN = '8858623451:AAFHsW7vUFOPEaQkgkyuWzo2l29jmvq0ZSI'  # Новый токен
ADMIN_PASSWORD = '1833'
GROUP_LINK = 'https://t.me/lossbotix_news'
OWNER_LINK = '@lollywhatme'

bot = telebot.TeleBot(TOKEN, parse_mode='Markdown')
db_lock = threading.Lock()

# === ВРЕМЯ МСК (без pytz) ===
MOSCOW_TZ = timezone(timedelta(hours=3))

def now_moscow():
    return datetime.now(MOSCOW_TZ)

# === ИНИЦИАЛИЗАЦИЯ ФАЙЛОВ БАЗЫ ДАННЫХ ===
def init_files():
    if not os.path.exists('db.json'):
        with open('db.json', 'w', encoding='utf-8') as f:
            json.dump({}, f)
    if not os.path.exists('game_logs.json'):
        with open('game_logs.json', 'w', encoding='utf-8') as f:
            pass
    if not os.path.exists('promocodes.json'):
        with open('promocodes.json', 'w', encoding='utf-8') as f:
            json.dump({}, f)

init_files()

# === БАЗА ДАННЫХ ===
try:
    with db_lock:
        with open('db.json', 'r', encoding='utf-8') as f:
            users = json.load(f)
except:
    users = {}

def save_db():
    with db_lock:
        with open('db.json', 'w', encoding='utf-8') as f:
            json.dump(users, f, indent=4, ensure_ascii=False)

def get_user(user_id):
    user_id = str(user_id)
    if user_id not in users:
        users[user_id] = {
            "balance_ls": 1000000,
            "balance_obf": 0,
            "vip": "Нет",
            "vip_until": None,
            "muted": False,
            "banned": False,
            "bp_level": 0,
            "bp_bought": False,
            "inventory": [],
            "check_cmd": False,
            "vor_cmd": False,
            "razdacha_cmd": False,
            "games_played": 0,
            "daily_bonus_time": None,
            "bonus_time": None,
            "last_chest_time": None,
            "admin": False,
            "current_chest_game": None,
            "car": None,
            "car_plates": [],
            "rental_car": None,
            "bank_deposit": {"amount": 0, "days_left": 0, "start_date": None, "percent": 5, "last_update": None},
            "container_claimed": False,
            "container_date": None
        }
        save_db()
    return users[user_id]

def check_ban(user_id):
    user = get_user(user_id)
    return user['banned']

def check_vip_expired(user_id):
    user = get_user(user_id)
    if user['vip'] != "Нет" and user['vip_until']:
        try:
            if now_moscow() > datetime.fromisoformat(user['vip_until']):
                user['vip'] = "Нет"
                user['vip_until'] = None
                save_db()
                return True
        except:
            user['vip'] = "Нет"
            user['vip_until'] = None
            save_db()
    return False

# === ЧЕСТНОСТЬ ИГР ===
def get_fair_random(min_val, max_val, seed_salt=""):
    seed = int(time.time() * 1000) + hash(seed_salt)
    random.seed(seed)
    result = random.randint(min_val, max_val)
    random.seed()
    return result

def generate_game_proof(game_type, result, user_id):
    timestamp = int(time.time())
    seed = f"{game_type}_{user_id}_{timestamp}"
    random.seed(hash(seed))
    server_seed = ''.join(random.choices('0123456789abcdef', k=16))
    random.seed()
    proof = {
        "game": game_type,
        "result": result,
        "time": timestamp,
        "server_seed": server_seed,
        "user_id": user_id
    }
    try:
        with open('game_logs.json', 'a', encoding='utf-8') as f:
            json.dump(proof, f, ensure_ascii=False)
            f.write('\n')
    except:
        pass
    return proof

# === КЛАВИАТУРЫ ===
def main_menu(user_id):
    user = get_user(user_id)
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    keyboard.add(KeyboardButton('👤 Профиль'), KeyboardButton('🎲 Игры'))
    keyboard.add(KeyboardButton('🔥 Battle Pass'), KeyboardButton('🛒 Донат'))
    if user['vip'] != "Нет":
        keyboard.add(KeyboardButton('💎 VIP-Привилегии'))
    keyboard.add(KeyboardButton('🏎️ Автосалон'), KeyboardButton('🏦 Банк'))
    keyboard.add(KeyboardButton('🎁 Контейнер'), KeyboardButton('📦 Инвентарь'))
    return keyboard

def games_menu():
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    keyboard.add(KeyboardButton('🎲 Кости с игроками'), KeyboardButton('🎯 Кости с ботом'))
    keyboard.add(KeyboardButton('🎰 Рулетка'), KeyboardButton('🎲 Кубик'))
    keyboard.add(KeyboardButton('💎 Дабл'), KeyboardButton('🪙 Орел/Решка'))
    keyboard.add(KeyboardButton('🌟 Дрим'), KeyboardButton('🧰 Сундуки'))
    keyboard.add(KeyboardButton('⚽ Футбол'), KeyboardButton('🏀 Баскетбол'))
    keyboard.add(KeyboardButton('🔙 Назад'))
    return keyboard

def donate_menu():
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    keyboard.add(KeyboardButton('🎁 Предметы'), KeyboardButton('💎 VIP STATUS'))
    keyboard.add(KeyboardButton('⚔️ КОМАНДЫ'), KeyboardButton('🔙 Назад'))
    return keyboard

# === БОНУСЫ ===
def can_get_daily_bonus(user_id):
    user = get_user(user_id)
    if not user['daily_bonus_time']:
        return True
    try:
        last_bonus = datetime.fromisoformat(user['daily_bonus_time'])
        return now_moscow() - last_bonus >= timedelta(hours=24)
    except:
        user['daily_bonus_time'] = None
        save_db()
        return True

def can_get_bonus(user_id):
    user = get_user(user_id)
    if not user['bonus_time']:
        return True
    try:
        last_bonus = datetime.fromisoformat(user['bonus_time'])
        return now_moscow() - last_bonus >= timedelta(hours=1)
    except:
        user['bonus_time'] = None
        save_db()
        return True

# === ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ===
def format_number(num):
    return f"{num:,}".replace(",", " ")

def get_vip_multiplier(user):
    if user['vip'] == "Silver": return 1.05
    if user['vip'] == "Gold": return 1.1
    if user['vip'] == "Premium": return 1.15
    return 1.0

# === ОБРАБОТЧИК КОМАНД ===
@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    user_id = message.from_user.id
    get_user(user_id)
    help_text = f"""
🚀 *ДОБРО ПОЖАЛОВАТЬ В ИГРОВОЙ БОТ!* 🚀

🎮 *ДОСТУПНЫЕ ИГРЫ:*
• 🎲 *Кости* - игра с друзьями или ботом
• 🎰 *Рулетка* - ставки на числа (выигрыш x30)
• 🎲 *Кубик* - больше 3 / меньше 3
• 💎 *Дабл* - умножай на x2, x3 или x5
• 🪙 *Орел/Решка* - классика
• 🌟 *Дрим* - шанс x100 (5%)
• 🧰 *Сундуки* - угадай сундук (x3)
• ⚽ *Футбол* - угадай гол или мимо (x2)
• 🏀 *Баскетбол* - угадай попадание (x2)

💰 *БОНУСЫ:*
• Ежедневный: 150 000 LS (раз в 24ч)
• Часовой: 50 000 LS (раз в час)

🏧 *СИСТЕМЫ:*
• `топ` / `топ обф` - рейтинги
• `дать [сумма]` - передать LS (ответить на сообщение)
• `перевод [сумма]` - передать ОБФ
• `таксовать` - заработать на своей машине
• `аренда [машина] [дни]` - взять авто в аренду
• `моя машина` - управление номерами
• `банк положить [сумма] [дни]` - депозит под 5% в день
• `контейнер` - раз в день 15:00-15:15 МСК

✨ *ПРОМОКОДЫ*: активируй через `промо [код]`

⚙️ *БЫСТРЫЕ КОМАНДЫ:*
`б` - профиль
`кости [сумма]` - игра с ботом
`р [сумма] [число]` - рулетка
`кубик [сумма] [>3/<3]`
`дбл [сумма] [x2/x3/x5]`
`ор [сумма] [о/р]`
`дрим [сумма]`
`сундук [сумма]`
`футбол [сумма] [гол/мимо]`
`баскетбол [сумма] [гол/мимо]`

📢 *Новости и раздачи:* {GROUP_LINK}
👑 *Владелец:* {OWNER_LINK}
    """
    bot.send_message(message.chat.id, help_text, reply_markup=main_menu(user_id))

@bot.message_handler(func=lambda m: m.text == "👤 Профиль" or m.text == "б")
def profile(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    check_vip_expired(user_id)
    vip_status = user['vip']
    car_info = "Нет машины"
    if user.get('car'):
        car_info = f"{user['car']['name']} (№{user['car'].get('plate','XXX')})"
    text = f"""
👤 *ПРОФИЛЬ ИГРОКА:*
🆔 `id{user_id}`
💎 VIP: *{vip_status}*
💰 LS: *{format_number(user['balance_ls'])}*
💎 ОБФ: *{user['balance_obf']}*
🔥 Battle Pass: *{user['bp_level']}/50*
🎲 Игр сыграно: *{user['games_played']}*
🚗 Машина: *{car_info}*
🏦 Депозит: *{format_number(user['bank_deposit']['amount'])}* LS (осталось дней: {user['bank_deposit']['days_left']})
    """
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    if can_get_daily_bonus(user_id):
        keyboard.add(KeyboardButton('🎁 Ежедневный бонус'))
    if can_get_bonus(user_id):
        keyboard.add(KeyboardButton('🎉 Бонус'))
    keyboard.add(KeyboardButton('🔙 Назад'))
    bot.send_message(message.chat.id, text, reply_markup=keyboard)

@bot.message_handler(func=lambda m: m.text == "🎁 Ежедневный бонус")
def daily_bonus(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    if can_get_daily_bonus(user_id):
        user['balance_ls'] += 150000
        user['daily_bonus_time'] = now_moscow().isoformat()
        save_db()
        bot.send_message(message.chat.id, "✅ *Ежедневный бонус получен: 150 000 LS*")
    else:
        last = datetime.fromisoformat(user['daily_bonus_time'])
        next_time = last + timedelta(hours=24)
        remain = next_time - now_moscow()
        hours = remain.seconds // 3600
        minutes = (remain.seconds % 3600) // 60
        bot.send_message(message.chat.id, f"❌ Следующий бонус через *{hours}ч {minutes}мин*")

@bot.message_handler(func=lambda m: m.text == "🎉 Бонус")
def hourly_bonus(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    if can_get_bonus(user_id):
        user['balance_ls'] += 50000
        user['bonus_time'] = now_moscow().isoformat()
        save_db()
        bot.send_message(message.chat.id, "✅ *Часовой бонус получен: 50 000 LS*")
    else:
        last = datetime.fromisoformat(user['bonus_time'])
        next_time = last + timedelta(hours=1)
        remain = next_time - now_moscow()
        minutes = remain.seconds // 60
        bot.send_message(message.chat.id, f"❌ Следующий бонус через *{minutes}мин*")

@bot.message_handler(func=lambda m: m.text == "🎲 Игры")
def games(message):
    bot.send_message(message.chat.id, "🎲 *ВЫБЕРИТЕ ИГРУ:*", reply_markup=games_menu())

@bot.message_handler(func=lambda m: m.text == "🔙 Назад")
def back_to_main(message):
    user_id = message.from_user.id
    bot.send_message(message.chat.id, "Главное меню:", reply_markup=main_menu(user_id))

# === ИГРЫ ===
@bot.message_handler(func=lambda m: m.text == "🎯 Кости с ботом")
def dice_with_bot_help(message):
    bot.send_message(message.chat.id, "🎲 *КОСТИ С БОТОМ*\nФормат: `кости [сумма]`\nПример: `кости 10000`")

@bot.message_handler(func=lambda m: m.text.startswith("кости "))
def play_dice(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    try:
        bet = int(message.text.split()[1])
    except:
        bot.send_message(message.chat.id, "❌ Формат: `кости [сумма]`")
        return
    if bet < 1 or bet > 1_000_000_000:
        bot.send_message(message.chat.id, "❌ Ставка от 1 до 1 000 000 000 LS")
        return
    if user['balance_ls'] < bet:
        bot.send_message(message.chat.id, "❌ Недостаточно LS")
        return
    player_dice = get_fair_random(1, 6, f"dice_player_{user_id}")
    bot_dice = get_fair_random(1, 6, f"dice_bot_{user_id}")
    proof = generate_game_proof("кости", f"Player:{player_dice} Bot:{bot_dice}", user_id)
    mult = get_vip_multiplier(user)
    if player_dice > bot_dice:
        win = int(bet * 0.9 * mult)
        user['balance_ls'] += win
        user['games_played'] += 1
        save_db()
        bot.send_message(message.chat.id, f"🎲 Ваш бросок: *{player_dice}*\n🤖 Бросок бота: *{bot_dice}*\n✅ *Вы победили!* +{format_number(win)} LS\n🔐 Proof: {proof['server_seed'][:8]}")
    elif player_dice < bot_dice:
        user['balance_ls'] -= bet
        user['games_played'] += 1
        save_db()
        bot.send_message(message.chat.id, f"🎲 Ваш бросок: *{player_dice}*\n🤖 Бросок бота: *{bot_dice}*\n❌ *Вы проиграли* {format_number(bet)} LS\n🔐 Proof: {proof['server_seed'][:8]}")
    else:
        user['games_played'] += 1
        save_db()
        bot.send_message(message.chat.id, f"🎲 Ваш бросок: *{player_dice}*\n🤖 Бросок бота: *{bot_dice}*\n🤝 *Ничья*! Ставка возвращена.\n🔐 Proof: {proof['server_seed'][:8]}")

@bot.message_handler(func=lambda m: m.text == "🎰 Рулетка")
def roulette_help(message):
    bot.send_message(message.chat.id, "🎰 *РУЛЕТКА*\nФормат: `р [сумма] [число]`\nЧисла 1-36, выигрыш x30\nПример: `р 1000 7`")

@bot.message_handler(func=lambda m: m.text.startswith("р "))
def play_roulette(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    try:
        parts = message.text.split()
        bet = int(parts[1])
        number = int(parts[2])
    except:
        bot.send_message(message.chat.id, "❌ Формат: `р [сумма] [число]`")
        return
    if bet < 1 or number < 1 or number > 36 or user['balance_ls'] < bet:
        bot.send_message(message.chat.id, "❌ Неверная ставка или число.")
        return
    result = get_fair_random(1, 36, f"roulette_{user_id}")
    proof = generate_game_proof("рулетка", result, user_id)
    if number == result:
        win = int(bet * 30 * get_vip_multiplier(user))
        user['balance_ls'] += win
        user['games_played'] += 1
        save_db()
        bot.send_message(message.chat.id, f"🎰 Выпало число: *{result}*\n🎉 *ДЖЕКПОТ!* Вы выиграли *{format_number(win)} LS*!\n🔐 Proof: {proof['server_seed'][:8]}")
    else:
        user['balance_ls'] -= bet
        user['games_played'] += 1
        save_db()
        bot.send_message(message.chat.id, f"🎰 Выпало число: *{result}*\n❌ Вы проиграли *{format_number(bet)} LS*\n🔐 Proof: {proof['server_seed'][:8]}")

@bot.message_handler(func=lambda m: m.text == "🎲 Кубик")
def cube_help(message):
    bot.send_message(message.chat.id, "🎲 *КУБИК*\nФормат: `кубик [сумма] [>3/<3]`\nПример: `кубик 1000 >3`")

@bot.message_handler(func=lambda m: m.text.startswith("кубик "))
def play_cube(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    try:
        parts = message.text.split()
        bet = int(parts[1])
        choice = parts[2]
    except:
        bot.send_message(message.chat.id, "❌ Формат: `кубик [сумма] [>3/<3]`")
        return
    if bet < 1 or choice not in [">3", "<3"] or user['balance_ls'] < bet:
        bot.send_message(message.chat.id, "❌ Неверная ставка или выбор.")
        return
    result = get_fair_random(1, 6, f"cube_{user_id}")
    proof = generate_game_proof("кубик", result, user_id)
    if (choice == ">3" and result > 3) or (choice == "<3" and result < 3):
        win = int(bet * 1.9)
        user['balance_ls'] += win
        user['games_played'] += 1
        save_db()
        bot.send_message(message.chat.id, f"🎲 Выпало: *{result}*\n✅ *Вы угадали!* +{format_number(win)} LS\n🔐 Proof: {proof['server_seed'][:8]}")
    else:
        user['balance_ls'] -= bet
        user['games_played'] += 1
        save_db()
        bot.send_message(message.chat.id, f"🎲 Выпало: *{result}*\n❌ *Вы проиграли* {format_number(bet)} LS\n🔐 Proof: {proof['server_seed'][:8]}")

@bot.message_handler(func=lambda m: m.text == "💎 Дабл")
def double_help(message):
    bot.send_message(message.chat.id, "💎 *ДАБЛ*\nФормат: `дбл [сумма] [x2/x3/x5]`\nПример: `дбл 1000 x3`")

@bot.message_handler(func=lambda m: m.text.startswith("дбл "))
def play_double(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    try:
        parts = message.text.split()
        bet = int(parts[1])
        mult_choice = parts[2]
    except:
        bot.send_message(message.chat.id, "❌ Формат: `дбл [сумма] [x2/x3/x5]`")
        return
    if bet < 1 or mult_choice not in ["x2", "x3", "x5"] or user['balance_ls'] < bet:
        bot.send_message(message.chat.id, "❌ Неверная ставка.")
        return
    possible = [2,3,5]
    idx = get_fair_random(0,2, f"double_{user_id}")
    res_mult = possible[idx]
    proof = generate_game_proof("дабл", f"x{res_mult}", user_id)
    if f"x{res_mult}" == mult_choice:
        win = int(bet * res_mult * (1.1 if user['vip'] in ["Gold","Premium"] else 1.0))
        user['balance_ls'] += win
        user['games_played'] += 1
        save_db()
        bot.send_message(message.chat.id, f"💎 Выпал множитель: *x{res_mult}*\n🎉 *Вы выиграли* {format_number(win)} LS!\n🔐 Proof: {proof['server_seed'][:8]}")
    else:
        user['balance_ls'] -= bet
        user['games_played'] += 1
        save_db()
        bot.send_message(message.chat.id, f"💎 Выпал множитель: *x{res_mult}*\n❌ *Вы проиграли* {format_number(bet)} LS\n🔐 Proof: {proof['server_seed'][:8]}")

@bot.message_handler(func=lambda m: m.text == "🪙 Орел/Решка")
def coin_help(message):
    bot.send_message(message.chat.id, "🪙 *ОРЕЛ/РЕШКА*\nФормат: `ор [сумма] [о/р]`\nПример: `ор 1000 о`")

@bot.message_handler(func=lambda m: m.text.startswith("ор "))
def play_coin(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    try:
        parts = message.text.split()
        bet = int(parts[1])
        choice = parts[2]
    except:
        bot.send_message(message.chat.id, "❌ Формат: `ор [сумма] [о/р]`")
        return
    if bet < 1 or choice not in ["о","р"] or user['balance_ls'] < bet:
        bot.send_message(message.chat.id, "❌ Неверная ставка.")
        return
    res_num = get_fair_random(0,1, f"coin_{user_id}")
    result = "о" if res_num == 0 else "р"
    result_name = "ОРЕЛ 🦅" if result == "о" else "РЕШКА 💰"
    proof = generate_game_proof("орел_решка", result, user_id)
    if choice == result:
        win = int(bet * 1.9)
        user['balance_ls'] += win
        user['games_played'] += 1
        save_db()
        bot.send_message(message.chat.id, f"🪙 Выпал: *{result_name}*\n✅ *Вы угадали!* +{format_number(win)} LS\n🔐 Proof: {proof['server_seed'][:8]}")
    else:
        user['balance_ls'] -= bet
        user['games_played'] += 1
        save_db()
        bot.send_message(message.chat.id, f"🪙 Выпал: *{result_name}*\n❌ *Вы проиграли* {format_number(bet)} LS\n🔐 Proof: {proof['server_seed'][:8]}")

@bot.message_handler(func=lambda m: m.text == "🌟 Дрим")
def dream_help(message):
    bot.send_message(message.chat.id, "🌟 *ДРИМ*\nФормат: `дрим [сумма]`\nВыигрыш x100 (шанс 5%)\nПример: `дрим 1000`")

@bot.message_handler(func=lambda m: m.text.startswith("дрим "))
def play_dream(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    try:
        bet = int(message.text.split()[1])
    except:
        bot.send_message(message.chat.id, "❌ Формат: `дрим [сумма]`")
        return
    if bet < 1 or user['balance_ls'] < bet:
        bot.send_message(message.chat.id, "❌ Неверная ставка.")
        return
    chance = get_fair_random(1,100, f"dream_{user_id}")
    proof = generate_game_proof("дрим", f"win:{chance<=5}", user_id)
    if chance <= 5:
        win = bet * 100
        user['balance_ls'] += win
        user['games_played'] += 1
        save_db()
        bot.send_message(message.chat.id, f"🌟 *ДРИМ СБЫЛСЯ!* 🌟\n🎉 Вы выиграли *{format_number(win)} LS*!\n🔐 Proof: {proof['server_seed'][:8]}")
    else:
        user['balance_ls'] -= bet
        user['games_played'] += 1
        save_db()
        bot.send_message(message.chat.id, f"🌟 Мечта не сбылась... ❌ -{format_number(bet)} LS\n🔐 Proof: {proof['server_seed'][:8]}")

@bot.message_handler(func=lambda m: m.text == "🧰 Сундуки")
def chest_help(message):
    bot.send_message(message.chat.id, "🧰 *СУНДУКИ*\nФормат: `сундук [сумма]`\nВыигрыш x3\nПример: `сундук 1000`")

@bot.message_handler(func=lambda m: m.text.startswith("сундук "))
def start_chest_game(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    try:
        bet = int(message.text.split()[1])
    except:
        bot.send_message(message.chat.id, "❌ Формат: `сундук [сумма]`")
        return
    if bet < 1 or user['balance_ls'] < bet:
        bot.send_message(message.chat.id, "❌ Неверная ставка.")
        return
    if user.get('last_chest_time'):
        try:
            last = datetime.fromisoformat(user['last_chest_time'])
            if now_moscow() - last < timedelta(seconds=30):
                bot.send_message(message.chat.id, "⏳ Подождите 30 секунд перед следующей игрой.")
                return
        except: pass
    correct = get_fair_random(1,3, f"chest_{user_id}")
    user['current_chest_game'] = {"bet": bet, "correct": correct, "time": now_moscow().isoformat()}
    user['last_chest_time'] = now_moscow().isoformat()
    save_db()
    keyboard = InlineKeyboardMarkup(row_width=3)
    keyboard.add(InlineKeyboardButton("🧰 1", callback_data="chest_1"),
                 InlineKeyboardButton("🧰 2", callback_data="chest_2"),
                 InlineKeyboardButton("🧰 3", callback_data="chest_3"))
    bot.send_message(message.chat.id, f"🧰 *Выберите сундук*\n💰 Ставка: {format_number(bet)} LS", reply_markup=keyboard)

@bot.callback_query_handler(func=lambda call: call.data.startswith("chest_"))
def chest_choice(call):
    user_id = call.from_user.id
    user = get_user(user_id)
    if not user.get('current_chest_game'):
        bot.answer_callback_query(call.id, "Нет активной игры")
        return
    game = user['current_chest_game']
    chosen = int(call.data.split("_")[1])
    correct = game['correct']
    bet = game['bet']
    proof = generate_game_proof("сундуки", f"chosen:{chosen} correct:{correct}", user_id)
    if chosen == correct:
        win = bet * 3
        user['balance_ls'] += win
        user['games_played'] += 1
        del user['current_chest_game']
        save_db()
        bot.edit_message_text(f"🧰 *ВЫ УГАДАЛИ!* 🎉\n💰 Выигрыш: {format_number(win)} LS (x3)\n🔐 Proof: {proof['server_seed'][:8]}", call.message.chat.id, call.message.message_id)
    else:
        user['balance_ls'] -= bet
        user['games_played'] += 1
        del user['current_chest_game']
        save_db()
        bot.edit_message_text(f"🧰 Неправильно! Правильный сундук *{correct}*\n❌ Проигрыш: {format_number(bet)} LS\n🔐 Proof: {proof['server_seed'][:8]}", call.message.chat.id, call.message.message_id)
    bot.answer_callback_query(call.id)

# === НОВЫЕ ИГРЫ: ФУТБОЛ И БАСКЕТБОЛ ===
@bot.message_handler(func=lambda m: m.text == "⚽ Футбол")
def football_help(message):
    bot.send_message(message.chat.id, "⚽ *ФУТБОЛ*\nФормат: `футбол [сумма] [гол/мимо]`\nВыигрыш x2\nПример: `футбол 1000 гол`")

@bot.message_handler(func=lambda m: m.text.startswith("футбол "))
def play_football(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    try:
        parts = message.text.split()
        bet = int(parts[1])
        choice = parts[2].lower()
    except:
        bot.send_message(message.chat.id, "❌ Формат: `футбол [сумма] [гол/мимо]`")
        return
    if bet < 1 or choice not in ["гол","мимо"] or user['balance_ls'] < bet:
        bot.send_message(message.chat.id, "❌ Неверная ставка.")
        return
    result = get_fair_random(0,1, f"football_{user_id}")
    res_text = "гол" if result == 1 else "мимо"
    if choice == res_text:
        win = bet * 2
        user['balance_ls'] += win
        user['games_played'] += 1
        save_db()
        bot.send_message(message.chat.id, f"⚽ *МЯЧ {'ЗАБИТ' if result==1 else 'ПРОШЁЛ МИМО'}!*\n✅ Вы выиграли *{format_number(win)} LS*")
    else:
        user['balance_ls'] -= bet
        user['games_played'] += 1
        save_db()
        bot.send_message(message.chat.id, f"⚽ *МЯЧ {'ЗАБИТ' if result==1 else 'ПРОШЁЛ МИМО'}!*\n❌ Вы проиграли *{format_number(bet)} LS*")

@bot.message_handler(func=lambda m: m.text == "🏀 Баскетбол")
def basketball_help(message):
    bot.send_message(message.chat.id, "🏀 *БАСКЕТБОЛ*\nФормат: `баскетбол [сумма] [гол/мимо]`\nВыигрыш x2\nПример: `баскетбол 1000 гол`")

@bot.message_handler(func=lambda m: m.text.startswith("баскетбол "))
def play_basketball(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    try:
        parts = message.text.split()
        bet = int(parts[1])
        choice = parts[2].lower()
    except:
        bot.send_message(message.chat.id, "❌ Формат: `баскетбол [сумма] [гол/мимо]`")
        return
    if bet < 1 or choice not in ["гол","мимо"] or user['balance_ls'] < bet:
        bot.send_message(message.chat.id, "❌ Неверная ставка.")
        return
    result = get_fair_random(0,1, f"basketball_{user_id}")
    res_text = "гол" if result == 1 else "мимо"
    if choice == res_text:
        win = bet * 2
        user['balance_ls'] += win
        user['games_played'] += 1
        save_db()
        bot.send_message(message.chat.id, f"🏀 *МЯЧ {'ПОПАЛ' if result==1 else 'ПРОМАХ'}!*\n✅ Вы выиграли *{format_number(win)} LS*")
    else:
        user['balance_ls'] -= bet
        user['games_played'] += 1
        save_db()
        bot.send_message(message.chat.id, f"🏀 *МЯЧ {'ПОПАЛ' if result==1 else 'ПРОМАХ'}!*\n❌ Вы проиграли *{format_number(bet)} LS*")

# === ТОПЫ ===
@bot.message_handler(commands=['топ'])
def top_ls(message):
    all_users = []
    for uid, data in users.items():
        all_users.append((uid, data['balance_ls']))
    sorted_users = sorted(all_users, key=lambda x: x[1], reverse=True)[:10]
    text = "*🏆 ТОП-10 БОГАТЫХ ИГРОКОВ (LS)*\n\n"
    for i, (uid, bal) in enumerate(sorted_users, 1):
        text += f"{i}. [id{uid}](tg://user?id={uid}) — *{format_number(bal)}* LS\n"
    bot.send_message(message.chat.id, text)

@bot.message_handler(commands=['топ обф'])
def top_obf(message):
    all_users = []
    for uid, data in users.items():
        all_users.append((uid, data['balance_obf']))
    sorted_users = sorted(all_users, key=lambda x: x[1], reverse=True)[:5]
    text = "*🏆 ТОП-5 ПО ОБФ*\n\n"
    for i, (uid, bal) in enumerate(sorted_users, 1):
        text += f"{i}. [id{uid}](tg://user?id={uid}) — *{bal}* ОБФ\n"
    bot.send_message(message.chat.id, text)

# === ПЕРЕДАЧА ВАЛЮТЫ ===
@bot.message_handler(commands=['дать'])
def give_ls(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    try:
        parts = message.text.split()
        amount = int(parts[1])
        if message.reply_to_message:
            target_id = message.reply_to_message.from_user.id
        else:
            bot.send_message(message.chat.id, "❌ Ответьте на сообщение получателя или укажите id")
            return
        if target_id == user_id:
            bot.send_message(message.chat.id, "❌ Нельзя перевести самому себе")
            return
        if amount <= 0 or user['balance_ls'] < amount:
            bot.send_message(message.chat.id, "❌ Недостаточно LS или сумма неверна")
            return
        target = get_user(target_id)
        user['balance_ls'] -= amount
        target['balance_ls'] += amount
        save_db()
        bot.send_message(message.chat.id, f"✅ Переведено *{format_number(amount)} LS* пользователю [id{target_id}](tg://user?id={target_id})")
        bot.send_message(target_id, f"💰 Вам перевели *{format_number(amount)} LS* от [id{user_id}](tg://user?id={user_id})")
    except:
        bot.send_message(message.chat.id, "❌ Используйте: `дать [сумма]` в ответ на сообщение получателя")

@bot.message_handler(commands=['перевод'])
def give_obf(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    try:
        parts = message.text.split()
        amount = int(parts[1])
        if message.reply_to_message:
            target_id = message.reply_to_message.from_user.id
        else:
            bot.send_message(message.chat.id, "❌ Ответьте на сообщение получателя")
            return
        if target_id == user_id:
            bot.send_message(message.chat.id, "❌ Нельзя самому себе")
            return
        if amount <= 0 or user['balance_obf'] < amount:
            bot.send_message(message.chat.id, "❌ Недостаточно ОБФ")
            return
        target = get_user(target_id)
        user['balance_obf'] -= amount
        target['balance_obf'] += amount
        save_db()
        bot.send_message(message.chat.id, f"✅ Переведено *{amount} ОБФ* пользователю [id{target_id}](tg://user?id={target_id})")
        bot.send_message(target_id, f"🎁 Вам перевели *{amount} ОБФ* от [id{user_id}](tg://user?id={user_id})")
    except:
        bot.send_message(message.chat.id, "❌ Используйте: `перевод [сумма]` в ответ на сообщение")

# === АВТОСАЛОН И МАШИНЫ ===
CARS = {
    "Lada Granta": 1_000_000,
    "Hyundai Solaris": 2_500_000,
    "Toyota Camry": 5_000_000,
    "BMW X5": 15_000_000,
    "Mercedes S-Class": 30_000_000,
    "Porsche 911": 50_000_000
}

@bot.message_handler(func=lambda m: m.text == "🏎️ Автосалон")
def show_auto_salon(message):
    text = "*🏎️ АВТОСАЛОН*\n\n"
    for name, price in CARS.items():
        text += f"• *{name}* — {format_number(price)} LS\n"
    text += "\nКупить: `купить [название]`\nАренда: `аренда [название] [дни]` (стоимость аренды = цена/100 * дни)"
    bot.send_message(message.chat.id, text)

@bot.message_handler(func=lambda m: m.text.startswith("купить "))
def buy_car(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    car_name = message.text[7:].strip()
    if car_name not in CARS:
        bot.send_message(message.chat.id, "❌ Машина не найдена. Список: " + ", ".join(CARS.keys()))
        return
    price = CARS[car_name]
    if user['balance_ls'] < price:
        bot.send_message(message.chat.id, f"❌ Недостаточно LS. Нужно {format_number(price)} LS")
        return
    if user.get('car'):
        bot.send_message(message.chat.id, "❌ У вас уже есть машина. Продайте старую (команда в разработке) или используйте аренду.")
        return
    user['balance_ls'] -= price
    user['car'] = {"name": car_name, "price": price, "plate": None}
    user['car_plates'] = user.get('car_plates', [])
    save_db()
    bot.send_message(message.chat.id, f"✅ Поздравляем! Вы купили *{car_name}* за {format_number(price)} LS!\nТеперь используйте `таксовать` для заработка и `моя машина` для управления номером.")

@bot.message_handler(commands=['моя машина'])
def my_car(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    if not user.get('car') and not user.get('rental_car'):
        bot.send_message(message.chat.id, "❌ У вас нет машины. Купите в автосалоне или возьмите в аренду.")
        return
    keyboard = InlineKeyboardMarkup()
    keyboard.add(InlineKeyboardButton("🎲 Выбить номер", callback_data="new_plate"))
    keyboard.add(InlineKeyboardButton("🔄 Сменить текущий номер", callback_data="change_plate"))
    if user.get('car'):
        plate = user['car'].get('plate', 'Нет номера')
        text = f"🚗 *Ваша машина:* {user['car']['name']}\n💰 Цена: {format_number(user['car']['price'])} LS\n🔢 Номер: {plate}\n"
    else:
        text = f"🚗 *Арендовано:* {user['rental_car']['name']}\n⏳ Действует до: {user['rental_car']['expires'][:10]}\n"
    bot.send_message(message.chat.id, text, reply_markup=keyboard)

@bot.callback_query_handler(func=lambda call: call.data == "new_plate")
def generate_plate(call):
    user_id = call.from_user.id
    user = get_user(user_id)
    if not user.get('car'):
        bot.answer_callback_query(call.id, "У вас нет собственной машины (аренда не позволяет менять номер)")
        return
    cost = 10000
    if user['balance_ls'] < cost:
        bot.answer_callback_query(call.id, f"Недостаточно LS. Нужно {format_number(cost)} LS")
        return
    letters = ''.join(random.choices('АВЕКМНОРСТУХ', k=3))
    digits = f"{random.randint(1,999):03d}"
    plate = f"{letters} {digits}"
    user['balance_ls'] -= cost
    user['car']['plate'] = plate
    if plate not in user['car_plates']:
        user['car_plates'].append(plate)
    save_db()
    bot.edit_message_text(f"🔢 Ваш новый номер: *{plate}* (списано {format_number(cost)} LS)", call.message.chat.id, call.message.message_id)
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda call: call.data == "change_plate")
def change_plate(call):
    user_id = call.from_user.id
    user = get_user(user_id)
    plates = user.get('car_plates', [])
    if not plates:
        bot.answer_callback_query(call.id, "У вас нет других номеров. Используйте 'Выбить номер'")
        return
    keyboard = InlineKeyboardMarkup()
    for plate in plates:
        keyboard.add(InlineKeyboardButton(plate, callback_data=f"select_plate_{plate}"))
    bot.edit_message_text("Выберите номер из вашей коллекции:", call.message.chat.id, call.message.message_id, reply_markup=keyboard)

@bot.callback_query_handler(func=lambda call: call.data.startswith("select_plate_"))
def select_plate(call):
    user_id = call.from_user.id
    user = get_user(user_id)
    plate = call.data[13:]
    if user.get('car'):
        user['car']['plate'] = plate
        save_db()
        bot.answer_callback_query(call.id, f"Номер {plate} установлен")
        bot.edit_message_text(f"✅ Текущий номер изменён на {plate}", call.message.chat.id, call.message.message_id)
    else:
        bot.answer_callback_query(call.id, "Нет машины")

@bot.message_handler(commands=['таксовать'])
def taxi(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    car = user.get('car') or user.get('rental_car')
    if not car:
        bot.send_message(message.chat.id, "❌ У вас нет машины. Купите или арендуйте.")
        return
    price = car['price']
    if price >= 50_000_000:
        min_earn, max_earn = 50000, 100000
    elif price >= 30_000_000:
        min_earn, max_earn = 40000, 80000
    elif price >= 15_000_000:
        min_earn, max_earn = 30000, 60000
    elif price >= 5_000_000:
        min_earn, max_earn = 20000, 40000
    elif price >= 1_000_000:
        min_earn, max_earn = 10000, 20000
    else:
        min_earn, max_earn = 5000, 10000
    earn = random.randint(min_earn, max_earn)
    user['balance_ls'] += earn
    save_db()
    bot.send_message(message.chat.id, f"🚖 Вы выполнили заказ и заработали *{format_number(earn)} LS*!")

@bot.message_handler(commands=['аренда'])
def rent_car(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    try:
        parts = message.text.split()
        car_name = parts[1]
        days = int(parts[2])
    except:
        bot.send_message(message.chat.id, "❌ Формат: `аренда [название] [дни]`\nПример: аренда \"Toyota Camry\" 3")
        return
    if car_name not in CARS:
        bot.send_message(message.chat.id, "❌ Такой машины нет.")
        return
    if days < 1 or days > 30:
        bot.send_message(message.chat.id, "❌ Дни аренды от 1 до 30")
        return
    price_per_day = CARS[car_name] // 100
    total = price_per_day * days
    if user['balance_ls'] < total:
        bot.send_message(message.chat.id, f"❌ Недостаточно LS. Нужно {format_number(total)} LS")
        return
    if user.get('rental_car'):
        bot.send_message(message.chat.id, "❌ У вас уже есть арендованная машина. Дождитесь окончания.")
        return
    user['balance_ls'] -= total
    user['rental_car'] = {
        "name": car_name,
        "price": CARS[car_name],
        "expires": (now_moscow() + timedelta(days=days)).isoformat()
    }
    save_db()
    bot.send_message(message.chat.id, f"✅ Вы арендовали *{car_name}* на {days} дней. Теперь можете таксовать.")

# === БАНК ===
@bot.message_handler(commands=['банк'])
def bank_help(message):
    bot.send_message(message.chat.id, "🏦 *БАНК*\nПоложить под процент: `банк положить [сумма] [дни]`\nПроцент 5% в день. По истечении срока вы получите сумму + проценты.\nПример: `банк положить 10000 7`")

@bot.message_handler(func=lambda m: m.text == "🏦 Банк")
def bank_button(message):
    bank_help(message)

@bot.message_handler(func=lambda m: m.text.startswith("банк положить"))
def bank_deposit(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    try:
        parts = message.text.split()
        amount = int(parts[2])
        days = int(parts[3])
    except:
        bot.send_message(message.chat.id, "❌ Формат: `банк положить [сумма] [дни]`")
        return
    if amount < 1000 or days < 1 or days > 365:
        bot.send_message(message.chat.id, "❌ Сумма от 1000 LS, дни от 1 до 365")
        return
    if user['balance_ls'] < amount:
        bot.send_message(message.chat.id, "❌ Недостаточно LS")
        return
    if user['bank_deposit']['amount'] > 0:
        bot.send_message(message.chat.id, "❌ У вас уже есть активный депозит. Дождитесь завершения.")
        return
    user['balance_ls'] -= amount
    user['bank_deposit'] = {
        "amount": amount,
        "days_left": days,
        "start_date": now_moscow().isoformat(),
        "percent": 5,
        "last_update": now_moscow().isoformat()
    }
    save_db()
    bot.send_message(message.chat.id, f"✅ Вы положили *{format_number(amount)} LS* под {5}% на {days} дней. Каждый день сумма будет расти. По окончании выдастся с процентами.")

# === ФОНОВАЯ РАБОТА: ДЕПОЗИТЫ, АРЕНДА ===
def background_worker():
    while True:
        now = now_moscow()
        user_keys = list(users.keys())
        for uid in user_keys:
            try:
                u = users[uid]
            except KeyError:
                continue
            # депозиты
            dep = u.get('bank_deposit')
            if dep and dep['amount'] > 0 and dep['days_left'] > 0:
                last_update = dep.get('last_update')
                if last_update:
                    try:
                        last = datetime.fromisoformat(last_update)
                        days_passed = (now - last).days
                    except:
                        days_passed = 0
                else:
                    days_passed = 0
                    dep['last_update'] = now.isoformat()
                if days_passed > 0:
                    days_to_process = min(days_passed, dep['days_left'])
                    for _ in range(days_to_process):
                        interest = int(dep['amount'] * dep['percent'] / 100)
                        dep['amount'] += interest
                    dep['days_left'] = max(0, dep['days_left'] - days_passed)
                    dep['last_update'] = now.isoformat()
                    if dep['days_left'] <= 0:
                        u['balance_ls'] += dep['amount']
                        try:
                            bot.send_message(int(uid), f"🏦 Ваш депозит завершён! Вы получили *{format_number(dep['amount'])}* LS (с процентами)")
                        except:
                            pass
                        dep['amount'] = 0
                        dep['days_left'] = 0
                    save_db()
            # аренда
            rent = u.get('rental_car')
            if rent and 'expires' in rent:
                try:
                    if now > datetime.fromisoformat(rent['expires']):
                        u['rental_car'] = None
                        save_db()
                        try:
                            bot.send_message(int(uid), "🚗 Срок аренды истёк. Машина возвращена.")
                        except:
                            pass
                except:
                    pass
        time.sleep(60)

threading.Thread(target=background_worker, daemon=True).start()

# === КОНТЕЙНЕРЫ ===
@bot.message_handler(func=lambda m: m.text == "🎁 Контейнер")
def container(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    now = now_moscow()
    if not (now.hour == 15 and 0 <= now.minute <= 15):
        bot.send_message(message.chat.id, "⏳ Контейнеры доступны только с *15:00 до 15:15* по МСК каждый день.")
        return
    container_date = user.get('container_date')
    if user.get('container_claimed') and container_date:
        try:
            if now.date() == datetime.fromisoformat(container_date).date():
                bot.send_message(message.chat.id, "❌ Вы уже получили контейнер сегодня. Ждите завтра.")
                return
        except:
            pass
    prize_type = random.choice(["ls", "obf"])
    if prize_type == "ls":
        amount = random.randint(100_000, 750_000)
        user['balance_ls'] += amount
        bot.send_message(message.chat.id, f"🎁 *Контейнер открыт!* Вы получили *{format_number(amount)} LS*")
    else:
        amount = random.randint(100, 1000)
        user['balance_obf'] += amount
        bot.send_message(message.chat.id, f"🎁 *Контейнер открыт!* Вы получили *{amount} ОБФ*")
    user['container_claimed'] = True
    user['container_date'] = now.isoformat()
    save_db()

# === ПРОМОКОДЫ (админ) ===
try:
    with open('promocodes.json', 'r', encoding='utf-8') as f:
        promocodes = json.load(f)
except:
    promocodes = {}

@bot.message_handler(commands=['промик'])
def create_promo(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    if not user.get('admin', False):
        bot.send_message(message.chat.id, "⛔ Только для админов")
        return
    try:
        parts = message.text.split()
        amount = int(parts[1])
        uses = int(parts[2])
        name = parts[3]
    except:
        bot.send_message(message.chat.id, "❌ Используйте: `/промик [сумма] [кол-во активаций] [название]`")
        return
    code = name.upper()
    promocodes[code] = {"amount": amount, "uses_left": uses}
    with open('promocodes.json', 'w', encoding='utf-8') as f:
        json.dump(promocodes, f, indent=4, ensure_ascii=False)
    bot.send_message(message.chat.id, f"✅ Промокод *{code}* создан на {amount} LS, активаций: {uses}")

@bot.message_handler(commands=['промо'])
def use_promo(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    try:
        code = message.text.split()[1].upper()
    except:
        bot.send_message(message.chat.id, "❌ Используйте: `промо [код]`")
        return
    if code not in promocodes:
        bot.send_message(message.chat.id, "❌ Неверный промокод")
        return
    promo = promocodes[code]
    if promo['uses_left'] <= 0:
        bot.send_message(message.chat.id, "❌ Промокод уже использован")
        return
    user['balance_ls'] += promo['amount']
    promo['uses_left'] -= 1
    if promo['uses_left'] == 0:
        del promocodes[code]
    with open('promocodes.json', 'w', encoding='utf-8') as f:
        json.dump(promocodes, f, indent=4, ensure_ascii=False)
    save_db()
    bot.send_message(message.chat.id, f"✅ Промокод активирован! Вы получили *{format_number(promo['amount'])} LS*")

# === АДМИН-ПАНЕЛЬ ===
@bot.message_handler(commands=['admin'])
def admin_panel(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    if message.text == f"/admin {ADMIN_PASSWORD}":
        user['admin'] = True
        save_db()
        keyboard = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
        keyboard.add(KeyboardButton('💰 Выдать LS'), KeyboardButton('💸 Забрать LS'))
        keyboard.add(KeyboardButton('🎁 Выдать ОБФ'), KeyboardButton('🚫 Разбан'))
        keyboard.add(KeyboardButton('🔇 Мут'), KeyboardButton('🔨 Бан'))
        keyboard.add(KeyboardButton('🏷️ Создать промокод'))
        bot.send_message(message.chat.id, "✅ Админ-панель активирована", reply_markup=keyboard)
    else:
        bot.send_message(message.chat.id, "⛔ Неверный пароль.")

@bot.message_handler(func=lambda m: m.text in ["💰 Выдать LS", "💸 Забрать LS", "🎁 Выдать ОБФ", "🔇 Мут", "🔨 Бан", "🚫 Разбан", "🏷️ Создать промокод"])
def admin_actions(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    if not user.get('admin', False):
        return
    if message.text == "💰 Выдать LS":
        bot.send_message(message.chat.id, "Ответьте на сообщение пользователя и напишите: `выдать ls [сумма]`")
    elif message.text == "💸 Забрать LS":
        bot.send_message(message.chat.id, "Ответьте: `забрать ls [сумма]`")
    elif message.text == "🎁 Выдать ОБФ":
        bot.send_message(message.chat.id, "Ответьте: `выдать обф [сумма]`")
    elif message.text == "🔇 Мут":
        bot.send_message(message.chat.id, "Ответьте: `мут`")
    elif message.text == "🔨 Бан":
        bot.send_message(message.chat.id, "Ответьте: `бан`")
    elif message.text == "🚫 Разбан":
        bot.send_message(message.chat.id, "Ответьте: `разбан`")
    elif message.text == "🏷️ Создать промокод":
        bot.send_message(message.chat.id, "Напишите: `/промик [сумма] [кол-во] [название]`")

@bot.message_handler(func=lambda m: m.reply_to_message and m.text.startswith(("выдать ls", "забрать ls", "выдать обф", "мут", "бан", "разбан")))
def exec_admin(message):
    admin_id = message.from_user.id
    admin_user = get_user(admin_id)
    if not admin_user.get('admin', False):
        return
    target_id = message.reply_to_message.from_user.id
    target = get_user(target_id)
    cmd = message.text.split()
    if cmd[0] == "выдать" and cmd[1] == "ls":
        amount = int(cmd[2])
        target['balance_ls'] += amount
        save_db()
        bot.send_message(message.chat.id, f"✅ Выдано {format_number(amount)} LS игроку id{target_id}")
    elif cmd[0] == "забрать" and cmd[1] == "ls":
        amount = int(cmd[2])
        target['balance_ls'] = max(0, target['balance_ls'] - amount)
        save_db()
        bot.send_message(message.chat.id, f"✅ Забрано {format_number(amount)} LS у id{target_id}")
    elif cmd[0] == "выдать" and cmd[1] == "обф":
        amount = int(cmd[2])
        target['balance_obf'] += amount
        save_db()
        bot.send_message(message.chat.id, f"✅ Выдано {amount} ОБФ игроку id{target_id}")
    elif cmd[0] == "мут":
        target['muted'] = True
        save_db()
        bot.send_message(message.chat.id, f"🔇 Игрок id{target_id} замьючен")
    elif cmd[0] == "бан":
        target['banned'] = True
        save_db()
        bot.send_message(message.chat.id, f"🔨 Игрок id{target_id} забанен")
    elif cmd[0] == "разбан":
        target['banned'] = False
        save_db()
        bot.send_message(message.chat.id, f"✅ Игрок id{target_id} разбанен")

# === ОСТАЛЬНЫЕ МЕНЮ ===
@bot.message_handler(func=lambda m: m.text == "🛒 Донат")
def donate_menu_handler(message):
    bot.send_message(message.chat.id, "🛒 *ДОНАТ-МЕНЮ*", reply_markup=donate_menu())

@bot.message_handler(func=lambda m: m.text == "💎 VIP STATUS")
def vip_menu(message):
    keyboard = InlineKeyboardMarkup(row_width=1)
    keyboard.add(InlineKeyboardButton("🥈 Silver (1 день) - 150 ОБФ", callback_data="vip_silver"))
    keyboard.add(InlineKeyboardButton("🥇 Gold (7 дней) - 500 ОБФ", callback_data="vip_gold"))
    keyboard.add(InlineKeyboardButton("👑 Premium (30 дней) - 1500 ОБФ", callback_data="vip_premium"))
    bot.send_message(message.chat.id, "💎 *ВЫБЕРИ VIP-СТАТУС:*", reply_markup=keyboard)

@bot.message_handler(func=lambda m: m.text == "💎 VIP-Привилегии")
def vip_privileges(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    check_vip_expired(user_id)
    if user['vip'] == "Нет":
        bot.send_message(message.chat.id, "У вас нет VIP-статуса. Купите в донат-меню.")
        return
    until = user.get('vip_until', 'неизвестно')
    try:
        date_str = datetime.fromisoformat(until).strftime("%d.%m.%Y %H:%M")
    except:
        date_str = until
    text = f"💎 *Ваш VIP-статус:* {user['vip']}\n⏳ Действует до: {date_str}\n\nПреимущества:\n• Увеличенный выигрыш в играх\n• ..."
    bot.send_message(message.chat.id, text)

@bot.callback_query_handler(func=lambda call: call.data.startswith("vip_"))
def buy_vip(call):
    user_id = call.from_user.id
    user = get_user(user_id)
    level = call.data.split("_")[1]
    costs = {"silver": 150, "gold": 500, "premium": 1500}
    days = {"silver": 1, "gold": 7, "premium": 30}
    if user['balance_obf'] < costs[level]:
        bot.answer_callback_query(call.id, "Недостаточно ОБФ")
        return
    user['balance_obf'] -= costs[level]
    user['vip'] = level.capitalize()
    user['vip_until'] = (now_moscow() + timedelta(days=days[level])).isoformat()
    save_db()
    bot.answer_callback_query(call.id, f"VIP {level.capitalize()} куплен!")
    bot.send_message(call.message.chat.id, f"✅ Вы купили *VIP {level.capitalize()}* на {days[level]} дней!")

@bot.message_handler(func=lambda m: m.text == "⚔️ КОМАНДЫ")
def commands_shop(message):
    keyboard = InlineKeyboardMarkup(row_width=1)
    keyboard.add(InlineKeyboardButton("📢 Раздача (300 ОБФ)", callback_data="buy_razdacha"))
    keyboard.add(InlineKeyboardButton("🔍 Чек (250 ОБФ)", callback_data="buy_check"))
    keyboard.add(InlineKeyboardButton("🥷 Вор (1000 ОБФ)", callback_data="buy_vor"))
    bot.send_message(message.chat.id, "⚔️ *ПОКУПКА КОМАНД:*", reply_markup=keyboard)

@bot.callback_query_handler(func=lambda call: call.data.startswith("buy_"))
def buy_command(call):
    user_id = call.from_user.id
    user = get_user(user_id)
    cmd = call.data.split("_")[1]
    prices = {"razdacha": 300, "check": 250, "vor": 1000}
    if user['balance_obf'] < prices[cmd]:
        bot.answer_callback_query(call.id, "Недостаточно ОБФ")
        return
    user['balance_obf'] -= prices[cmd]
    if cmd == "razdacha":
        user['razdacha_cmd'] = True
    elif cmd == "check":
        user['check_cmd'] = True
    elif cmd == "vor":
        user['vor_cmd'] = True
    save_db()
    bot.answer_callback_query(call.id, f"Команда {cmd} куплена!")
    bot.send_message(call.message.chat.id, f"✅ Вы купили команду *{cmd}*!")

# === ИНВЕНТАРЬ ===
@bot.message_handler(func=lambda m: m.text == "📦 Инвентарь")
def inventory(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    text = "*📦 Ваш инвентарь:*\n"
    plates = user.get('car_plates', [])
    if plates:
        text += "🔢 *Номера:* " + ", ".join(plates) + "\n"
    if user.get('check_cmd'): text += "🔍 Чек (команда)\n"
    if user.get('vor_cmd'): text += "🥷 Вор (команда)\n"
    if user.get('razdacha_cmd'): text += "📢 Раздача (команда)\n"
    text += "\nОстальное в разработке."
    bot.send_message(message.chat.id, text)

# === ЗАПУСК ===
if __name__ == "__main__":
    print("✅ Бот успешно запущен и работает в Telegram!")
    bot.infinity_polling()