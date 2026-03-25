"""数据库工具类（示例，按需启用）"""


class DBClient:
    """简单的数据库客户端封装

    使用时请安装对应的数据库驱动，例如：
        pip install pymysql   # MySQL
        pip install psycopg2  # PostgreSQL
    """

    def __init__(self, host: str, port: int, user: str, password: str, database: str):
        self.config = dict(
            host=host, port=port, user=user, password=password, database=database
        )
        self._conn = None

    def connect(self):
        # 示例：MySQL
        # import pymysql
        # self._conn = pymysql.connect(**self.config)
        raise NotImplementedError("请根据实际数据库类型实现连接逻辑")

    def execute(self, sql: str, params: tuple = ()):
        cursor = self._conn.cursor()
        cursor.execute(sql, params)
        self._conn.commit()
        return cursor

    def fetchall(self, sql: str, params: tuple = ()) -> list:
        cursor = self.execute(sql, params)
        return cursor.fetchall()

    def close(self):
        if self._conn:
            self._conn.close()
