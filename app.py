from flask import Flask, render_template, request, jsonify, session, redirect, Response, send_from_directory
import mysql.connector
import os
import json
import io
import csv
import datetime
import time
from werkzeug.utils import secure_filename

app = Flask(__name__)
# Secret key needed to keep the client-side sessions secure
app.secret_key = 'super_secret_college_key_secure_session_xyz'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB total request limit

# Database configuration with Connection Pooling
DB_CONFIG = {
    'user': 'root',
    'password': 'GS2003',
    'host': '127.0.0.1',
    'database': 'college_erp',
    'autocommit': True,
    'pool_name': 'mypool',
    'pool_size': 10
}

# Create connection pool
try:
    db_pool = mysql.connector.pooling.MySQLConnectionPool(**DB_CONFIG)
    print("Database connection pool initialized successfully.")
except mysql.connector.Error as err:
    print(f"Error creating connection pool: {err}")
    db_pool = None

def get_db_connection():
    if db_pool:
        try:
            return db_pool.get_connection()
        except mysql.connector.Error as err:
            print(f"Error getting connection from pool: {err}")
            # Fallback to direct connection if pool fails
            try:
                return mysql.connector.connect(**DB_CONFIG)
            except:
                return None
    else:
        try:
            return mysql.connector.connect(**DB_CONFIG)
        except mysql.connector.Error as err:
            print(f"Error connecting to database: {err}")
            return None

def serialize_db_data(data):
    if isinstance(data, list):
        return [serialize_db_data(i) for i in data]
    if isinstance(data, dict):
        return {k: serialize_db_data(v) for k, v in data.items()}
    if isinstance(data, (datetime.datetime, datetime.date)):
        return data.isoformat()
    return data

# -------------- HTML Routes --------------

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('index.html') 

@app.route('/courses')
def courses():
    return render_template('courses.html')

@app.route('/placements')
def placements():
    return render_template('placements.html')

@app.route('/admissions')
def admissions():
    return render_template('admissions.html')

@app.route('/student-register')
def student_register():
    return render_template('student_register.html')

@app.route('/events')
def events():
    return render_template('events.html')

@app.route('/payment')
def payment_page():
    if not session.get('logged_in'):
        return redirect('/student-login')
    return render_template('payment.html')

@app.route('/support')
def support():
    return render_template('support.html')

@app.route('/all-login')
def all_login():
    return render_template('allloginsiginpage.html')

@app.route('/admin-signup', methods=['GET'])
def admin_signup():
    return render_template('admin-signup.html')

