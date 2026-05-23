import telebot
import requests
import os
from bs4 import BeautifulSoup
import threading
import time 
# ================== НАЛАШТУВАННЯ ==================
TOKEN = "8057748698:AAE_8v9-c_luc280tC0iHlyzdN4IS-VforI"
bot = telebot.TeleBot(TOKEN)
active_chats = set()
URL = "https://www.radiosvoboda.org/z/630"
FILE_SENT_NEWS = "sent_news.txt"
# ================== РОБОТА З ФАЙЛОМ ==================
def load_sent_news():
    """
    Зчитуємо з файлу всі посилання на новини,
    які вже були надіслані користувачу
    """
    if not os.path.exists(FILE_SENT_NEWS):
        return set()
    with open(FILE_SENT_NEWS, "r", encoding="utf-8") as file:
        return {line.strip() for line in file}
def save_sent_news(link):
    """
    Зберігаємо нове посилання,
    щоб не надсилати новину повторно
    """
    with open(FILE_SENT_NEWS, "a", encoding="utf-8") as file:
        file.write(link + "\n")
# ================== ПАРСИНГ ОДНІЄЇ НОВИНИ ==================
def get_news_content(link):
    """
    Отримуємо заголовок, текст та картинки новини
    за її посиланням
    """
    response = requests.get(link)
    if response.status_code != 200:
        return None
    soup = BeautifulSoup(response.text, "html.parser")
    # Заголовок
    title_tag = soup.find("h1")
    title = title_tag.get_text(strip=True) if title_tag else "Без заголовка"
    # Текст новини
    paragraphs = soup.select("article.col-lg-8 p")
    text = "\n".join(p.get_text(strip=True) for p in paragraphs)
    # Картинки
    images = []
    for img in soup.select("article.col-lg-8 img"):
        src = img.get("src")
        if src:
            if not src.startswith("http"):
                src = "https://kbpz.kntu.kr.ua" + src
            images.append(src)
    return {
        "title": title,
        "text": text,
        "images": images,
        "link": link
    }
# ================== ОТРИМАННЯ СПИСКУ НОВИН ==================
def get_news():
    """
    Парсимо сторінку новин
    та отримуємо посилання на кілька останніх
    """
    response = requests.get(URL)
    if response.status_code != 200:
        return []
    soup = BeautifulSoup(response.text, "html.parser")
    news_list = []
    # Головна новина
    main_news = soup.find("article", class_="post-news-wide")
    if main_news:
        link = "https://kbpz.kntu.kr.ua" + main_news.find("a")["href"]
        content = get_news_content(link)
        if content:
            news_list.append(content)
    # Картки новин
    cards = soup.select("div.card.news-card")[:2]
    for card in cards:
        a_tag = card.find("a")
        if not a_tag:
            continue
        link = "https://kbpz.kntu.kr.ua" + a_tag["href"]
        content = get_news_content(link)
        if content:
            news_list.append(content)

    return news_list

# ================== НАДСИЛАННЯ НОВИН ==================

def send_news(message):
    """
    Надсилаємо лише ті новини,
    які ще не були відправлені
    """
    sent_news = load_sent_news()
    news_items = get_news()
    new_found = False
    for news in news_items:
        if news["link"] in sent_news:
            continue
        new_found = True
        # Текст повідомлення
        text = f"{news['title']}\n\n{news['text']}\n\n{news['link']}"
        bot.send_message(message.chat.id, text)
        # Картинки (по 3 за раз)
        for i in range(0, len(news["images"]), 3):
            media = [
                telebot.types.InputMediaPhoto(img)
                for img in news["images"][i:i+3]
            ]
            bot.send_media_group(message.chat.id, media)

        save_sent_news(news["link"])
    if not new_found:
        bot.send_message(message.chat.id, "Нових новин поки що немає 🙂")
             
def auto_news_checker():
    while True:
        print("Перевірка новин...")

        for chat_id in list(active_chats):
            # створюємо "фейкове" повідомлення
            class FakeMessage:
                def __init__(self, chat_id):
                    self.chat = type("Chat", (), {"id": chat_id})

            send_news(FakeMessage(chat_id))

        time.sleep(3600)  # 1 година

# ================== КОМАНДИ БОТА ==================

@bot.message_handler(commands=["start"])
def start(message):
    bot.send_message(
        message.chat.id,
        "Привіт! 📰 Я бот, який надсилає новини з сайту."
    )
@bot.message_handler(commands=["news"])
def news_command(message):
    send_news(message)
@bot.message_handler(commands=["help"])
def help_command(message):
    bot.send_message(
        message.chat.id,
        "/news — отримати останні новини"
    )
@bot.message_handler(commands=["start"])
def start(message):
    active_chats.add(message.chat.id)
    bot.send_message(
        message.chat.id,
        "Привіт! 📰 Я бот, який надсилає новини з сайту."
    )

# ================== ЗАПУСК ==================

print("Бот запущений ✅")

threading.Thread(target=auto_news_checker, daemon=True).start()

bot.infinity_polling()
