import json
import os
import time
from scraper import create_session, fetch_notices
from telegram_sender import send_notice_reminder

DATA_FILE = "data/seen_notices.json"


def load_seen(path: str) -> list[str]:
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, list) else []


def save_seen(path: str, items: list[str]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


def main() -> None:
    bot_token = os.environ["BOT_TOKEN"].strip()
    chat_id = os.environ["CHANNEL_ID"].strip()
    notice_url = os.environ["NOTICE_URL"].strip()
    init_baseline = os.getenv("INIT_BASELINE", "false").strip().lower() == "true"

    seen_list = load_seen(DATA_FILE)
    seen_set = set(seen_list)

    session = create_session()
    all_notices = fetch_notices(notice_url, session=session)

    # প্রথমবার শুধু বর্তমান নোটিশগুলো বেসলাইন হিসেবে সেভ করতে চাইলে
    if init_baseline and not seen_list:
        for notice in reversed(all_notices):
            if notice["id"] not in seen_set:
                seen_list.append(notice["id"])
                seen_set.add(notice["id"])
        save_seen(DATA_FILE, seen_list)
        print(f"Baseline initialized with {len(seen_list)} notice(s). No messages sent.")
        return

    new_notices = [n for n in all_notices if n["id"] not in seen_set]

    if not new_notices:
        print("No new notices found.")
        return

    posted_count = 0

    for notice in reversed(new_notices):
        title = notice["title"]
        notice_link = notice["url"]

        print(f"Sending reminder: {title}")
        try:
            send_notice_reminder(bot_token, chat_id, title, notice_link)
            seen_list.append(notice["id"])
            seen_set.add(notice["id"])
            posted_count += 1
            time.sleep(1.5)
        except Exception as e:
            print(f"Failed to send reminder '{title}': {e}")

    save_seen(DATA_FILE, seen_list)
    print(f"Sent {posted_count} of {len(new_notices)} new notice reminder(s).")


if __name__ == "__main__":
    main()