@app.route('/admin-login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor(dictionary=True, buffered=True)
            cursor.execute("SELECT * FROM users WHERE username=%s AND password=%s AND role='admin'", (username, password))
            user = cursor.fetchone()
            cursor.close(); conn.close()
            if user:
                session['logged_in'] = True
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['role'] = 'admin'
                
                # Record login history
                conn_h = get_db_connection()
                if conn_h:
                    cursor_h = conn_h.cursor()
                    cursor_h.execute("INSERT INTO login_history (username, user_id, event_type, role) VALUES (%s, %s, 'login', 'admin')", 
                                   (user['username'], user['id']))
                    conn_h.commit()
                    cursor_h.close(); conn_h.close()
                
                return redirect('/admin-dashboard')

        return render_template('adminlogin.html', error='Invalid credentials')
    return render_template('adminlogin.html')

@app.route('/teacher-login', methods=['GET', 'POST'])
def teacher_login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor(dictionary=True, buffered=True)
            cursor.execute("SELECT * FROM users WHERE username=%s AND password=%s AND role='teacher'", (username, password))
            user = cursor.fetchone()
            cursor.close(); conn.close()
            if user:
                session['logged_in'] = True
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['role'] = 'teacher'
                return redirect('/teacher-dashboard')
        return render_template('teacherlogin.html', error='Invalid credentials')
    return render_template('teacherlogin.html')

@app.route('/student-login', methods=['GET', 'POST'])
def student_login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor(dictionary=True, buffered=True)
            cursor.execute("SELECT * FROM users WHERE username=%s AND password=%s AND role='student'", (username, password))
            user = cursor.fetchone()
            cursor.close(); conn.close()
            if user:
                session['logged_in'] = True
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['role'] = 'student'
                
                # If payment is pending, redirect to payment page instead of dashboard
                if user.get('payment_status') != 'paid':
                    return redirect('/payment')
                    
                return redirect('/student-dashboard')
        return render_template('studentlogin.html', error='Invalid credentials')
    return render_template('studentlogin.html')

@app.route('/logout')
def logout():
    session.clear()
    return render_template('logout.html')

@app.route('/admin-dashboard')
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect('/admin-login')
    return render_template('admin_dashboard.html')

@app.route('/teacher-dashboard')
def teacher_dashboard():
    if session.get('role') != 'teacher':
        return redirect('/teacher-login')
    return render_template('teacher_dashboard.html')

@app.route('/student-dashboard')
def student_dashboard():
    if session.get('role') != 'student':
        return redirect('/student-login')
    
    # Check payment status
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    cursor.execute("SELECT payment_status FROM users WHERE id = %s", (session.get('user_id'),))
    user = cursor.fetchone()
    cursor.close(); conn.close()
    
    if user and user.get('payment_status') != 'paid':
        return redirect('/payment')
        
    return render_template('student_dashboard.html')

# -------------- API Routes --------------

@app.route('/api/departments', methods=['GET'])
def get_departments():
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection error"}), 500
    cursor = conn.cursor(dictionary=True, buffered=True)
    
    try:
        cursor.execute("SELECT name, fees FROM departments ORDER BY name")
        rows = cursor.fetchall()
        if rows:
            cursor.close(); conn.close()
            return jsonify(rows)
    except:
        pass

@app.route('/api/admin/signup', methods=['POST'])
def admin_signup_api():
    data = request.json
    master_key = data.get('master_key')
    
    # Simple hardcoded master key for demo purposes
    if master_key != 'SECRET_ERP_2026':
        return jsonify({"error": "Invalid master authorization key"}), 403
        
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection error"}), 500
        
    cursor = conn.cursor(dictionary=True, buffered=True)
    
    # Check if username or email already exists
    cursor.execute("SELECT id FROM users WHERE username = %s OR email = %s", (data.get('username'), data.get('email')))
    if cursor.fetchone():
        cursor.close(); conn.close()
        return jsonify({"error": "Username or email already exists"}), 400
        
    # Insert new admin
    cursor.execute("INSERT INTO users (fullname, username, email, password, role) VALUES (%s, %s, %s, %s, 'admin')",
                   (data.get('fullname'), data.get('username'), data.get('email'), data.get('password')))
    conn.commit()
    cursor.close(); conn.close()
    
    return jsonify({"success": True, "message": "Admin registered successfully"})

@app.route('/api/student/register', methods=['POST'])
def student_register_api():
    try:
        # Use form data instead of JSON for multi-part support
        data = request.form
        files = request.files
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection error"}), 500
            
        cursor = conn.cursor(dictionary=True, buffered=True)
        
        # Check if username or email already exists
        cursor.execute("SELECT id FROM users WHERE username = %s OR email = %s", (data.get('username'), data.get('email')))
        if cursor.fetchone():
            cursor.close(); conn.close()
            return jsonify({"error": "Username or email already exists"}), 400
            
        # Ensure columns exist (Safely)
        try:
            cursor.execute("DESCRIBE users")
            rows = cursor.fetchall()
            # If dictionary cursor, columns are in 'Field' key
            cols = []
            for r in rows:
                if isinstance(r, dict):
                    cols.append(r.get('Field'))
                else:
                    cols.append(r[0])
            
            # Auto-repair schema if needed
            to_add = {
                'marksheet10': 'VARCHAR(255)',
                'marksheet12': 'VARCHAR(255)',
                'aadhar_card': 'VARCHAR(255)',
                'gender': 'VARCHAR(20)',
                'payment_status': "VARCHAR(20) DEFAULT 'pending'",
                'profile_pic': 'VARCHAR(255)',
                'mobile': 'VARCHAR(20)',
                'department': 'VARCHAR(100)'
            }
            for col, spec in to_add.items():
                if col not in cols:
                    cursor.execute(f"ALTER TABLE users ADD COLUMN {col} {spec}")
        except Exception as e:
            print(f"Schema check warning: {e}")
            pass

        # Insert new student
        try:
            cursor.execute("""
                INSERT INTO users (fullname, username, email, password, role, department, mobile, gender, payment_status) 
                VALUES (%s, %s, %s, %s, 'student', %s, %s, %s, 'pending')
            """, (
                data.get('fullname'), 
                data.get('username'), 
                data.get('email'), 
                data.get('password'), 
                data.get('department'),
                data.get('mobile'),
                data.get('gender')
            ))
            conn.commit()
            new_user_id = cursor.lastrowid
            cursor.close(); conn.close()
        except mysql.connector.Error as err:
            if conn: conn.close()
            return jsonify({"error": f"SQL Error: {str(err)}"}), 500

        # Automatically log them in
        session['logged_in'] = True
        session['user_id'] = new_user_id
        session['username'] = data.get('username')
        session['role'] = 'student'
        
        return jsonify({"success": True, "message": "Student registered successfully"})

    except Exception as e:
        print(f"Registration crash: {e}")
        return jsonify({"error": f"Internal Server Error: {str(e)}"}), 500

@app.route('/api/student/fee-info')
def student_fee_info():
    if not session.get('logged_in') or session.get('role') != 'student':
        return jsonify({"error": "Unauthorized"}), 401
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    cursor.execute("SELECT department FROM users WHERE id = %s", (session.get('user_id'),))
    user = cursor.fetchone()
    
    if not user or not user['department']:
        cursor.close(); conn.close()
        return jsonify({"fees": 500})
        
    cursor.execute("SELECT fees FROM departments WHERE name = %s", (user['department'],))
    dept = cursor.fetchone()
    cursor.close(); conn.close()
    
    return jsonify({"fees": dept['fees'] if dept and dept['fees'] else 500})

@app.route('/api/student/pay', methods=['POST'])
def student_pay():
    if not session.get('logged_in') or session.get('role') != 'student':
        return jsonify({"error": "Unauthorized"}), 401
    
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500
        
    try:
        cursor = conn.cursor(buffered=True)
        cursor.execute("UPDATE users SET payment_status = 'paid' WHERE id = %s", (session.get('user_id'),))
        conn.commit()
        cursor.close(); conn.close()
        return jsonify({"success": True})
    except mysql.connector.Error as err:
        return jsonify({"error": str(err)}), 500

@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.json
    if not data or 'username' not in data or 'password' not in data:
        return jsonify({"error": "Username and password required"}), 400

    username = data.get('username')
    password = data.get('password')

    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection error"}), 500

    cursor = conn.cursor(dictionary=True, buffered=True)
    query = "SELECT * FROM users WHERE username = %s AND password = %s"
    cursor.execute(query, (username, password))
    user = cursor.fetchone()
    
    # Check department if role is student
    client_dept = data.get('department')
    if user and user.get('role') == 'student' and client_dept:
        if user.get('department') != client_dept:
            cursor.close(); conn.close()
            return jsonify({"error": f"Invalid department for this student. Expected {user.get('department')}"}), 401

    cursor.close(); conn.close()


    if user:
        session['logged_in'] = True
        session['user_id'] = user.get('id')
        session['username'] = user.get('username')
        session['role'] = user.get('role')

        fullname = user.get('fullname') or user.get('username')

        # Log ALL successful logins to history for audit
        conn_h = get_db_connection()
        if conn_h:
            cursor_h = conn_h.cursor()
            cursor_h.execute("INSERT INTO login_history (username, user_id, event_type, role) VALUES (%s, %s, 'login', %s)", 
                           (user['username'], user['id'], user['role']))
            conn_h.commit()
            cursor_h.close(); conn_h.close()

        return jsonify({
            "success": True, 
            "message": "Login successful",
            "role": user.get('role'),
            "fullname": fullname
        })
    return jsonify({"error": "Invalid credentials"}), 401


@app.route('/api/me', methods=['GET'])
def api_me():
    if session.get('logged_in'):
        fullname = session.get('username')
        department = None
        profile_pic = '/static/default-avatar.png'
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor(dictionary=True, buffered=True)
            cursor.execute("SELECT fullname, department, profile_pic, payment_status FROM users WHERE id = %s", (session.get('user_id'),))
            row = cursor.fetchone()
            if row:
                if row.get('fullname'): fullname = row['fullname']
                department = row.get('department')
                profile_pic = row.get('profile_pic') or '/static/default-avatar.png'
                payment_status = row.get('payment_status') or 'pending'
            cursor.close(); conn.close()
        return jsonify({
            "logged_in": True,
            "user_id":   session.get('user_id'),
            "username":  session.get('username'),
            "role":      session.get('role'),
            "fullname":  fullname,
            "department": department,
            "profile_pic": profile_pic,
            "payment_status": payment_status
        })

    return jsonify({"logged_in": False}), 401


@app.route('/api/status', methods=['GET'])
def api_status():
    """Connectivity check endpoint with detailed health status"""
    status = {
        "backend": "connected", 
        "database": "disconnected",
        "pool_available": db_pool is not None,
        "timestamp": datetime.datetime.now().isoformat()
    }
    
    conn = None
    try:
        conn = get_db_connection()
        if conn and conn.is_connected():
            status["database"] = "connected"
    except Exception as e:
        status["db_error"] = str(e)
    finally:
        if conn:
            conn.close()
            
    return jsonify(status)


@app.route('/api/departments', methods=['GET'])
def get_departments_api():
    """Fetch all departments for registration"""
    conn = get_db_connection()
    if not conn:
        return jsonify([])
    
    try:
        cursor = conn.cursor(buffered=True)
        cursor.execute("SELECT name FROM departments ORDER BY name ASC")
        depts = [row[0] for row in cursor.fetchall()]
        cursor.close(); conn.close()
        
        # Fallback if table is empty
        if not depts:
            depts = ["Computer Science", "Information Technology", "Electronics", "Mechanical", "Civil"]
            
        return jsonify(depts)
    except:
        if conn: conn.close()
        return jsonify(["Computer Science", "Information Technology", "Electronics", "Mechanical", "Civil"])


@app.route('/api/student/pay', methods=['POST'])
def student_payment_api():
    if not session.get('logged_in') or session.get('role') != 'student':
        return jsonify({"error": "Unauthorized"}), 401
    
    user_id = session.get('user_id')
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500
    
    try:
        cursor = conn.cursor(buffered=True)
        cursor.execute("UPDATE users SET payment_status = 'paid' WHERE id = %s", (user_id,))
        conn.commit()
        cursor.close(); conn.close()
        return jsonify({"success": True, "message": "Payment verified successfully"})
    except Exception as e:
        if conn: conn.close()
        return jsonify({"error": str(e)}), 500

@app.route('/api/logout', methods=['POST'])
def api_logout():
    session.clear()
    return jsonify({"success": True})

@app.route('/api/profile/upload-photo', methods=['POST'])
def upload_profile_photo():
    if not session.get('logged_in'):
        return jsonify({"error": "Unauthorized"}), 401
    
    file = request.files.get('file')
    if not file or file.filename == '':
        return jsonify({"error": "No file provided"}), 400
        
    import os
    from werkzeug.utils import secure_filename
    
    filename = secure_filename(file.filename)
    # Generate unique filename
    user_id = session.get('user_id')
    ext = os.path.splitext(filename)[1]
    unique_filename = f"user_{user_id}_{os.urandom(4).hex()}{ext}"
    
    upload_folder = os.path.join('static', 'uploads', 'profiles')
    os.makedirs(upload_folder, exist_ok=True)
    file_path = os.path.join(upload_folder, unique_filename)
    file.save(file_path)
    
    db_path = f"/{upload_folder}/{unique_filename}".replace('\\', '/')
    
    conn = get_db_connection()
    cursor = conn.cursor(buffered=True)
    cursor.execute("UPDATE users SET profile_pic = %s WHERE id = %s", (db_path, user_id))
    conn.commit()
    cursor.close(); conn.close()
    
    return jsonify({"success": True, "profile_pic": db_path})

def log_activity(cursor, type_name, fullname):
    try:
        actor_id = session.get('user_id')
        cursor.execute("INSERT INTO activities (type, fullname, actor_id) VALUES (%s, %s, %s)", (type_name, fullname, actor_id))
    except Exception as e:
        print("Activity Log Error:", e)


@app.route('/api/admin/stats', methods=['GET'])
def admin_stats():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "DB Error"}), 500
    cursor = conn.cursor(dictionary=True, buffered=True)
    admin_id = session.get('user_id')
    
    # Count ALL students in the system (including self-registered)
    cursor.execute("SELECT COUNT(*) as c FROM users WHERE role='student'")
    students = cursor.fetchone()['c']
    
    # Faculty and Courses can still be filtered by creator if desired, 
    # but usually admin wants to see the whole system.
    cursor.execute("SELECT COUNT(*) as c FROM users WHERE role='teacher'")
    teachers = cursor.fetchone()['c']
    cursor.execute("SELECT COUNT(*) as c FROM courses")
    courses = cursor.fetchone()['c']

    cursor.close(); conn.close()
    return jsonify({"students": students, "teachers": teachers, "courses": courses})

