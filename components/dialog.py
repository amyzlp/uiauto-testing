import allure
from playwright.sync_api import Page

from utils.logger import log


class DialogComponent:
    """通用弹窗组件"""

    def __init__(self, page: Page, dialog_selector: str = ".modal"):
        self.page = page
        self.dialog = dialog_selector

    @allure.step("等待弹窗出现")
    def wait_for_open(self):
        log.info("等待弹窗出现")
        self.page.wait_for_selector(self.dialog, state="visible")

    @allure.step("等待弹窗关闭")
    def wait_for_close(self):
        self.page.wait_for_selector(self.dialog, state="hidden")

    @allure.step("获取弹窗标题")
    def get_title(self) -> str:
        return self.page.locator(f"{self.dialog} .modal-title").text_content() or ""

    @allure.step("点击确认按钮")
    def confirm(self):
        log.info("点击弹窗确认")
        self.page.locator(f"{self.dialog} .btn-confirm").click()
        self.wait_for_close()

    @allure.step("点击取消按钮")
    def cancel(self):
        log.info("点击弹窗取消")
        self.page.locator(f"{self.dialog} .btn-cancel").click()
        self.wait_for_close()
