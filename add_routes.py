import os

routes_code = """
import logging

def log_activity(cursor, type_name, fullname):
    try:
        cursor.execute("INSERT INTO activities (type, fullname) VALUES (%s, %s)", (type_name, fullname))
    except Exception as e:
        print("Activity Log Error:", e)

@app.route('/api/admin/stats', methods=['GET'])
def admin_stats():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "DB Error"}), 500
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("SELECT COUNT(*) as c FROM users WHERE role='student'")
    students = cursor.fetchone()['c']
    
    cursor.execute("SELECT COUNT(*) as c FROM users WHERE role='teacher'")
    teachers = cursor.fetchone()['c']
    
    cursor.execute("SELECT COUNT(*) as c FROM courses")
    courses = cursor.fetchone()['c']
    
    cursor.close()
    conn.close()
    return jsonify({"students": students, "teachers": teachers, "courses": courses})

@app.route('/api/admin/activities', methods=['GET'])
def admin_activities():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM activities ORDER BY created_at DESC LIMIT 10")
    acts = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(acts)

@app.route('/api/admin/login-history', methods=['GET'])
def admin_login_history():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM login_history ORDER BY created_at DESC LIMIT 20")
    history = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(history)

@app.route('/api/admin/profile', methods=['GET', 'PUT'])
def admin_profile():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    if request.method == 'GET':
        cursor.execute("SELECT username, fullname, email FROM users WHERE id = %s", (session.get('user_id'),))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        return jsonify(user or {})
    
    data = request.json
    cursor.execute("UPDATE users SET fullname=%s, email=%s WHERE id=%s", (data.get('fullname'), data.get('email'), session.get('user_id')))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/change-password', methods=['POST'])
def admin_change_password():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT password FROM users WHERE id = %s", (session.get('user_id'),))
    user = cursor.fetchone()
    
    if user['password'] != data.get('old_password'):
        cursor.close()
        conn.close()
        return jsonify({"error": "Incorrect old password"}), 400
        
    cursor.execute("UPDATE users SET password=%s WHERE id=%s", (data.get('new_password'), session.get('user_id')))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/create-admin', methods=['POST'])
def create_admin():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO users (fullname, username, email, password, role) VALUES (%s, %s, %s, %s, 'admin')", 
                   (data.get('fullname'), data.get('username'), data.get('email'), data.get('password')))
    log_activity(cursor, 'admin auth', data.get('fullname'))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/students', methods=['GET', 'POST'])
def manage_students():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    if request.method == 'GET':
        cursor.execute("SELECT id, username, fullname, email FROM users WHERE role = 'student'")
        students = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify(students)
        
    data = request.json
    cursor.execute("INSERT INTO users (fullname, username, email, password, role) VALUES (%s, %s, %s, %s, 'student')", 
                   (data.get('fullname'), data.get('username'), data.get('email'), data.get('password')))
    log_activity(cursor, 'student', data.get('fullname'))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/students/<int:id>', methods=['DELETE'])
def delete_student(id):
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE id = %s AND role = 'student'", (id,))
    log_activity(cursor, 'student removed', str(id))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/teachers', methods=['GET', 'POST'])
def manage_teachers():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    if request.method == 'GET':
        cursor.execute("SELECT id, username, fullname, email FROM users WHERE role = 'teacher'")
        teachers = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify(teachers)
        
    data = request.json
    cursor.execute("INSERT INTO users (fullname, username, email, password, role) VALUES (%s, %s, %s, %s, 'teacher')", 
                   (data.get('fullname'), data.get('username'), data.get('email'), data.get('password')))
    log_activity(cursor, 'teacher', data.get('fullname'))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/teachers/<int:id>', methods=['DELETE'])
def delete_teacher(id):
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE id = %s AND role = 'teacher'", (id,))
    log_activity(cursor, 'teacher removed', str(id))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/courses', methods=['GET', 'POST'])
def manage_courses():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    if request.method == 'GET':
        cursor.execute("SELECT c.id, c.code, c.name, c.teacher_id, u.fullname as teacher_name FROM courses c LEFT JOIN users u ON c.teacher_id = u.id")
        courses = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify(courses)
        
    data = request.json
    cursor.execute("INSERT INTO courses (code, name) VALUES (%s, %s)", 
                   (data.get('code'), data.get('name')))
    log_activity(cursor, 'course created', data.get('name'))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/courses/<int:id>', methods=['DELETE'])
def delete_course(id):
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM courses WHERE id = %s", (id,))
    log_activity(cursor, 'course dropped', str(id))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/assign-teacher', methods=['POST'])
def assign_teacher():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    t_id = data.get('teacher_id')
    if t_id == '':
        t_id = None
    cursor.execute("UPDATE courses SET teacher_id = %s WHERE id = %s", (t_id, data.get('course_id')))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/notices', methods=['GET', 'POST'])
def notices():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == 'GET':
        cursor.execute("SELECT * FROM notices ORDER BY created_at DESC")
        data = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify(data)
        
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
        
    data = request.json
    cursor.execute("INSERT INTO notices (title, content, role, created_by) VALUES (%s, %s, %s, %s)", 
                   (data.get('title'), data.get('content'), data.get('role'), session.get('username')))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"success": True})
"""

filepath = "app.py"

with open(filepath, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace the __main__ block
main_block = '''if __name__ == '__main__':
    # Run the Flask app on default port 5000
    app.run(debug=True, host='127.0.0.1', port=5000)'''

if main_block in content:
    new_content = content.replace(main_block, routes_code + "\\n\\n" + main_block)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("Routes successfully injected into app.py")
else:
    print("Could not find __main__ block")