@app.route('/api/admin/departments', methods=['GET', 'POST'])
def admin_departments():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    
    if request.method == 'GET':
        cursor.execute("SELECT * FROM departments ORDER BY name")
        depts = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify(depts)
        
    if request.method == 'POST':
        data = request.json
        name = data.get('name', '').strip()
        fees = data.get('fees', 0)
        if not name:
            return jsonify({"error": "Name required"}), 400
        try:
            cursor.execute("INSERT INTO departments (name, fees) VALUES (%s, %s)", (name, fees))
            conn.commit()
            cursor.close(); conn.close()
            return jsonify({"success": True})
        except Exception as e:
            return jsonify({"error": str(e)}), 400

@app.route('/api/admin/departments/<int:dept_id>', methods=['PUT', 'DELETE'])
def manage_dept_by_id(dept_id):
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(buffered=True)
    
    if request.method == 'DELETE':
        cursor.execute("DELETE FROM departments WHERE id = %s", (dept_id,))
        conn.commit()
        cursor.close(); conn.close()
        return jsonify({"success": True})
        
    if request.method == 'PUT':
        data = request.json
        name = data.get('name', '').strip()
        fees = data.get('fees', 0)
        if not name:
            return jsonify({"error": "Name required"}), 400
        cursor.execute("UPDATE departments SET name = %s, fees = %s WHERE id = %s", (name, fees, dept_id))
        conn.commit()
        cursor.close(); conn.close()
        return jsonify({"success": True})

@app.route('/api/admin/activities', methods=['GET'])
def admin_activities():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    admin_id = session.get('user_id')
    cursor = conn.cursor(dictionary=True, buffered=True)
    cursor.execute("SELECT * FROM activities WHERE actor_id = %s AND seen = FALSE ORDER BY created_at DESC LIMIT 10", (admin_id,))
    acts = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify(acts)

@app.route('/api/admin/activities/mark-seen/<int:id>', methods=['POST'])
def mark_activity_seen(id):
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(buffered=True)
    cursor.execute("UPDATE activities SET seen = TRUE WHERE id = %s", (id,))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/login-history', methods=['GET'])
def admin_login_history():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    if not conn:
        return jsonify([])
    cursor = conn.cursor(dictionary=True, buffered=True)
    # Show ALL login history for audit trail
    cursor.execute("SELECT * FROM login_history ORDER BY created_at DESC LIMIT 50")
    history = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify(history)


@app.route('/api/teacher/profile', methods=['GET', 'PUT'])
def teacher_profile():
    if session.get('role') != 'teacher':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    if request.method == 'GET':
        cursor.execute("SELECT username, fullname, email, profile_pic FROM users WHERE id = %s", (session.get('user_id'),))
        user = cursor.fetchone()
        cursor.close(); conn.close()
        return jsonify(user or {})
    data = request.json
    cursor.execute("UPDATE users SET fullname=%s, email=%s WHERE id=%s", (data.get('fullname'), data.get('email'), session.get('user_id')))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/teacher/change-password', methods=['POST'])
def teacher_change_password():
    if session.get('role') != 'teacher':
        return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    cursor.execute("SELECT password FROM users WHERE id = %s", (session.get('user_id'),))
    user = cursor.fetchone()
    if user['password'] != data.get('old_password'):
        cursor.close(); conn.close()
        return jsonify({"error": "Incorrect old password"}), 400
    cursor.execute("UPDATE users SET password=%s WHERE id=%s", (data.get('new_password'), session.get('user_id')))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/student/profile', methods=['GET', 'PUT'])
def student_profile():
    if session.get('role') != 'student':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    if request.method == 'GET':
        cursor.execute("SELECT username, fullname, email, profile_pic FROM users WHERE id = %s", (session.get('user_id'),))
        user = cursor.fetchone()
        cursor.close(); conn.close()
        return jsonify(user or {})
    data = request.json
    cursor.execute("UPDATE users SET fullname=%s, email=%s WHERE id=%s", (data.get('fullname'), data.get('email'), session.get('user_id')))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/student/change-password', methods=['POST'])
def student_change_password():
    if session.get('role') != 'student':
        return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    cursor.execute("SELECT password FROM users WHERE id = %s", (session.get('user_id'),))
    user = cursor.fetchone()
    if user['password'] != data.get('old_password'):
        cursor.close(); conn.close()
        return jsonify({"error": "Incorrect old password"}), 400
    cursor.execute("UPDATE users SET password=%s WHERE id=%s", (data.get('new_password'), session.get('user_id')))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/profile', methods=['GET', 'PUT'])
