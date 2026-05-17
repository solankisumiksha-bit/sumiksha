import mysql.connector

DB_CONFIG = {
    'user': 'root',
    'password': 'GS2003',
    'host': '127.0.0.1',
    'database': 'college_erp',
    'autocommit': True
}

def update_db():
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()

    try:
        print("Creating payments table...")
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT,
            txn_id VARCHAR(100) UNIQUE NOT NULL,
            amount DECIMAL(10, 2) NOT NULL,
            method VARCHAR(50),
            status VARCHAR(20) DEFAULT 'success',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """)
        print("Payments table created successfully!")
    except Exception as e:
        print(f"Error creating table: {e}")
    finally:
        cursor.close()
        conn.close()

if __name__ == '__main__':
    update_db()
