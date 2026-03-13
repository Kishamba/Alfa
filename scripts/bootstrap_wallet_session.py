from __future__ import annotations

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Bootstrap a persistent Playwright browser profile for wallet-aware quest automation."
    )
    parser.add_argument(
        "--user-data-dir",
        default="playwright_profiles/man",
        help="Path to the persistent Chromium profile directory.",
    )
    parser.add_argument(
        "--url",
        default="https://galxe.com",
        help="Initial URL to open for manual login and wallet connection.",
    )
    parser.add_argument(
        "--headed",
        action="store_true",
        help="Launch the browser in headed mode. Use this for manual login.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    user_data_dir = Path(args.user_data_dir).expanduser().resolve()
    user_data_dir.mkdir(parents=True, exist_ok=True)

    print(f"Opening persistent browser profile: {user_data_dir}")
    print(f"Target URL: {args.url}")
    print("Manual bootstrap steps:")
    print("1. Sign in to the target platform.")
    print("2. Connect the hot MetaMask wallet if available in this browser profile.")
    print("3. Complete any human verification that appears.")
    print("4. Return to this terminal and press Enter to save the session.")

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(user_data_dir),
            headless=not args.headed,
            viewport={"width": 1440, "height": 980},
        )
        page = context.new_page()
        page.goto(args.url, wait_until="domcontentloaded", timeout=60000)
        input("Press Enter after the session is authenticated and ready...")
        cookies_count = len(context.cookies())
        context.close()

    print("Persistent profile saved.")
    print(f"Stored profile path: {user_data_dir}")
    print(f"Captured cookies: {cookies_count}")
    print("Next step: set PLAYWRIGHT_USER_DATA_DIR to this path and enable QUEST_LIVE_MODE when ready.")


if __name__ == "__main__":
    main()