def admin_profile():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    if request.method == 'GET':
        cursor.execute("SELECT username, fullname, email, profile_pic FROM users WHERE id = %s", (session.get('user_id'),))
        user = cursor.fetchone()
        cursor.close(); conn.close()
        return jsonify(user or {})
    data = request.json
    cursor.execute("UPDATE users SET fullname=%s, email=%s WHERE id=%s", (data.get('fullname'), data.get('email'), session.get('user_id')))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/change-password', methods=['POST'])
def admin_change_password():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    cursor.execute("SELECT password FROM users WHERE id = %s", (session.get('user_id'),))
    user = cursor.fetchone()
    if user['password'] != data.get('old_password'):
        cursor.close(); conn.close()
        return jsonify({"error": "Incorrect old password"}), 400
    cursor.execute("UPDATE users SET password=%s WHERE id=%s", (data.get('new_password'), session.get('user_id')))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/create-admin', methods=['POST'])
def create_admin():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500
    
    try:
        cursor = conn.cursor(buffered=True)
        admin_id = session.get('user_id')
        
        # Check if username already exists
        cursor.execute("SELECT id FROM users WHERE username = %s", (data.get('username'),))
        if cursor.fetchone():
            cursor.close(); conn.close()
            return jsonify({"error": "Username already exists"}), 400

        cursor.execute("INSERT INTO users (fullname, username, email, password, role, created_by) VALUES (%s, %s, %s, %s, 'admin', %s)", 
                       (data.get('fullname'), data.get('username'), data.get('email'), data.get('password'), admin_id))
        
        log_activity(cursor, 'admin auth', data.get('fullname'))
        conn.commit()
        cursor.close(); conn.close()
        return jsonify({"success": True})
    except mysql.connector.Error as err:
        return jsonify({"error": f"Database error: {err.msg}"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/admin/students', methods=['GET', 'POST'])
def manage_students():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    admin_id = session.get('user_id')
    if request.method == 'GET':
        # Show ALL students in the system
        cursor.execute("SELECT id, username, fullname, email, department, payment_status, mobile, gender, marksheet10, marksheet12, aadhar_card, profile_pic FROM users WHERE role = 'student'")
        students = cursor.fetchall()

        cursor.close(); conn.close()
        return jsonify(students)
    data = request.json
    cursor.execute("INSERT INTO users (fullname, username, email, password, role, created_by, department) VALUES (%s, %s, %s, %s, 'student', %s, %s)", 
                   (data.get('fullname'), data.get('username'), data.get('email'), data.get('password'), admin_id, data.get('department')))

    log_activity(cursor, 'student', data.get('fullname'))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/students/<int:id>', methods=['PUT', 'DELETE'])
def student_by_id(id):
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(buffered=True)
    if request.method == 'DELETE':
        cursor.execute("DELETE FROM users WHERE id = %s AND role = 'student'", (id,))
        log_activity(cursor, 'student removed', str(id))
        conn.commit()
        cursor.close(); conn.close()
        return jsonify({"success": True})
    data = request.json
    cursor.execute(
        "UPDATE users SET fullname=%s, email=%s, username=%s, department=%s WHERE id=%s AND role='student'",
        (data.get('fullname'), data.get('email'), data.get('username'), data.get('department'), id)
    )

    if data.get('password'):
        cursor.execute("UPDATE users SET password=%s WHERE id=%s", (data.get('password'), id))
    log_activity(cursor, 'student updated', data.get('fullname', str(id)))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/teachers', methods=['GET', 'POST'])
def manage_teachers():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    admin_id = session.get('user_id')
    if request.method == 'GET':
        # Show ALL faculty in the system
        cursor.execute("SELECT id, username, fullname, email, department FROM users WHERE role = 'teacher'")
        teachers = cursor.fetchall()

        cursor.close(); conn.close()
        return jsonify(teachers)
    data = request.json
    cursor.execute("INSERT INTO users (fullname, username, email, password, role, created_by, department) VALUES (%s, %s, %s, %s, 'teacher', %s, %s)", 
                   (data.get('fullname'), data.get('username'), data.get('email'), data.get('password'), admin_id, data.get('department')))

    log_activity(cursor, 'teacher', data.get('fullname'))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/teachers/<int:id>', methods=['PUT', 'DELETE'])
def teacher_by_id(id):
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(buffered=True)
    if request.method == 'DELETE':
        cursor.execute("DELETE FROM users WHERE id = %s AND role = 'teacher'", (id,))
        log_activity(cursor, 'teacher removed', str(id))
        conn.commit()
        cursor.close(); conn.close()
        return jsonify({"success": True})
    data = request.json
    cursor.execute(
        "UPDATE users SET fullname=%s, email=%s, username=%s, department=%s WHERE id=%s AND role='teacher'",
        (data.get('fullname'), data.get('email'), data.get('username'), data.get('department'), id)
    )

    if data.get('password'):
        cursor.execute("UPDATE users SET password=%s WHERE id=%s", (data.get('password'), id))
    log_activity(cursor, 'teacher updated', data.get('fullname', str(id)))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/courses', methods=['GET', 'POST'])
def manage_courses():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    admin_id = session.get('user_id')
    if request.method == 'GET':
        # Show ALL subjects in the system
        cursor.execute("SELECT c.id, c.code, c.name, c.department, c.teacher_id, u.fullname as teacher_name FROM courses c LEFT JOIN users u ON c.teacher_id = u.id")
        courses = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify(courses)
    data = request.json
    cursor.execute("INSERT INTO courses (code, name, department, created_by) VALUES (%s, %s, %s, %s)", 
                   (data.get('code'), data.get('name'), data.get('department'), admin_id))
    log_activity(cursor, 'subject created', data.get('name'))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/courses/<int:id>', methods=['PUT', 'DELETE'])
def course_by_id(id):
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    cursor.execute("SELECT id, name FROM courses WHERE id = %s", (id,))
    course = cursor.fetchone()
    if not course:
        cursor.close(); conn.close()
        return jsonify({"error": "Course not found"}), 404
    if request.method == 'DELETE':
        cursor.execute("DELETE FROM courses WHERE id = %s", (id,))
        log_activity(cursor, 'course dropped', course['name'])
        conn.commit()
        cursor.close(); conn.close()
        return jsonify({"success": True})
    data = request.json
    cursor.execute("UPDATE courses SET code=%s, name=%s, department=%s WHERE id=%s", (data.get('code'), data.get('name'), data.get('department'), id))
    log_activity(cursor, 'subject updated', data.get('name', course['name']))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/assign-teacher', methods=['POST'])
def assign_teacher():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor(buffered=True)
    t_id = data.get('teacher_id') or None
    cursor.execute("UPDATE courses SET teacher_id = %s WHERE id = %s", (t_id, data.get('course_id')))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/events', methods=['GET'])
def get_events():
    # Campus events should be visible to everyone
    conn = get_db_connection()
    if not conn: return jsonify({"error": "DB Connection Error"}), 500
    cursor = conn.cursor(dictionary=True, buffered=True)
    cursor.execute("SELECT * FROM events ORDER BY event_date ASC")
    events = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify(events)

@app.route('/api/admin/events', methods=['POST'])
def add_event():
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor(buffered=True)
    cursor.execute("INSERT INTO events (title, description, event_date, location, image_url, created_by) VALUES (%s, %s, %s, %s, %s, %s)",
                   (data.get('title'), data.get('description'), data.get('event_date'), data.get('location'), data.get('image_url'), session.get('user_id')))
    log_activity(cursor, 'event created', data.get('title'))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/events/<int:id>', methods=['DELETE'])
def delete_event(id):
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(buffered=True)
    cursor.execute("DELETE FROM events WHERE id = %s AND created_by = %s", (id, session.get('user_id')))
    log_activity(cursor, 'event removed', str(id))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/notices', methods=['GET', 'POST'])
def notices():
    if not session.get('logged_in'): return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    user_role = session.get('role')
    user_id = session.get('user_id')
    
    if request.method == 'GET':
        unread_only = request.args.get('unread_only') == 'true'
        if user_role == 'admin':
            cursor.execute("SELECT * FROM notices ORDER BY created_at DESC")
        elif user_role == 'teacher':
            cursor.execute("SELECT * FROM notices WHERE role IN ('all', 'teacher') ORDER BY created_at DESC")
        else: # student
            if unread_only:
                cursor.execute("""
                    SELECT n.* FROM notices n 
                    LEFT JOIN notice_reads nr ON n.id = nr.notice_id AND nr.student_id = %s
                    WHERE n.role IN ('all', 'student') AND nr.notice_id IS NULL
                    ORDER BY n.created_at DESC
                """, (user_id,))
            else:
                cursor.execute("SELECT * FROM notices WHERE role IN ('all', 'student') ORDER BY created_at DESC")
        data = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify(serialize_db_data(data))
        
    if user_role not in ['admin', 'teacher']: 
        cursor.close(); conn.close()
        return jsonify({"error": "Unauthorized"}), 401
        
    data = request.json
    cursor.execute("INSERT INTO notices (title, content, role, created_by, created_by_id) VALUES (%s, %s, %s, %s, %s)", 
                   (data.get('title'), data.get('content'), data.get('role'), session.get('username'), user_id))
    log_activity(cursor, 'bulletin posted', data.get('title'))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/admin/notices/<int:id>', methods=['DELETE'])
def delete_notice(id):
    if session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(buffered=True)
    cursor.execute("DELETE FROM notices WHERE id = %s", (id,))
    log_activity(cursor, 'bulletin removed', str(id))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})
        
