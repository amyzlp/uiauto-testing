import allure
import pytest
from playwright.sync_api import Page
from pytest_bdd import scenario, given, when, then, parsers

from pages.login_page import LoginPage


@allure.epic("用户管理")
@allure.feature("登录功能")
@allure.story("登录成功")
@allure.severity(allure.severity_level.CRITICAL)
@scenario("login.feature", "使用正确凭证登录成功")
def test_login_success():
    pass


@allure.epic("用户管理")
@allure.feature("登录功能")
@allure.story("登录失败")
@allure.severity(allure.severity_level.NORMAL)
@scenario("login.feature", "使用错误凭证登录失败")
def test_login_fail():
    pass


# --------------- Step Definitions ---------------


@given("用户打开登录页面", target_fixture="login_page")
def open_login_page(page: Page):
    login_page = LoginPage(page)
    login_page.open_login_page()
    return login_page


@when(parsers.parse('用户输入用户名 "{username}" 和密码 "{password}"'))
def input_credentials(login_page: LoginPage, username: str, password: str):
    login_page.login(username, password)


@then("页面应该显示欢迎信息")
def check_welcome(login_page: LoginPage):
    login_page.assert_login_success()


@then(parsers.parse('页面应该显示错误提示 "{expected_error}"'))
def check_error(login_page: LoginPage, expected_error: str):
    login_page.assert_error_displayed(expected_error)
