import mysql.connector

DB_CONFIG = {
    'user': 'root',
    'password': 'GS2003',
    'host': '127.0.0.1',
    'database': 'college_erp'
}

try:
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()
    cursor.execute("SHOW TABLES LIKE 'payments'")
    table_exists = cursor.fetchone()
    if table_exists:
        print("Table 'payments' exists.")
        cursor.execute("SELECT * FROM payments")
        rows = cursor.fetchall()
        print(f"Total rows in payments: {len(rows)}")
        for row in rows:
            print(row)
    else:
        print("Table 'payments' DOES NOT exist.")
    cursor.close()
    conn.close()
except Exception as e:
    print(f"Error: {e}")
