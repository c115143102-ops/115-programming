"""免座標 Tetris bot：開啟 play.tetris.com 並啟用網站內建 AI。"""

import sys
import time

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("此 Python 環境尚未安裝 Playwright。請在 iem_python 環境執行：")
    print("  python -m pip install playwright")
    print("  python -m playwright install chromium")
    raise SystemExit(1)


GAME_URL = "https://play.tetris.com/"
GAME_FRAME = 'iframe[name="tetris-game-iframe"]'


def start_bot(check_only=False):
    """連接遊戲 iframe；不讀取螢幕，也不需要設定任何座標。"""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=False)
        page = browser.new_page(viewport={"width": 1280, "height": 900})

        try:
            print("正在開啟 Tetris……", flush=True)
            page.goto(GAME_URL, wait_until="domcontentloaded")
            page.locator(GAME_FRAME).wait_for(timeout=60_000)

            game = page.frame(name="tetris-game-iframe")
            if game is None:
                raise RuntimeError("找不到遊戲 iframe，請確認 play.tetris.com 可以正常開啟。")

            print("正在等待遊戲載入……", flush=True)
            game.wait_for_function(
                "() => window.mBPSApp && "
                "typeof window.mBPSApp.setIsAIAutoModeOn === 'function'",
                timeout=60_000,
            )

            if check_only:
                print("檢查成功：已找到遊戲與內建 AI。")
                return

            enabled = game.evaluate(
                "() => {"
                "  window.mBPSApp.setIsAIAutoModeOn(true);"
                "  return window.mBPSApp.getIsAIAutoModeOn();"
                "}"
            )
            if not enabled:
                raise RuntimeError("無法啟用遊戲內建 AI。")

            canvas = game.locator("#GameCanvas")
            canvas.wait_for(state="visible", timeout=30_000)
            # 由 Playwright 將 Enter 送給遊戲畫布，不依賴螢幕位置或解析度。
            canvas.press("Enter", timeout=10_000)

            print("AI 已啟用並送出開始鍵；遊戲視窗保持開啟即可。", flush=True)
            print("停止遊戲：關閉瀏覽器視窗，或在此終端機按 Ctrl+C。", flush=True)
            while not page.is_closed() and browser.is_connected():
                time.sleep(1)
        finally:
            if browser.is_connected():
                browser.close()


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["--check"]:
            start_bot(check_only=True)
        elif sys.argv[1:] in ([], ["--play"]):
            start_bot()
        else:
            print("用法：python tetris_bot_simple.py [--check | --play]")
    except KeyboardInterrupt:
        print("\n已停止。")
    except Exception as error:
        print(f"啟動失敗：{error}")