@app.route('/api/notices/mark-read', methods=['POST'])
def mark_notice_read():
    if not session.get('logged_in'): return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    notice_id = data.get('notice_id')
    student_id = session.get('user_id')
    
    if not notice_id: return jsonify({"error": "Notice ID required"}), 400
    
    conn = get_db_connection()
    cursor = conn.cursor(buffered=True)
    try:
        # Ignore if already marked (INSERT IGNORE style or just check)
        cursor.execute("INSERT IGNORE INTO notice_reads (student_id, notice_id) VALUES (%s, %s)", (student_id, notice_id))
        conn.commit()
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close(); conn.close()
    return jsonify({"success": True})


@app.route('/api/teacher/dashboard', methods=['GET'])
def teacher_api_dashboard():
    if session.get('role') != 'teacher': return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    cursor.execute("SELECT id, code, name, department FROM courses WHERE teacher_id = %s", (session.get('user_id'),))
    courses = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify({"courses": courses})

@app.route('/api/teacher/course-students/<int:course_id>', methods=['GET'])
def get_course_students(course_id):
    if session.get('role') != 'teacher': return jsonify({"error": "Unauthorized"}), 401
    teacher_id = session.get('user_id')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    
    # Verify course ownership
    cursor.execute("SELECT id FROM courses WHERE id = %s AND teacher_id = %s", (course_id, teacher_id))
    if not cursor.fetchone():
        cursor.close(); conn.close()
        return jsonify({"error": "You do not teach this course"}), 403
    
    # Get enrolled students
    cursor.execute("""
        SELECT u.id, u.fullname, u.username, u.email 
        FROM users u
        JOIN enrolments e ON u.id = e.student_id
        WHERE e.course_id = %s
    """, (course_id,))
    students = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify(students)

@app.route('/api/teacher/attendance/records', methods=['GET'])
def get_attendance_records():
    if session.get('role') != 'teacher': return jsonify({"error": "Unauthorized"}), 401
    course_id = request.args.get('course_id')
    date = request.args.get('date')
    if not course_id or not date: return jsonify({"error": "Missing params"}), 400
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    cursor.execute("SELECT student_id, status FROM attendance WHERE course_id = %s AND date = %s", (course_id, date))
    records = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify(records)

@app.route('/api/teacher/attendance/batch', methods=['POST'])
def save_attendance_batch():
    if session.get('role') != 'teacher': return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    course_id = data.get('course_id')
    date = data.get('date')
    students = data.get('students') # List of {id, status}
    
    if not course_id or not date or not students:
        return jsonify({"error": "Incomplete data"}), 400
        
    teacher_id = session.get('user_id')
    conn = get_db_connection()
    cursor = conn.cursor(buffered=True)
    
    # Verify ownership
    cursor.execute("SELECT id FROM courses WHERE id = %s AND teacher_id = %s", (course_id, teacher_id))
    if not cursor.fetchone():
        cursor.close(); conn.close()
        return jsonify({"error": "Course access denied"}), 403
        
    try:
        for s in students:
            # Fetch name if missing
            student_name = s.get('name')
            if not student_name:
                cursor.execute("SELECT fullname FROM users WHERE id = %s", (s['id'],))
                res = cursor.fetchone()
                student_name = res[0] if res else 'Unknown'

            # Upsert logic (Delete if exists, then insert)
            cursor.execute("DELETE FROM attendance WHERE student_id = %s AND course_id = %s AND date = %s", 
                           (s['id'], course_id, date))
            cursor.execute("INSERT INTO attendance (student_id, student_name, course_id, date, status) VALUES (%s, %s, %s, %s, %s)",
                           (s['id'], student_name, course_id, date, s['status']))

        conn.commit()
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close(); conn.close()
        
    return jsonify({"success": True})

@app.route('/api/teacher/export/attendance', methods=['GET'])
def export_attendance():
    if session.get('role') != 'teacher': return "Unauthorized", 401
    course_id = request.args.get('course_id')
    if not course_id: return "Missing course ID", 400
    
    teacher_id = session.get('user_id')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    
    # Verify ownership
    cursor.execute("SELECT name FROM courses WHERE id = %s AND teacher_id = %s", (course_id, teacher_id))
    course = cursor.fetchone()
    if not course:
        cursor.close(); conn.close()
        return "Unauthorized course access", 403
        
    cursor.execute("""
        SELECT a.date, u.fullname, a.status 
        FROM attendance a
        JOIN users u ON a.student_id = u.id
        WHERE a.course_id = %s
        ORDER BY a.date DESC, u.fullname ASC
    """, (course_id,))
    records = cursor.fetchall()
    cursor.close(); conn.close()
    
    if not records:
        return "No records found to export.", 404

    # Generate CSV
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Date', 'Student Name', 'Status'])
    for r in records:
        writer.writerow([r['date'], r['fullname'], r['status'].upper()])
    
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-disposition": f"attachment; filename=attendance_{course['name'].replace(' ','_')}.csv"}
    )



