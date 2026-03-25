import allure
from playwright.sync_api import Page

from utils.logger import log


class TableComponent:
    """通用表格组件"""

    def __init__(self, page: Page, table_selector: str = "table"):
        self.page = page
        self.table = table_selector

    @allure.step("获取表格行数")
    def get_row_count(self) -> int:
        rows = self.page.locator(f"{self.table} tbody tr")
        count = rows.count()
        log.info(f"表格行数: {count}")
        return count

    @allure.step("获取单元格文本: 第{row}行 第{col}列")
    def get_cell_text(self, row: int, col: int) -> str:
        cell = self.page.locator(f"{self.table} tbody tr:nth-child({row}) td:nth-child({col})")
        return cell.text_content() or ""

    @allure.step("获取整列文本")
    def get_column_texts(self, col: int) -> list[str]:
        cells = self.page.locator(f"{self.table} tbody tr td:nth-child({col})")
        return [cell.text_content() or "" for cell in cells.all()]

    @allure.step("点击行内按钮")
    def click_row_button(self, row: int, button_text: str):
        self.page.locator(
            f"{self.table} tbody tr:nth-child({row})"
        ).get_by_role("button", name=button_text).click()
