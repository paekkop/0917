from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait, Select 
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.webdriver import ActionChains
from datetime import datetime, timedelta
import time

# ✅ 設定參數
BASE_URL = "https://www.yado-sagashi.net/yoyaku/plan/index2.jsp?beg&all&yid=2195475804265"
MAX_ATTEMPTS = 10
PEOPLE_COUNT = "2"
START_DATE = "2026/01/14"

# ✅ 初始化瀏覽器
def init_driver():
    driver = webdriver.Chrome()
    driver.set_window_size(1200, 800)
    return driver

# ✅ 填寫搜尋表單
def fill_search_form(driver, date_str, people_count):
    driver.get(BASE_URL)
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.XPATH, '/html/body/div/div[1]/div/div[3]/div/form/table/tbody/tr[1]/td[1]/p/span/input[1]'))
    ).clear()
    driver.find_element(By.XPATH, '/html/body/div/div[1]/div/div[3]/div/form/table/tbody/tr[1]/td[1]/p/span/input[1]').send_keys(date_str)

    select_element = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.XPATH, '/html/body/div[1]/div/div/div[3]/div/form/table/tbody/tr[2]/td[1]/p/span/select'))
    )
    Select(select_element).select_by_value(people_count)

    ActionChains(driver).move_to_element(select_element).click().perform()

# ✅ 點擊查詢按鈕
def submit_search(driver):
    search_button = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.XPATH, '/html/body/div/div[1]/div/div[3]/div/form/table/tbody/tr[1]/td[3]/p/input'))
    )
    search_button.click()
    time.sleep(2)

# ✅ 判斷是否出現「！！！」
def has_alert(driver):
    try:
        alert_text = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.XPATH, '/html/body/div[1]/div/div/center/font'))
        ).text
        return "！！！" in alert_text
    except:
        return False

# ✅ 主流程
def main():
    driver = init_driver()
    search_date = datetime.strptime(START_DATE, "%Y/%m/%d")
    attempts = 0

    while attempts < MAX_ATTEMPTS:
        date_str = search_date.strftime("%Y/%m/%d")
        print(f"🔍 嘗試搜尋日期：{date_str}")
        fill_search_form(driver, date_str, PEOPLE_COUNT)
        submit_search(driver)

        if has_alert(driver):
            print(f"⚠️ 日期 {date_str} 無法使用，嘗試下一天")
            search_date += timedelta(days=1)
            attempts += 1
        else:
            print(f"✅ 成功搜尋日期：{date_str}")
            break
    else:
        print("❌ 已達最大嘗試次數，無法找到可用日期")

    driver.quit()

# ✅ 執行程式
if __name__ == "__main__":
    main()