from flask import Flask, render_template_string, request
from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait, Select 
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver import ActionChains
from datetime import datetime, timedelta
from email.message import EmailMessage
from dotenv import load_dotenv
import smtplib
import time


load_dotenv()
app = Flask(__name__)

# ✅ HTML 表單模板
HTML_FORM = """
<!DOCTYPE html>
<html>
<head>
    <title>訂房查詢入口</title>
</head>
<body>
    <h2>🔍 請輸入你想查的日期和天數</h2>
    <h3> 別忘了留下E-MAIL獲取最低價喔！ </h3>
    <form method="POST">
        開始日期 (YYYY/MM/DD): <input type="text" name="start_date"><br><br>
        查詢連續天數: <input type="number" name="max_attempts"><br><br>
        人數: <input type="text" name="people_count"><br><br>
        信箱: <input type="email" name="mail"><br><br>
        <input type="submit" value="開始查詢">
    </form>
</body>
</html>
"""

# ✅ 多間住宿清單（名稱 + 對應網址）
HOTEL_LIST = [
    {
        "name": "昭和館",
        "url": "https://www.yado-sagashi.net/yoyaku/plan/index2.jsp?beg&all&yid=2195475804265"
    },
    {
        "name": "古山閣",
        "url": "https://www.yado-sagashi.net/yoyaku/plan/index2.jsp?beg&all&yid=0046353751453"
    }

]

# ✅ 初始化瀏覽器
def init_driver():
    driver = webdriver.Chrome()
    driver.set_window_size(1200, 800)
    return driver

# ✅ 查詢單一住宿
def run_search_for_hotel(hotel_name, hotel_url, start_date, max_attempts, people_count):
    driver = init_driver()
    search_date = datetime.strptime(start_date, "%Y/%m/%d")
    attempts = 0
    result = f"<h3>🏨 {hotel_name}</h3>"
    extra_info = ""

    while attempts < max_attempts:
        date_str = search_date.strftime("%Y/%m/%d")
        result += f"🔍 嘗試搜尋日期：{date_str}<br>"
        driver.get(hotel_url)

        # 填寫表單
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '/html/body/div[1]/div/div/div[3]/div/form/table/tbody/tr[1]/td[1]/p/span/input[1]'))
        ).clear()
        driver.find_element(By.XPATH, '/html/body/div[1]/div/div/div[3]/div/form/table/tbody/tr[1]/td[1]/p/span/input[1]').send_keys(date_str)

        select_element = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '/html/body/div[1]/div/div/div[3]/div/form/table/tbody/tr[2]/td[1]/p/span/select'))
        )
        Select(select_element).select_by_value(people_count)
        ActionChains(driver).move_to_element(select_element).click().perform()

        # 點擊查詢
        search_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '/html/body/div[1]/div/div/div[3]/div/form/table/tbody/tr[1]/td[3]/p/input'))
        )
        search_button.click()
        time.sleep(2)

        # 判斷是否出現「！！！」
        try:
            alert_text = WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.XPATH, '/html/body/div[1]/div/div/center/font'))
            ).text
            if "！！！" in alert_text:
                result += f"⚠️ 日期 {date_str} 沒有房間，嘗試下一天<br>"
                search_date += timedelta(days=1)
                attempts += 1
                continue
        except:
            pass

        result += f"✅ 有房間了！可訂房日期：{date_str}<br>"
        try:
            info_element = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, '/html/body/div/div[1]/div/div[5]/table/tbody/tr/td[2]/div'))
            )
            extra_info = info_element.text.replace("\n", "<br>")
            result += "<br>📌 最便宜價格也傳送到您信箱囉！<br>"
        except Exception as e:
            extra_info = f"⚠️ 最低價資訊抓取失敗：{e}"
            result += "<br>📌 最便宜價格也傳送到您信箱囉！<br>"
        break
    else:
        result += "❌ 已達您設定的天數，沒有可以訂房的日期<br>"

    driver.quit()
    return result, extra_info

# ✅ 寄送查詢結果到信箱
def send_email(to_email, subject, content):
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = "sharontan0306@gmail.com"
    msg["To"] = to_email
    msg.set_content(f"""
    <html>
      <body>
        {content}
      </body>
    </html>
    """, subtype="html")

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login("sharontan0306@gmail.com", "ptxhtuxgtrpcqlsu")
            smtp.send_message(msg)
            return "✅ 郵件已成功寄出"
    except Exception as e:
        return f"❌ 郵件寄送失敗：{e}"

# ✅ Flask 路由
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        start_date = request.form["start_date"]
        max_attempts = int(request.form["max_attempts"])
        people_count = request.form["people_count"]
        mail = request.form["mail"]

        full_result = ""
        for hotel in HOTEL_LIST:
            result, extra_info = run_search_for_hotel(
                hotel_name=hotel["name"],
                hotel_url=hotel["url"],
                start_date=start_date,
                max_attempts=max_attempts,
                people_count=people_count
            )
            full_result += result + "<br><b>📌 最低價參考：</b><br>" + extra_info + "<hr>"

        subject = "🔔 多間住宿訂房查詢結果通知"
        email_status = send_email(mail, subject, full_result)

        return f"""
        <html>
          <body>
            {full_result}<br><br>{email_status}
          </body>
        </html>
        """

    return render_template_string(HTML_FORM)

# ✅ 啟動網站
if __name__ == "__main__":
    app.run(debug=False)