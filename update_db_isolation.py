import mysql.connector

DB_CONFIG = {
    'user': 'root',
    'password': 'GS2003',
    'host': '127.0.0.1',
    'database': 'college_erp',
    'autocommit': True
}

def migrate():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()

        print("Adding isolation columns...")

        # List of ALTER commands to run
        alter_commands = [
            ("users", "ALTER TABLE users ADD COLUMN created_by INT DEFAULT NULL"),
            ("courses", "ALTER TABLE courses ADD COLUMN created_by INT DEFAULT NULL"),
            ("activities", "ALTER TABLE activities ADD COLUMN actor_id INT DEFAULT NULL"),
            ("events", "ALTER TABLE events ADD COLUMN created_by INT DEFAULT NULL"),
            ("notices", "ALTER TABLE notices ADD COLUMN created_by_id INT DEFAULT NULL"),
            ("login_history", "ALTER TABLE login_history ADD COLUMN user_id INT DEFAULT NULL")
        ]

        for table, cmd in alter_commands:
            try:
                cursor.execute(cmd)
                print(f"[SUCCESS] Modified {table}")
            except mysql.connector.Error as err:
                if err.errno == 1060: # Duplicate column name
                    print(f"[INFO] Column already exists in {table}")
                else:
                    print(f"[ERROR] Failed to modify {table}: {err}")

        print("\nBackfilling existing data to Admin #1 (ID=1)...")
        # Find the first admin if ID=1 doesn't exist
        cursor.execute("SELECT id FROM users WHERE role = 'admin' ORDER BY id ASC LIMIT 1")
        row = cursor.fetchone()
        if row:
            admin_id = row[0]
            print(f"Primary Admin found with ID: {admin_id}")
            
            updates = [
                ("users", f"UPDATE users SET created_by = {admin_id} WHERE created_by IS NULL AND role != 'admin'"),
                ("courses", f"UPDATE courses SET created_by = {admin_id} WHERE created_by IS NULL"),
                ("activities", f"UPDATE activities SET actor_id = {admin_id} WHERE actor_id IS NULL"),
                ("events", f"UPDATE events SET created_by = {admin_id} WHERE created_by IS NULL"),
                ("notices", f"UPDATE notices SET created_by_id = {admin_id} WHERE created_by_id IS NULL"),
                ("login_history", f"UPDATE login_history SET user_id = {admin_id} WHERE user_id IS NULL")
            ]
            
            for table, up_cmd in updates:
                cursor.execute(up_cmd)
                print(f"[SUCCESS] Backfilled {table}")
        else:
            print("[WARNING] No admin found to backfill data.")

        cursor.close()
        conn.close()
        print("\nMigration process finished.")

    except Exception as e:
        print(f"\n[FATAL ERROR] Migration failed: {e}")

if __name__ == "__main__":
    migrate()
