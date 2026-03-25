from datetime import datetime
from pathlib import Path

import allure
from playwright.sync_api import Page

from config.config import SCREENSHOTS_DIR
from utils.logger import log


def take_screenshot(page: Page, name: str = "") -> Path:
    """截图并附加到 Allure 报告"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    filename = f"{name}_{timestamp}.png" if name else f"screenshot_{timestamp}.png"
    filepath = SCREENSHOTS_DIR / filename

    page.screenshot(path=str(filepath), full_page=True)
    log.info(f"截图已保存: {filepath}")

    allure.attach.file(
        str(filepath),
        name=name or "screenshot",
        attachment_type=allure.attachment_type.PNG,
    )
    return filepath
