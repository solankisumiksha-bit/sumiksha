import mysql.connector
import os
from datetime import datetime

config = {
    'user': 'root',
    'password': 'password',
    'host': '127.0.0.1',
    'database': 'college_erp',
    'raise_on_warnings': True
}

# The user mentioned their local root password was GS2003
config['password'] = 'GS2003'

def update_db():
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()

    queries = [
        """
        CREATE TABLE IF NOT EXISTS enrolments (
            id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT,
            course_id INT,
            UNIQUE KEY student_course (student_id, course_id)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS attendance (
            id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT,
            course_id INT,
            date DATE,
            status VARCHAR(20)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS materials (
            id INT AUTO_INCREMENT PRIMARY KEY,
            course_id INT,
            title VARCHAR(255),
            type VARCHAR(50),
            content TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS messages (
            id INT AUTO_INCREMENT PRIMARY KEY,
            sender_id INT,
            sender_role VARCHAR(20),
            target_id INT,
            target_role VARCHAR(20),
            content TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS exams (
            id INT AUTO_INCREMENT PRIMARY KEY,
            course_id INT,
            title VARCHAR(255),
            duration INT,
            questions_json TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS assignments (
            id INT AUTO_INCREMENT PRIMARY KEY,
            course_id INT,
            title VARCHAR(255),
            description TEXT,
            due_date DATETIME,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS submissions (
            id INT AUTO_INCREMENT PRIMARY KEY,
            assignment_id INT,
            student_id INT,
            file_path VARCHAR(255),
            grade VARCHAR(20),
            submitted_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS exam_results (
            id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT,
            exam_id INT,
            score INT,
            total_ques INT,
            FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (exam_id) REFERENCES exams(id) ON DELETE CASCADE
        )
        """
    ]

    for q in queries:
        try:
            cursor.execute(q)
            conn.commit()
            print("Successfully executed check/create for table.")
        except Exception as e:
            print(f"Error executing query: {e}")

    cursor.close()
    conn.close()

if __name__ == '__main__':
    update_db()
