try:
    import pymysql

    pymysql.install_as_MySQLdb()
except ImportError:  # SQLite demo does not need the MySQL driver.
    pass
