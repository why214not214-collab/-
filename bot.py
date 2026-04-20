import telebot
import json
from datetime import datetime, timedelta
import os

bot = telebot.TeleBot("8681553569:AAH8ptASkoohuDqINz8mc2vHqmUWnwoEVTM")

ADMIN_ID = 7184044863

# ================= ХРАНИЛИЩЕ =================
appointments = {}                    # Записи пользователей
available_slots = {}                 # Свободные слоты: {"25.04.2026": ["10:00", "11:00", ...]}

# Загрузка слотов из файла
def load_slots():
    global available_slots
    if os.path.exists("slots.json"):
        try:
            with open("slots.json", "r", encoding="utf-8") as f:
                available_slots = json.load(f)
        except:
            available_slots = {}
    else:
        available_slots = {}

# Сохранение слотов в файл
def save_slots():
    with open("slots.json", "w", encoding="utf-8") as f:
        json.dump(available_slots, f, ensure_ascii=False, indent=2)

load_slots()  # Загружаем при запуске

# ================= ОСНОВНЫЕ ФУНКЦИИ =================
def main_menu(chat_id):
    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=1)
    markup.add("📅 Записаться на консультацию")
    markup.add("📋 Мои записи")
    bot.send_message(chat_id, "Главное меню 👇", reply_markup=markup)

@bot.message_handler(commands=['start'])
def start(message):
    bot.send_message(message.chat.id, "👋 Добро пожаловать!")
    main_menu(message.chat.id)

# ================= ЗАПИСЬ =================
@bot.message_handler(func=lambda m: m.text == "📅 Записаться на консультацию")
def choose_service(message):
    markup = telebot.types.InlineKeyboardMarkup(row_width=1)
    markup.add(telebot.types.InlineKeyboardButton("🖥 IT-консультация", callback_data="service_it"))
    markup.add(telebot.types.InlineKeyboardButton("💼 Бизнес-консультация", callback_data="service_business"))
    markup.add(telebot.types.InlineKeyboardButton("🧘 Личная консультация", callback_data="service_personal"))
    
    bot.send_message(message.chat.id, "Выберите вид консультации:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    chat_id = call.message.chat.id
    data = call.data

    if data.startswith("service_"):
        service = data.replace("service_", "")
        appointments[chat_id] = {"service": service}
        show_available_dates(chat_id, call.message.message_id)

    elif data.startswith("date_"):
        date_str = data.replace("date_", "")
        appointments[chat_id]["date"] = date_str
        show_available_times(chat_id, date_str, call.message.message_id)

    elif data.startswith("time_"):
        time_str = data.replace("time_", "")
        date_str = appointments[chat_id]["date"]
        
        # Убираем занятое время из доступных
        if date_str in available_slots and time_str in available_slots[date_str]:
            available_slots[date_str].remove(time_str)
            if not available_slots[date_str]:  # если слотов на день не осталось
                del available_slots[date_str]
            save_slots()

        # Сохраняем запись
        appointments[chat_id]["time"] = time_str

        # Уведомление админу
        app = appointments[chat_id]
        admin_text = f"🔔 <b>НОВАЯ ЗАПИСЬ</b>\n\n" \
                     f"Услуга: {app['service']}\n" \
                     f"Дата: {date_str}\n" \
                     f"Время: {time_str}\n" \
                     f"ID: {chat_id}"
        
        bot.send_message(ADMIN_ID, admin_text, parse_mode="HTML")

        bot.edit_message_text(f"✅ Запись подтверждена!\n\n"
                              f"📅 Дата: {date_str}\n"
                              f"🕒 Время: {time_str}\n"
                              f"🔹 {app['service']}", 
                              chat_id, call.message.message_id)
        main_menu(chat_id)

def show_available_dates(chat_id, message_id):
    markup = telebot.types.InlineKeyboardMarkup(row_width=3)
    today = datetime.now()
    for i in range(14):   # 2 недели вперёд
        date = today + timedelta(days=i)
        date_str = date.strftime("%d.%m.%Y")
        # Показываем дату только если есть свободные слоты
        if date_str not in available_slots or len(available_slots[date_str]) > 0:
            markup.add(telebot.types.InlineKeyboardButton(date_str, callback_data=f"date_{date_str}"))
    
    bot.edit_message_text("Выберите дату:", chat_id, message_id, reply_markup=markup)

def show_available_times(chat_id, date_str, message_id):
    markup = telebot.types.InlineKeyboardMarkup(row_width=3)
    
    # Если на эту дату ещё нет слотов — создаём стандартные
    if date_str not in available_slots:
        available_slots[date_str] = ["10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "16:00", "17:00", "18:00"]
        save_slots()

    times = available_slots[date_str]

    for t in times:
        markup.add(telebot.types.InlineKeyboardButton(t, callback_data=f"time_{t}"))
    
    if not times:
        bot.edit_message_text("На эту дату все слоты заняты 😔", chat_id, message_id)
        return

    bot.edit_message_text(f"📅 Дата: {date_str}\nВыберите свободное время:", 
                         chat_id, message_id, reply_markup=markup)

# Мои записи
@bot.message_handler(func=lambda m: m.text == "📋 Мои записи")
def show_my_appointments(message):
    chat_id = message.chat.id
    if chat_id in appointments and "time" in appointments[chat_id]:
        app = appointments[chat_id]
        bot.send_message(chat_id, f"📌 Ваша запись:\n\n"
                                  f"Услуга: {app.get('service','—')}\n"
                                  f"Дата: {app.get('date','—')}\n"
                                  f"Время: {app.get('time','—')}")
    else:
        bot.send_message(chat_id, "У вас пока нет записей.")

bot.infinity_polling()
print("✅ Бот запущен! Слоты загружены.")