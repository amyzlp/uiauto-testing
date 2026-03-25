import allure

from pages.base_page import BasePage


class LoginPage(BasePage):
    """登录页面 Page Object"""

    # 定位器
    USERNAME_INPUT = "#username"
    PASSWORD_INPUT = "#password"
    LOGIN_BUTTON = "#login-button"
    ERROR_MESSAGE = ".error-message"
    WELCOME_TEXT = ".welcome"

    @allure.step("打开登录页")
    def open_login_page(self):
        self.open("/login")

    @allure.step("输入用户名: {username}")
    def input_username(self, username: str):
        self.fill(self.USERNAME_INPUT, username)

    @allure.step("输入密码")
    def input_password(self, password: str):
        self.fill(self.PASSWORD_INPUT, password)

    @allure.step("点击登录按钮")
    def click_login(self):
        self.click(self.LOGIN_BUTTON)

    @allure.step("执行登录操作")
    def login(self, username: str, password: str):
        self.input_username(username)
        self.input_password(password)
        self.click_login()

    def get_error_message(self) -> str:
        return self.get_text(self.ERROR_MESSAGE)

    def assert_login_success(self):
        self.assert_visible(self.WELCOME_TEXT)

    def assert_error_displayed(self, expected_msg: str):
        self.assert_text(self.ERROR_MESSAGE, expected_msg)
