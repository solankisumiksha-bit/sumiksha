import mysql.connector

DB_CONFIG = {
    'user': 'root',
    'password': 'GS2003',
    'host': '127.0.0.1',
    'database': 'college_erp',
    'autocommit': True
}

try:
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()
    cursor.execute("SHOW TABLES;")
    tables = cursor.fetchall()
    print("Tables:", tables)
    for table in tables:
        table_name = table[0]
        cursor.execute(f"DESCRIBE {table_name}")
        cols = cursor.fetchall()
        print(f"Table {table_name}:")
        for col in cols:
            print(f"  {col}")
    cursor.close()
    conn.close()
except Exception as e:
    print(e)
