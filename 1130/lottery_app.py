from datetime import datetime
import os
import platform
import time
from bs4 import BeautifulSoup
from flask import Flask, render_template, request
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

app = Flask(__name__)
cache_data = None
cache_time = 0

def get_lottery_numbers():
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")

    try:
        driver = webdriver.Chrome(options=chrome_options)
    except Exception:
        raw_path = ChromeDriverManager().install()
        driver_dir = os.path.dirname(raw_path)
        exe_name = (
            "chromedriver.exe"
            if platform.system() == "Windows"
            else "chromedriver"
        )
        driver_path = os.path.join(driver_dir, exe_name)
        if not os.path.exists(driver_path):
            driver_path = raw_path
        driver = webdriver.Chrome(
            service=Service(driver_path), options=chrome_options
        )

    try:
        driver.get("https://www.taiwanlottery.com/")
        WebDriverWait(driver, 10).until(
            EC.presence_of_all_elements_located(
                (By.CSS_SELECTOR, "div.result-balls")
            )
        )
        soup = BeautifulSoup(driver.page_source, "html.parser")
    finally:
        driver.quit()

    result_balls = soup.find_all("div", class_="result-balls")
    if len(result_balls) < 2:
        raise RuntimeError("找不到開獎區塊，網頁結構可能已變更。")

    games = [
        (1, "威力彩"),
        (2, "大樂透"),
    ]

    results = []
    for idx, name in games:
        if idx >= len(result_balls):
            continue
        balls = result_balls[idx].find_all("div", class_="ball")
        if len(balls) < 7:
            continue

        main_nums = [b.text.strip() for b in balls[:6]]
        special_num = balls[6].text.strip()

        results.append({
            "name": name,
            "draw_info": "最新一期",
            "main_numbers": main_nums,
            "special_number": special_num,
        })

    if not results:
        raise RuntimeError("無法解析開獎號碼。")

    return results


@app.route("/")
def index():
    global cache_data, cache_time
    force_refresh = request.args.get("refresh") == "1"
    error = None
    updated_at = ""

    try:
        now = time.time()
        if force_refresh or cache_data is None or (now - cache_time > 300):
            cache_data = get_lottery_numbers()
            cache_time = now
        updated_at = datetime.fromtimestamp(cache_time).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    except Exception as e:
        error = str(e)

    return render_template(
        "index.html",
        lotteries=cache_data or [],
        error=error,
        updated_at=updated_at,
    )


if __name__ == "__main__":
    app.run(debug=True, port=18080)
