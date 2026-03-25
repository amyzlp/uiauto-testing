import allure
from playwright.sync_api import Page, expect

from config.config import settings
from utils.logger import log
from utils.screenshot import take_screenshot


class BasePage:
    """页面对象基类，封装通用操作"""

    def __init__(self, page: Page):
        self.page = page
        self.timeout = settings.get("timeout", 30) * 1000  # 转为毫秒

    # ---- 导航 ----

    @allure.step("打开页面: {url}")
    def navigate(self, url: str):
        log.info(f"导航到: {url}")
        self.page.goto(url, wait_until="domcontentloaded", timeout=self.timeout)

    @allure.step("打开路径: {path}")
    def open(self, path: str):
        base_url = settings.get("base_url", "")
        url = f"{base_url}{path}"
        self.navigate(url)

    # ---- 元素操作 ----

    @allure.step("点击元素: {selector}")
    def click(self, selector: str, **kwargs):
        log.info(f"点击: {selector}")
        self.page.click(selector, timeout=self.timeout, **kwargs)

    @allure.step("填写输入框: {selector}")
    def fill(self, selector: str, value: str, **kwargs):
        log.info(f"填写 {selector} = {value}")
        self.page.fill(selector, value, timeout=self.timeout, **kwargs)

    @allure.step("清空并填写: {selector}")
    def clear_and_fill(self, selector: str, value: str):
        locator = self.page.locator(selector)
        locator.clear(timeout=self.timeout)
        locator.fill(value, timeout=self.timeout)

    @allure.step("获取文本: {selector}")
    def get_text(self, selector: str) -> str:
        text = self.page.text_content(selector, timeout=self.timeout) or ""
        log.info(f"获取文本 {selector} = {text}")
        return text.strip()

    @allure.step("获取输入框的值: {selector}")
    def get_input_value(self, selector: str) -> str:
        return self.page.input_value(selector, timeout=self.timeout)

    @allure.step("选择下拉选项: {selector}")
    def select_option(self, selector: str, value: str, **kwargs):
        log.info(f"选择 {selector} = {value}")
        self.page.select_option(selector, value, timeout=self.timeout, **kwargs)

    @allure.step("勾选复选框: {selector}")
    def check(self, selector: str):
        self.page.check(selector, timeout=self.timeout)

    @allure.step("取消勾选: {selector}")
    def uncheck(self, selector: str):
        self.page.uncheck(selector, timeout=self.timeout)

    # ---- 等待与断言 ----

    @allure.step("等待元素可见: {selector}")
    def wait_for_visible(self, selector: str):
        log.info(f"等待可见: {selector}")
        self.page.wait_for_selector(selector, state="visible", timeout=self.timeout)

    @allure.step("等待元素隐藏: {selector}")
    def wait_for_hidden(self, selector: str):
        self.page.wait_for_selector(selector, state="hidden", timeout=self.timeout)

    @allure.step("断言元素可见: {selector}")
    def assert_visible(self, selector: str):
        expect(self.page.locator(selector)).to_be_visible(timeout=self.timeout)

    @allure.step("断言文本包含: {text}")
    def assert_text(self, selector: str, text: str):
        expect(self.page.locator(selector)).to_contain_text(text, timeout=self.timeout)

    @allure.step("断言 URL 包含: {url_part}")
    def assert_url_contains(self, url_part: str):
        expect(self.page).to_have_url(f"*{url_part}*", timeout=self.timeout)

    # ---- 工具 ----

    def screenshot(self, name: str = ""):
        return take_screenshot(self.page, name)

    @allure.step("悬停: {selector}")
    def hover(self, selector: str):
        log.info(f"悬停: {selector}")
        self.page.hover(selector, timeout=self.timeout)

    @allure.step("上传文件: {selector}")
    def upload_file(self, selector: str, file_path: str):
        log.info(f"上传文件 {file_path} 到 {selector}")
        self.page.set_input_files(selector, file_path, timeout=self.timeout)

    @allure.step("切换到 iframe: {selector}")
    def switch_to_frame(self, selector: str):
        return self.page.frame_locator(selector)