@app.route('/api/student/dashboard', methods=['GET'])
def student_api_dashboard():
    if session.get('role') != 'student': return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    student_id = session.get('user_id')
    
    # Get user info
    cursor.execute("SELECT fullname, username, department FROM users WHERE id = %s", (student_id,))
    user = cursor.fetchone()
    
    # Get enrolled courses
    cursor.execute("""
        SELECT c.id, c.code, c.name, u.fullname as teacher_name 
        FROM enrolments e
        JOIN courses c ON e.course_id = c.id
        LEFT JOIN users u ON c.teacher_id = u.id
        WHERE e.student_id = %s
    """, (student_id,))
    courses = cursor.fetchall()

    # Get attendance stats
    cursor.execute("SELECT COUNT(*) as total FROM attendance WHERE student_id = %s", (student_id,))
    total_att = cursor.fetchone()['total']
    cursor.execute("SELECT COUNT(*) as present FROM attendance WHERE student_id = %s AND status = 'present'", (student_id,))
    present_att = cursor.fetchone()['present']
    
    attendance_pct = 0
    if total_att > 0:
        attendance_pct = round((present_att / total_att) * 100)

    cursor.close(); conn.close()
    return jsonify({
        "fullname": user['fullname'] or user['username'],
        "department": user['department'],
        "courses": courses,
        "attendance": attendance_pct
    })

@app.route('/api/student/courses', methods=['GET'])
def student_all_courses():
    if session.get('role') != 'student': return jsonify({"error": "Unauthorized"}), 401
    student_id = session.get('user_id')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    
    # Get student's department
    cursor.execute("SELECT department FROM users WHERE id = %s", (student_id,))
    student = cursor.fetchone()
    
    if not student or not student['department']:
        cursor.close(); conn.close()
        return jsonify([])
    
    # Get all courses matching the student's department (Case Insensitive)
    # Also join with users to get teacher names
    cursor.execute("""
        SELECT c.id, c.code, c.name, c.department, u.fullname as teacher_name
        FROM courses c
        LEFT JOIN users u ON c.teacher_id = u.id
        WHERE LOWER(c.department) = LOWER(%s)
    """, (student['department'],))
    courses = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify(serialize_db_data(courses))

@app.route('/api/student/enroll', methods=['POST'])
def student_enroll():
    if session.get('role') != 'student': return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    course_id = data.get('course_id')
    student_id = session.get('user_id')
    if not course_id: return jsonify({"error": "Course ID required"}), 400
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    try:
        # Check if already enrolled
        cursor.execute("SELECT * FROM enrolments WHERE student_id = %s AND course_id = %s", (student_id, course_id))
        if cursor.fetchone():
            cursor.close(); conn.close()
            return jsonify({"error": "Already enrolled"}), 400
            
        # Verify department match
        cursor.execute("SELECT department FROM courses WHERE id = %s", (course_id,))
        course = cursor.fetchone()
        cursor.execute("SELECT department FROM users WHERE id = %s", (student_id,))
        student = cursor.fetchone()
        
        if not course or not student or (course['department'] or '').lower() != (student['department'] or '').lower():
            cursor.close(); conn.close()
            return jsonify({"error": "You can only enroll in subjects within your own department."}), 403
            
        cursor.execute("INSERT INTO enrolments (student_id, course_id) VALUES (%s, %s)", (student_id, course_id))
        conn.commit()
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if cursor: cursor.close()
        if conn: conn.close()
    return jsonify({"success": True})



@app.route('/api/chat/contacts', methods=['GET'])
def chat_contacts():
    if not session.get('logged_in'): return jsonify({"error": "Unauthorized"}), 401
    student_id = session.get('user_id')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    
    if session.get('role') == 'student':
        # Students only see teachers of courses they are enrolled in
        cursor.execute("""
            SELECT DISTINCT u.id, u.fullname, u.username, u.role 
            FROM users u
            JOIN courses c ON u.id = c.teacher_id
            JOIN enrolments e ON c.id = e.course_id
            WHERE e.student_id = %s AND u.role = 'teacher'
        """, (student_id,))
    else:
        # Teachers see students enrolled in their courses
        cursor.execute("""
            SELECT DISTINCT u.id, u.fullname, u.username, u.role 
            FROM users u
            JOIN enrolments e ON u.id = e.student_id
            JOIN courses c ON e.course_id = c.id
            WHERE c.teacher_id = %s AND u.role = 'student'
        """, (session.get('user_id'),))
        
    contacts = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify(serialize_db_data(contacts))

@app.route('/api/chat/history', methods=['GET'])
def chat_history():
    if not session.get('logged_in'): return jsonify({"error": "Unauthorized"}), 401
    tid = request.args.get('target_id')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    cursor.execute("SELECT * FROM messages WHERE (sender_id=%s AND target_id=%s) OR (sender_id=%s AND target_id=%s) ORDER BY created_at ASC", (session.get('user_id'), tid, tid, session.get('user_id')))
    messages = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify(serialize_db_data(messages))

@app.route('/api/chat/send', methods=['POST'])
def chat_send():
    if not session.get('logged_in'): return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor(buffered=True)
    cursor.execute("INSERT INTO messages (sender_id, sender_role, target_id, target_role, content) VALUES (%s,%s,%s,%s,%s)", (session.get('user_id'), session.get('role'), data.get('target_id'), data.get('target_role'), data.get('content')))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/teacher/materials', methods=['GET', 'POST'])
def teacher_materials():
    if session.get('role') != 'teacher': return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    if request.method == 'GET':
        cursor.execute("""
            SELECT m.*, c.name as course_name 
            FROM materials m
            JOIN courses c ON m.course_id = c.id
            WHERE c.teacher_id = %s
            ORDER BY m.created_at DESC
        """, (session.get('user_id'),))
        data = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify(data)
    

    if request.is_json:
        data = request.json
        course_id = data.get('course_id')
        title = data.get('title')
        m_type = data.get('type')
        content = data.get('content')
    else:
        course_id = request.form.get('course_id')
        title = request.form.get('title')
        m_type = request.form.get('type')
        content = request.form.get('content')
        
        file = request.files.get('file')
        if file and file.filename != '':
            filename = secure_filename(file.filename)
            upload_folder = os.path.join('static', 'uploads', 'materials')
            os.makedirs(upload_folder, exist_ok=True)
            file_path = os.path.join(upload_folder, filename)
            file.save(file_path)
            content = f"/{upload_folder}/{filename}".replace('\\', '/')

    cursor.execute("INSERT INTO materials (course_id, title, type, content) VALUES (%s, %s, %s, %s)",
                   (course_id, title, m_type, content))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/teacher/materials/<int:id>', methods=['DELETE'])
def delete_material(id):
    if session.get('role') != 'teacher': return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(buffered=True)
    cursor.execute("""
        SELECT m.id FROM materials m 
        JOIN courses c ON m.course_id = c.id 
        WHERE m.id = %s AND c.teacher_id = %s
    """, (id, session.get('user_id')))
    if not cursor.fetchone():
        cursor.close(); conn.close()
        return jsonify({"error": "Unauthorized"}), 403
    
    cursor.execute("DELETE FROM materials WHERE id = %s", (id,))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/teacher/exams', methods=['GET', 'POST'])
