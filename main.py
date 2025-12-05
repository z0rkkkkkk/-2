import telebot
import requests
import urllib.parse
from googletrans import Translator, LANGUAGES


TOKEN = "7661439829:AAE7JliCvzYgZ7JSHRmAmKA28noe0p5o8No"

API_KEY = "AIzaSyDZhVF8fbgtNd9fdwBkUn5_FE_0iRnqnUQ"

bot = telebot.TeleBot(TOKEN)

translator = Translator()

def main_menu():
    kb = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add("🔍 Найти книгу", "📝 Заметки")
    kb.add("ℹ️ Инфо", "❓ Помощь")
    return kb

user_notes = {}  # { user_id : ["заметка1", "заметка2"] }

# ---------- ПОИСК КНИГ ----------
def search_books_api(query):
    url = f"https://www.googleapis.com/books/v1/volumes?q={urllib.parse.quote(query)}&key={API_KEY}&maxResults=20"
    try:
        response = requests.get(url, timeout=10)
        return response.json().get('items', [])
    except:
        return []

@bot.message_handler(commands=['start'])
def start(message):
    bot.send_message(
        message.chat.id,
        "👋 Привет! Я бот для поиска книг и заметок.\n\n"
        "Выбери действие ниже 👇",
        reply_markup=main_menu()
    )

@bot.message_handler(commands=['help'])
def help_cmd(message):
    bot.send_message(
        message.chat.id,
        "❓ *Команды доступные в боте:*\n\n"
        "/start — перезапуск меню\n"
        "/help — помощь\n"
        "/info — информация о боте\n"
        "/notes — показать заметки\n"
        "/addnote текст — добавить заметку\n"
        "/delnote номер — удалить заметку\n",
        parse_mode="Markdown",
        reply_markup=main_menu()
    )

@bot.message_handler(commands=['info'])
def info_cmd(message):
    bot.send_message(
        message.chat.id,
        "ℹ️ *Информация о боте*\n\n"
        "Этот бот умеет:\n"
        "• искать книги по названию;\n"
        "• находить варианты даже с ошибками;\n"
        "• переводить запросы на английский для расширенного поиска;\n"
        "• сохранять личные заметки пользователя.\n\n"
        "Работает быстро и удобно 😉",
        parse_mode="Markdown",
        reply_markup=main_menu()
    )

@bot.message_handler(commands=['notes'])
def show_notes(message):
    uid = message.from_user.id
    notes = user_notes.get(uid, [])

    if not notes:
        bot.send_message(uid, "📭 У тебя нет заметок.", reply_markup=main_menu())
    else:
        text = "📝 *Твои заметки:*\n\n"
        for i, n in enumerate(notes, 1):
            text += f"{i}. {n}\n"
        bot.send_message(uid, text, parse_mode="Markdown", reply_markup=main_menu())

@bot.message_handler(commands=['addnote'])
def add_note(message):
    uid = message.from_user.id
    text = message.text.replace("/addnote", "").strip()

    if not text:
        bot.reply_to(message, "Используй так: /addnote твоя заметка")
        return

    user_notes.setdefault(uid, []).append(text)
    bot.reply_to(message, f"Добавил заметку: {text}", reply_markup=main_menu())

@bot.message_handler(commands=['delnote'])
def delete_note(message):
    uid = message.from_user.id
    notes = user_notes.get(uid, [])
    num_str = message.text.replace("/delnote", "").strip()

    if not num_str.isdigit():
        bot.reply_to(message, "Напиши номер заметки: /delnote 2")
        return

    num = int(num_str)

    if num < 1 or num > len(notes):
        bot.reply_to(message, "Такой заметки нет.")
        return

    removed = notes.pop(num - 1)
    bot.reply_to(message, f"Удалил заметку: {removed}", reply_markup=main_menu())

@bot.message_handler(func=lambda m: m.text == "📝 Заметки")
def kb_notes(message):
    show_notes(message)

@bot.message_handler(func=lambda m: m.text == "❓ Помощь")
def kb_help(message):
    help_cmd(message)

@bot.message_handler(func=lambda m: m.text == "ℹ️ Инфо")
def kb_info(message):
    info_cmd(message)

@bot.message_handler(func=lambda m: m.text == "🔍 Найти книгу")
def kb_search(message):
    bot.send_message(message.chat.id, "Введи название книги 📚")

# ---------- ПОИСК КНИГ ----------
@bot.message_handler(func=lambda message: True)
def handle_search(message):
    text = message.text.strip()

    if text in ["🔍 Найти книгу", "📝 Заметки", "ℹ️ Инфо", "❓ Помощь"]:
        return

    if text.startswith("/"):
        return

    if len(text) < 2:
        bot.reply_to(message, "Пиши подлиннее 😉")
        return

    bot.reply_to(message, f"Ищу книгу '{text}'...")

    books = search_books_api(f'intitle:"{text}"')
    if len(books) < 3:
        books += search_books_api(text)

    try:
        eng = translator.translate(text, dest="en").text
        if eng.lower() != text.lower():
            books += search_books_api(f'intitle:"{eng}"')
    except:
        pass

    seen = set()
    unique = []
    for b in books:
        if b["id"] in seen:
            continue
        info = b.get("volumeInfo", {})
        if not info.get("title"):
            continue
        seen.add(b["id"])
        unique.append(info)
        if len(unique) >= 5:
            break

    if not unique:
        bot.reply_to(message, "Ничего не нашёл 😕 Попробуй написать точнее.")
        return

    for book in unique:
        title = book.get("title", "Без названия")
        authors = ', '.join(book.get("authors", ["Неизвестен"]))
        year = book.get("publishedDate", "")[:4]
        desc = (book.get("description", "Нет описания")[:200] + "...").strip()
        link = book.get("infoLink", "")

        caption = f"*{title}*\n✍️ {authors}\n📅 {year}\n\n{desc}\n\n[Открыть]({link})"

        kb = telebot.types.InlineKeyboardMarkup()
        kb.add(telebot.types.InlineKeyboardButton("Читать", url=link))

        img = book.get("imageLinks", {}).get("thumbnail")

        if img:
            img = img.replace("http://", "https://")
            try:
                bot.send_photo(
                    message.chat.id,
                    img,
                    caption=caption,
                    parse_mode="Markdown",
                    reply_markup=kb
                )
                continue
            except:
                pass

        bot.send_message(message.chat.id, caption, parse_mode="Markdown", reply_markup=kb)

if __name__ == "__main__":
    print("Бот запущен!")
    bot.polling(none_stop=True)