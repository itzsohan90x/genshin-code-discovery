
import os
import re
import json
import urllib.request
import urllib.error
from datetime import datetime, timezone

WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")

SOURCE_URL = "https://genshin.hoyoverse.com/en/gift"
DATA_FILE = "known_codes.json"


def load_known_codes():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            return set(json.load(file))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()


def save_known_codes(codes):
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(sorted(codes), file, indent=2)


def fetch_page(url):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 GenshinCodeDiscovery/1.0"
        }
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as error:
        print(f"Source page error: HTTP {error.code}")
        raise


def discover_codes():
    print("Checking the source page...")
    html = fetch_page(SOURCE_URL)

    candidates = set(
        re.findall(r"\b[A-Z0-9]{8,16}\b", html.upper())
    )

    excluded = {"GENSHINIMPACT", "HOYOVERSE", "REDEMPTION"}
    return candidates - excluded


def send_discord_alert(code):
    if not WEBHOOK_URL:
        raise RuntimeError("DISCORD_WEBHOOK_URL secret is missing.")

    message = {
        "content": (
            "🎁 **New Genshin code candidate discovered!**\n"
            f"```{code}```\n"
            "⚠️ This candidate is not verified yet.\n"
            f"Source: {SOURCE_URL}"
        )
    }

    data = json.dumps(message).encode("utf-8")

    request = urllib.request.Request(
        WEBHOOK_URL,
        data=data,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "GenshinCodeDiscovery/1.0"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            print(f"Discord response: {response.status}")

    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        print(f"Discord rejected the webhook: HTTP {error.code}")
        print(f"Discord response details: {details}")
        raise

    except urllib.error.URLError as error:
        print(f"Connection error: {error}")
        raise


def main():
    print("Genshin Code Discovery started.")
    print("Time:", datetime.now(timezone.utc).isoformat())

    known_codes = load_known_codes()
    discovered_codes = discover_codes()

    new_codes = discovered_codes - known_codes

    if not new_codes:
        print("No new code candidates found.")
        return

    for code in sorted(new_codes):
        print("New candidate:", code)

        send_discord_alert(code)
        known_codes.add(code)

    save_known_codes(known_codes)

    print("Finished successfully.")


if __name__ == "__main__":
    main()