def teacher_exams():
    if session.get('role') != 'teacher': return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    if request.method == 'GET':
        cursor.execute("""
            SELECT e.*, c.name as course_name 
            FROM exams e
            JOIN courses c ON e.course_id = c.id
            WHERE c.teacher_id = %s
            ORDER BY e.created_at DESC
        """, (session.get('user_id'),))
        data = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify(data)
    
    data = request.json
    cursor.execute("INSERT INTO exams (course_id, title, duration, questions_json) VALUES (%s, %s, %s, %s)",
                   (data.get('course_id'), data.get('title'), data.get('duration'), json.dumps(data.get('questions'))))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/teacher/assignments', methods=['GET', 'POST'])
def teacher_assignments():
    if session.get('role') != 'teacher': return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    if request.method == 'GET':
        try:
            cursor.execute("""
                SELECT a.*, c.name as course_name 
                FROM assignments a
                JOIN courses c ON a.course_id = c.id
                WHERE c.teacher_id = %s
                ORDER BY a.created_at DESC
            """, (session.get('user_id'),))
            data = cursor.fetchall()
            cursor.close(); conn.close()
            return jsonify(serialize_db_data(data))
        except Exception as e:
            print("GET Assignments Error:", e)
            if cursor: cursor.close()
            if conn: conn.close()
            return jsonify({"error": str(e)}), 500
    
    try:
        data = request.json
        due_date = data.get('due_date')
        if due_date:
            due_date = due_date.replace('T', ' ')
            if len(due_date) == 16: # YYYY-MM-DD HH:MM
                due_date += ':00'
        
        cursor.execute("INSERT INTO assignments (course_id, title, description, due_date) VALUES (%s, %s, %s, %s)",
                       (data.get('course_id'), data.get('title'), data.get('description'), due_date))
        conn.commit()
        cursor.close(); conn.close()
        return jsonify({"success": True})
    except Exception as e:
        print("Assignment Error:", e)
        if conn: conn.rollback()
        if cursor: cursor.close()
        if conn: conn.close()
        return jsonify({"error": str(e)}), 500

@app.route('/api/teacher/submissions/<int:assignment_id>', methods=['GET'])
def get_submissions(assignment_id):
    if session.get('role') != 'teacher': return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    cursor.execute("""
        SELECT a.id FROM assignments a 
        JOIN courses c ON a.course_id = c.id 
        WHERE a.id = %s AND c.teacher_id = %s
    """, (assignment_id, session.get('user_id')))
    if not cursor.fetchone():
        cursor.close(); conn.close()
        return jsonify({"error": "Unauthorized"}), 403
        
    cursor.execute("""
        SELECT s.*, u.fullname as student_name, u.email 
        FROM submissions s
        JOIN users u ON s.student_id = u.id
        WHERE s.assignment_id = %s
        ORDER BY s.submitted_at DESC
    """, (assignment_id,))
    data = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify(data)

@app.route('/api/submissions/<int:id>/grade', methods=['POST'])
def grade_submission_api(id):
    if session.get('role') != 'teacher': return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    grade = data.get('grade')
    conn = get_db_connection()
    cursor = conn.cursor(buffered=True)
    cursor.execute("UPDATE submissions SET grade = %s WHERE id = %s", (grade, id))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/view-submission/<int:id>', methods=['GET'])
def view_submission(id):
    if not session.get('logged_in'): return "Unauthorized", 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    cursor.execute("SELECT file_path FROM submissions WHERE id = %s", (id,))
    sub = cursor.fetchone()
    cursor.close(); conn.close()
    if not sub or not sub['file_path']: return "File not found", 404
    
    # Extract directory and filename
    file_path = sub['file_path']
    # If the path starts with static/, we serve from static
    # If it's relative like 'uploads/...', we handle accordingly
    directory = os.path.dirname(file_path)
    filename = os.path.basename(file_path)
    
    return send_from_directory(directory, filename)

# --- Additional Student Routes ---

@app.route('/api/student/attendance/history', methods=['GET'])
def student_attendance_history():
    if session.get('role') != 'student': return jsonify({"error": "Unauthorized"}), 401
    student_id = session.get('user_id')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    cursor.execute("""
        SELECT a.date, a.status, c.name as course_name 
        FROM attendance a
        JOIN courses c ON a.course_id = c.id
        WHERE a.student_id = %s
        ORDER BY a.date DESC
    """, (student_id,))
    data = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify(serialize_db_data(data))

@app.route('/api/student/materials', methods=['GET'])
def student_materials():
    if session.get('role') != 'student': return jsonify({"error": "Unauthorized"}), 401
    student_id = session.get('user_id')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    cursor.execute("""
        SELECT m.*, c.name as course_name 
        FROM materials m
        JOIN enrolments e ON m.course_id = e.course_id
        JOIN courses c ON m.course_id = c.id
        WHERE e.student_id = %s
        ORDER BY m.created_at DESC
    """, (student_id,))
    data = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify(serialize_db_data(data))

@app.route('/api/student/exams/<int:course_id>', methods=['GET'])
def student_course_exams(course_id):
    if session.get('role') != 'student': return jsonify({"error": "Unauthorized"}), 401
    student_id = session.get('user_id')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    # Using MAX(er.score) to avoid duplicates if a student took an exam multiple times
    cursor.execute("""
        SELECT e.*, MAX(er.score) as my_score, MAX(er.total_ques) as total_ques 
        FROM exams e
        LEFT JOIN exam_results er ON e.id = er.exam_id AND er.student_id = %s
        WHERE e.course_id = %s
        GROUP BY e.id
    """, (student_id, course_id))
    data = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify(serialize_db_data(data))


@app.route('/api/exams/<int:id>', methods=['GET'])
def get_exam_details(id):
    if not session.get('logged_in'): return jsonify({"error": "Unauthorized"}), 401
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    cursor.execute("SELECT * FROM exams WHERE id = %s", (id,))
    exam = cursor.fetchone()
    if not exam:
        cursor.close(); conn.close()
        return jsonify({"error": "Exam not found"}), 404
    
    try:
        questions = json.loads(exam['questions_json'] or '[]')
        # Security: Strip correct answers before sending to student
        for q in questions:
            q.pop('correct_answer', None)
            q.pop('correct', None)
        exam['questions'] = questions
    except:
        exam['questions'] = []

    # Don't send raw json string either
    exam.pop('questions_json', None)

    cursor.close(); conn.close()
    return jsonify(serialize_db_data(exam))

@app.route('/api/exams/<int:id>/submit', methods=['POST'])
def submit_exam_api(id):
    if session.get('role') != 'student': return jsonify({"error": "Unauthorized"}), 401
    student_id = session.get('user_id')
    data = request.json
    answers = data.get('answers') # Dict of {question_id: answer_value}
    
    conn = get_db_connection()
    if not conn: return jsonify({"error": "DB Connection Error"}), 500
    cursor = conn.cursor(dictionary=True, buffered=True)
    cursor.execute("SELECT questions_json FROM exams WHERE id = %s", (id,))
    exam = cursor.fetchone()
    
    if not exam or not exam['questions_json']:
        cursor.close(); conn.close()
        return jsonify({"error": "Exam details missing"}), 404

    questions = json.loads(exam['questions_json'])
    score = 0
    for q in questions:
        q_id = str(q.get('id'))
        # Try both 'correct_answer' and 'correct' for backward compatibility during transition
        correct = q.get('correct_answer') or q.get('correct')
        if answers.get(q_id) == correct:
            score += 1
    
    cursor.execute("INSERT INTO exam_results (student_id, exam_id, score, total_ques) VALUES (%s, %s, %s, %s)",
                   (student_id, id, score, len(questions)))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"score": score, "total": len(questions)})

