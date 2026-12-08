import html
import requests


def send_notice_reminder(bot_token: str, chat_id: str, title: str, notice_url: str) -> None:
    safe_title = html.escape(title)
    safe_url = html.escape(notice_url)
    text = f"🔔 <b>Notun Notice Reminder</b>\n\n📌 {safe_title}\n🔗 <a href=\"{safe_url}\">Notice Dekhun</a>"

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    resp = requests.post(
        url,
        json={
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": False,
        },
        timeout=30,
    )
    resp.raise_for_status()
