import json
import os
import requests

# Получаем токен из переменных окружения
BOT_TOKEN = os.environ.get("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не установлен в переменных окружения")

TELEGRAM_URL = f"https://api.telegram.org/bot{BOT_TOKEN}/"

def handler(event, context):
    # Проверяем метод запроса
    if event["httpMethod"] != "POST":
        return {
            "statusCode": 405,
            "body": json.dumps({"error": "Method not allowed"})
        }

    try:
        # Парсим JSON от Telegram
        update = json.loads(event["body"])

        # Извлекаем данные о сообщении
        if "message" in update and "text" in update["message"]:
            chat_id = update["message"]["chat"]["id"]
            text = update["message"]["text"]

            # Отправляем ответ (эхо‑бот)
            send_message(chat_id, f"Эхо: {text}")

        return {
            "statusCode": 200,
            "body": json.dumps({"status": "ok"})
        }
    except Exception as e:
        print(f"Ошибка обработки: {e}")
        return {
            "statusCode": 500,
            "body": json.dumps({"error": str(e)})
        }

def send_message(chat_id, text):
    """Отправляет сообщение через Telegram API"""
    url = TELEGRAM_URL + "sendMessage"
    payload = {"chat_id": chat_id, "text": text}
    requests.post(url, json=payload)