@app.route('/api/student/assignments/<int:course_id>', methods=['GET'])
def student_course_assignments(course_id):
    if session.get('role') != 'student': return jsonify({"error": "Unauthorized"}), 401
    student_id = session.get('user_id')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    # Fetch assignments and the LATEST submission for each
    cursor.execute("""
        SELECT a.*, s.submitted_at, s.grade, s.id as submission_id 
        FROM assignments a
        LEFT JOIN (
            SELECT * FROM submissions 
            WHERE (assignment_id, student_id, id) IN (
                SELECT assignment_id, student_id, MAX(id) 
                FROM submissions 
                GROUP BY assignment_id, student_id
            )
        ) s ON a.id = s.assignment_id AND s.student_id = %s
        WHERE a.course_id = %s
    """, (student_id, course_id))
    data = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify(serialize_db_data(data))


@app.route('/api/student/assignments/<int:id>/submit', methods=['POST'])
def submit_assignment(id):
    if session.get('role') != 'student': return jsonify({"error": "Unauthorized"}), 401
    student_id = session.get('user_id')
    file = request.files.get('file')
    if not file: return jsonify({"error": "No file"}), 400
    
    upload_folder = os.path.join('uploads', 'assignments')
    os.makedirs(upload_folder, exist_ok=True)
    filename = secure_filename(f"{id}_{student_id}_{file.filename}")
    file_path = os.path.join(upload_folder, filename).replace('\\', '/')
    
    file.save(file_path)
    
    conn = get_db_connection()
    cursor = conn.cursor(buffered=True)
    cursor.execute("INSERT INTO submissions (assignment_id, student_id, file_path) VALUES (%s, %s, %s)",
                   (id, student_id, file_path))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})

@app.route('/api/student/ai-stats', methods=['GET'])
def student_ai_stats():
    if session.get('role') != 'student': return jsonify({"error": "Unauthorized"}), 401
    student_id = session.get('user_id')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    
    cursor.execute("SELECT date, status FROM attendance WHERE student_id = %s ORDER BY date ASC", (student_id,))
    all_att_raw = cursor.fetchall()
    
    attendance_trend = []
    if all_att_raw:
        running_present = 0
        for i, r in enumerate(all_att_raw):
            if r['status'] == 'present':
                running_present += 1
            # Only include the last 15 points for trend to avoid clutter, or sample them
            pct = round((running_present / (i + 1)) * 100, 1)
            attendance_trend.append({"date": str(r['date']), "percentage": pct})
        
        # Limit to last 10-15 records for the chart
        attendance_trend = attendance_trend[-15:]
    
    cursor.execute("""
        SELECT e.title, MAX(er.score) as my_score, MAX(er.total_ques) as total_ques
        FROM exam_results er
        JOIN exams e ON er.exam_id = e.id
        WHERE er.student_id = %s
        GROUP BY e.id
        ORDER BY MAX(er.id) DESC LIMIT 5
    """, (student_id,))
    exams = cursor.fetchall()
    
    cursor.execute("""
        SELECT a.id, MAX(s.submitted_at) as submitted_at 
        FROM assignments a
        JOIN enrolments e ON a.course_id = e.course_id
        LEFT JOIN submissions s ON a.id = s.assignment_id AND s.student_id = %s
        WHERE e.student_id = %s
        GROUP BY a.id
    """, (student_id, student_id))
    assignments = cursor.fetchall()

    cursor.execute("SELECT status FROM attendance WHERE student_id = %s", (student_id,))
    all_att = cursor.fetchall()
    total_att = len(all_att)
    present_att = len([r for r in all_att if r['status'] == 'present'])
    attendance_pct = (present_att / total_att * 100) if total_att > 0 else 0
    
    cursor.close(); conn.close()
    return jsonify(serialize_db_data({
        "attendance": attendance_trend,
        "attendance_pct": attendance_pct,
        "exams": exams,
        "assignments": assignments
    }))

@app.route('/predict', methods=['POST'])
def predict_performance():
    data = request.json
    attendance = data.get('attendance', 0)
    assignments = data.get('assignments', 0)
    exam_score = data.get('exam_score', 0)
    
    # Simple weighted logic for academic forecast
    score = (attendance * 0.3) + (assignments * 0.3) + (exam_score * 0.4)
    
    advice = "Maintain your current pace. Consistency is the key to academic success."
    if score > 80:
        prediction = "Outstanding"
        risk = "Low"
        confidence = 94
        if attendance < 85: advice = "Great grades! However, increasing attendance will ensure you don't miss critical final review sessions."
    elif score > 60:
        prediction = "Satisfactory"
        risk = "Moderate"
        confidence = 86
        if assignments < 70: advice = "Your exam scores are good, but pending assignments are pulling your average down. Focus on submissions."
        else: advice = "Steady performance. Focus on upcoming assessments to push for a High Distinction."
    else:
        prediction = "Needs Attention"
        risk = "High"
        confidence = 79
        if attendance < 60: advice = "Low attendance is your primary risk. Please contact your counselor to discuss your progress."
        elif assignments < 50: advice = "High risk due to missing coursework. Prioritize your assignment submissions immediately."
        else: advice = "Academic results are below threshold. We recommend joining the peer-tutoring sessions."
            
    return jsonify({
        "prediction": prediction,
        "risk": risk,
        "confidence": confidence,
        "advice": advice
    })


@app.route('/api/support', methods=['POST'])
def api_support():
    data = request.json
    name = data.get('name')
    email = data.get('email')
    message = data.get('message')
    
    if not name or not email or not message:
        return jsonify({"error": "All fields are required"}), 400
        
    conn = get_db_connection()
    if not conn: return jsonify({"error": "Database error"}), 500
    cursor = conn.cursor(buffered=True)
    cursor.execute("INSERT INTO support_messages (name, email, message) VALUES (%s, %s, %s)", 
                   (name, email, message))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True})


@app.route('/api/student/grades', methods=['GET'])
def get_all_student_grades():
    if session.get('role') != 'student': return jsonify({"error": "Unauthorized"}), 401
    student_id = session.get('user_id')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True, buffered=True)
    
    # Get all exams + results
    cursor.execute("""
        SELECT e.title as item_title, 'Exam' as item_type, c.name as course_name, 
               er.score as my_score, er.total_ques as total_score
        FROM exams e
        JOIN enrolments en ON e.course_id = en.course_id
        JOIN courses c ON e.course_id = c.id
        LEFT JOIN exam_results er ON e.id = er.exam_id AND er.student_id = %s
        WHERE en.student_id = %s
    """, (student_id, student_id))
    exams = cursor.fetchall()
    
    # Get all assignments + submissions
    cursor.execute("""
        SELECT a.title as item_title, 'Assignment' as item_type, c.name as course_name, 
               s.grade as my_score, 'Graded' as total_score, s.submitted_at
        FROM assignments a
        JOIN enrolments en ON a.course_id = en.course_id
        JOIN courses c ON a.course_id = c.id
        LEFT JOIN submissions s ON a.id = s.assignment_id AND s.student_id = %s
        WHERE en.student_id = %s
    """, (student_id, student_id))
    assignments = cursor.fetchall()
    
    cursor.close(); conn.close()
    return jsonify(serialize_db_data(exams + assignments))

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)
