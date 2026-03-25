# language: zh-CN
功能: 登录功能
  作为系统用户
  我希望能够通过正确的凭证登录系统
  以便使用系统功能

  @smoke
  场景大纲: 使用正确凭证登录成功
    假如 用户打开登录页面
    当 用户输入用户名 "<username>" 和密码 "<password>"
    那么 页面应该显示欢迎信息

    例子:
      | username | password |
      | admin    | admin123 |

  @regression
  场景大纲: 使用错误凭证登录失败
    假如 用户打开登录页面
    当 用户输入用户名 "<username>" 和密码 "<password>"
    那么 页面应该显示错误提示 "<expected_error>"

    例子:
      | username    | password       | expected_error   |
      | admin       | wrong_password | 用户名或密码错误 |
      |             |                | 请输入用户名和密码 |
      | nonexistent | any_password   | 用户名或密码错误 |
