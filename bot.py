import os
import requests
from playwright.sync_api import sync_playwright

# ================= НАСТРОЙКИ =================
# Соберите адрес канала МЧС: https:// + max.ru + /id4345091888_gos
MAX_CHANNEL_URL = "https://max.ru/id4345091888_gos"
TG_BOT_TOKEN = os.environ.get("9264315832:AAGHrBM4cf2WQmBX_-en_FxCLQ0zriNR6jg")
TG_CHAT_ID = "1311426622"

ALARM_KEYWORDS = [
    "ракетная опасность",
    "ракетной опасности",
    "ракетную опасность",
    "опасность атаки бпла",
    "беспилотная опасность",
    "авиационная опасность",
    "внимание всем"
]

CANCEL_KEYWORDS = ["отбой"]

STOP_WORDS = [
    "учения",
    "памятка",
    "тренировка",
    "проверка систем",
    "тестирование",
    "правила поведения",
    "плановая проверка"
]

SEEN_FILE = "seen.txt"
# =============================================

def send_telegram(text: str):
    url = "https://" + "api.telegram.org" + "/bot" + TG_BOT_TOKEN + "/sendMessage"
    requests.post(
        url,
        json={"chat_id": TG_CHAT_ID, "text": text, "parse_mode": "HTML"},
        timeout=10
    )

def load_seen() -> set:
    if not os.path.exists(SEEN_FILE):
        return set()
    with open(SEEN_FILE, "r", encoding="utf-8") as f:
        return set(line.strip() for line in f if line.strip())

def save_seen(seen: set):
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        for item in list(seen)[-50:]:  # Храним последние 50 хешей
            f.write(f"{item}\n")

def check_message(text: str):
    text_lower = text.lower()
    if any(stop in text_lower for stop in STOP_WORDS):
        return

    if any(word in text_lower for word in ALARM_KEYWORDS):
        send_telegram(f"🚨 <b>ТРЕВОГА (Кировская область):</b>\n\n{text}")
        return

    if any(word in text_lower for word in CANCEL_KEYWORDS):
        if "ракетн" in text_lower or "бпла" in text_lower or "беспилотн" in text_lower:
            send_telegram(f"✅ <b>ОТБОЙ:</b>\n\n{text}")
            return

def main():
    seen = load_seen()
    is_first_run = len(seen) == 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        page = context.new_page()
        page.goto(MAX_CHANNEL_URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(2000)

        open_btn = page.get_by_text("Открыть в браузере")
        if open_btn.count() > 0:
            open_btn.first.click()
            page.wait_for_timeout(4000)

        elements = page.locator("div, article, p").all_inner_texts()
        posts = []
        for el in elements:
            clean_text = el.strip()
            if len(clean_text) > 25 and clean_text not in posts:
                posts.append(clean_text)

        for post in posts[-5:]:
            post_id = str(abs(hash(post)))
            if post_id not in seen:
                seen.add(post_id)
                if not is_first_run:
                    check_message(post)

        browser.close()

    save_seen(seen)
    if is_first_run:
        send_telegram("☁️ Бот запущен в GitHub Actions! Буду проверять канал каждые 5 минут.")

if __name__ == "__main__":
    main()
