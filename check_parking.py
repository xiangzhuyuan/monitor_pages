import requests
from bs4 import BeautifulSoup
import re
import json
import os
from pathlib import Path

URL = "https://www.narita-airport.jp/ja/access/parking/"
STATE_FILE = Path("state.json")
BARK_KEY = os.getenv("BARK_KEY")


def send_bark_notification(title, body):
    if not BARK_KEY:
        raise RuntimeError("BARK_KEY environment variable is not set")

    response = requests.post(
        "https://api.day.app/push",
        json={
            "device_key": BARK_KEY,
            "title": title,
            "body": body,
            "group": "monitor_pages",
        },
        timeout=5,
    )
    response.raise_for_status()


def load_last_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {}


def save_state(state):
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False))


def get_p5_status():
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(URL, headers=headers, timeout=10)
    r.raise_for_status()

    soup = BeautifulSoup(r.text, "html.parser")
    divs = soup.find_all("div", class_=lambda x: x and x.startswith("styles_p"))

    for div in divs:
        class_name = " ".join(div.get("class", []))
        match = re.search(r'styles_(p\d+)-module', class_name)
        if match and match.group(1).lower() == "p5":
            bubble = div.find("div", class_=lambda x: x and "bubble" in x)
            if bubble:
                return bubble.get_text(strip=True)

    return None


def notify():
    repository = os.getenv("GITHUB_REPOSITORY", "xiangzhuyuan/monitor_pages")
    workflow = os.getenv("GITHUB_WORKFLOW", "parking-check")
    send_bark_notification(
        "成田停车",
        f"Source: {repository} / {workflow}\nP5空车了",
    )


def main():
    status = get_p5_status()
    print("Current P5:", status)

    if not status:
        print("Failed to get P5 status")
        return

    last_state = load_last_state()
    last_p5 = last_state.get("p5")

    print(f"Last: {last_p5}, Now: {status}")

    # 只有状态变化才处理
    if last_p5 != status:
        print("Status changed")

        if status == "空車":
            notify()
            print("Notification sent.")

        save_state({"p5": status})
    else:
        print("No change, no notification.")


if __name__ == "__main__":
    main()
