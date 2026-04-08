from flask import Flask, render_template, request, redirect, session
import mysql.connector

from config import get_db_connection

app = Flask(__name__)
app.secret_key = "secret123"


@app.route('/')
def home():
    return render_template('role_select.html')

@app.route('/login/student', methods=['GET', 'POST'])
def student_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM students WHERE email=%s AND password=%s",
            (email, password)
        )
        user = cursor.fetchone()

        cursor.close()
        conn.close()

        if user:
            session['student'] = email
            return redirect('/student_dashboard')
        else:
            return render_template('student_login.html', error="Invalid Student Login")

    return render_template('student_login.html')

@app.route('/login/admin', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM admin WHERE email=%s AND password=%s",
            (email, password)
        )
        admin = cursor.fetchone()

        cursor.close()
        conn.close()

        if admin:
            session['admin'] = email
            return redirect('/admin_dashboard')
        else:
            return render_template('admin_login.html', error="Invalid Admin Login")

    return render_template('admin_login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        gender = request.form['gender']

        conn = get_db_connection()
        cursor = conn.cursor()

      
        cursor.execute("SELECT * FROM students WHERE email=%s", (email,))
        existing = cursor.fetchone()

        if existing:
            cursor.close()
            conn.close()
            return "Email already exists!"

      
        cursor.execute(
    "INSERT INTO students (name, email, password, gender) VALUES (%s, %s, %s, %s)",
    (name, email, password, gender)
)
        conn.commit()

        cursor.close()
        conn.close()

        return redirect('/')

    return render_template('student_register.html')


@app.route('/admin_register', methods=['GET', 'POST'])
def admin_register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        
        if not email.endswith('@saveethafaculty.com'):
            return "Only faculty emails allowed!"

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM admin WHERE email=%s", (email,))
        existing = cursor.fetchone()

        if existing:
            cursor.close()
            conn.close()
            return "Admin already exists!"

        
        cursor.execute(
            "INSERT INTO admin (name, email, password) VALUES (%s, %s, %s)",
            (name, email, password)
        )
        conn.commit()

        cursor.close()
        conn.close()

        return redirect('/')

    return render_template('admin_register.html')


@app.route('/student_dashboard')
def student_dashboard():
    if 'student' not in session:
        return redirect('/login/student')

    student_email = session['student']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

  
    cursor.execute("""
        SELECT students.*, rooms.room_no
        FROM students
        LEFT JOIN allocations 
            ON students.id = allocations.student_id
        LEFT JOIN rooms 
            ON allocations.room_id = rooms.id
        WHERE students.email=%s
    """, (student_email,))

    user = cursor.fetchone()

    if not user:
        return "User not found"

    student_id = user['id']
    student_gender = user['gender']

    
    cursor.execute("""
        SELECT * FROM rooms
        WHERE capacity > occupied
        AND LOWER(hostel_type) = LOWER(%s)
    """, (student_gender,))

    rooms = cursor.fetchall()

   
    cursor.execute("""
        SELECT * FROM room_requests
        WHERE student_id=%s
    """, (student_id,))

    requests = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        'student_dashboard.html',
        user=user,
        rooms=rooms,
        requests=requests
    )
@app.route('/student/profile')
def student_profile():
    if 'student' not in session:
        return redirect('/login/student')

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT students.*, rooms.room_no
        FROM students
        LEFT JOIN allocations ON students.id = allocations.student_id
        LEFT JOIN rooms ON allocations.room_id = rooms.id
        WHERE students.email=%s
    """, (session['student'],))

    user = cursor.fetchone()

    cursor.close()
    conn.close()

    return render_template('student_profile.html', user=user)


@app.route('/student/rooms')
def student_rooms():
    if 'student' not in session:
        return redirect('/login/student')

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT *, (capacity - occupied) AS vacancy
        FROM rooms
        WHERE capacity > occupied
    """)
    rooms = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('student_rooms.html', rooms=rooms)


@app.route('/student/requests')
def student_requests():
    if 'student' not in session:
        return redirect('/login/student')

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT id FROM students WHERE email=%s", (session['student'],))
    student = cursor.fetchone()

    cursor.execute("""
        SELECT requested_room, status
        FROM room_requests
        WHERE student_id=%s
    """, (student['id'],))

    requests = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('student_requests.html', requests=requests)


@app.route('/student/complaints')
def student_complaints():
    if 'student' not in session:
        return redirect('/login/student')

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT id FROM students WHERE email=%s", (session['student'],))
    student = cursor.fetchone()

    cursor.execute("""
        SELECT complaint_text, status
        FROM complaints
        WHERE student_id=%s
    """, (student['id'],))

    complaints = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('student_complaints.html', complaints=complaints)

@app.route('/request_room', methods=['POST'])
def request_room():
    if 'student' not in session:
        return redirect('/login/student')

    student_email = session['student']
    room_no = request.form['room_no']

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id, gender FROM students WHERE email=%s",
        (student_email,)
    )
    student = cursor.fetchone()

    student_id = student[0]
    user_gender = student[1]

    cursor.execute(
        "SELECT hostel_type FROM rooms WHERE room_no=%s",
        (room_no,)
    )
    room = cursor.fetchone()

    if room[0].strip().lower() != user_gender.strip().lower():
        return "❌ You can only request your hostel type!"

    cursor.execute(
        "INSERT INTO room_requests(student_id, requested_room) VALUES(%s,%s)",
        (student_id, room_no)
    )

    conn.commit()
    cursor.close()
    conn.close()

    return redirect('/student_dashboard')


@app.route('/admin_dashboard')
def admin_dashboard():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)


    cursor.execute("""
        SELECT 
            students.id, 
            students.name, 
            students.email,
            IFNULL(rooms.room_no, 'Not Assigned') AS room_no
        FROM students
        LEFT JOIN allocations 
            ON students.id = allocations.student_id
        LEFT JOIN rooms 
            ON allocations.room_id = rooms.id
    """)
    students = cursor.fetchall()

    cursor.execute("""
        SELECT 
            room_requests.*, 
            students.name 
        FROM room_requests
        JOIN students 
            ON room_requests.student_id = students.id
    """)
    requests = cursor.fetchall()

    cursor.execute("""
        SELECT 
            complaints.*, 
            students.name 
        FROM complaints
        JOIN students 
            ON complaints.student_id = students.id
    """)
    complaints = cursor.fetchall()

    cursor.execute("""
SELECT *,
       (capacity - occupied) AS vacancy
FROM rooms
""")
    rooms = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        'admin_dashboard.html',
        students=students,
        requests=requests,
        complaints=complaints,
        rooms=rooms
    )

@app.route('/resolve/<int:id>')
def resolve_complaint(id):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE complaints SET status='Resolved' WHERE id=%s",
        (id,)
    )

    conn.commit()
    cursor.close()
    conn.close()

    return redirect('/admin_dashboard')

@app.route('/reject/<int:id>')
def reject(id):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("UPDATE room_requests SET status='Rejected' WHERE id=%s", (id,))
    conn.commit()

    return redirect('/admin_dashboard')

@app.route('/update_room/<int:id>', methods=['POST'])
def update_room(id):
    room = request.form['room']

    cursor.execute("UPDATE students SET room_allocated=%s WHERE id=%s", (room, id))
    db.commit()

    return redirect('/admin_dashboard')

@app.route('/add_room', methods=['POST'])
def add_room():
    conn = get_db_connection()
    cursor = conn.cursor()

    room_no = request.form['room_no']
    capacity = request.form['capacity']
    floor = request.form['floor']
    sharing = request.form['sharing']
    hostel_name = request.form['hostel_name']
    hostel_type = request.form['hostel_type']

    cursor.execute("""
        INSERT INTO rooms 
        (room_no, capacity, floor, sharing, occupied, hostel_name, hostel_type)
        VALUES (%s, %s, %s, %s, 0, %s, %s)
    """, (room_no, capacity, floor, sharing, hostel_name, hostel_type))

    conn.commit()
    cursor.close()
    conn.close()

    return redirect('/admin_dashboard')

@app.route('/delete_room/<int:id>')
def delete_room(id):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM rooms WHERE id=%s", (id,))
    conn.commit()

    cursor.close()
    conn.close()

    return redirect('/admin_dashboard')





@app.route('/approve/<int:id>')
def approve(id):
    conn = get_db_connection()
    cursor = conn.cursor()

  
    cursor.execute("SELECT * FROM room_requests WHERE id=%s", (id,))
    request = cursor.fetchone()

    student_id = request[1]
    room_no = request[2]

  
    cursor.execute("SELECT id FROM rooms WHERE room_no=%s", (room_no,))
    room = cursor.fetchone()
    room_id = room[0]

   
    cursor.execute("SELECT * FROM allocations WHERE student_id=%s", (student_id,))
    existing = cursor.fetchone()

    if existing:
        cursor.close()
        conn.close()
        return redirect('/admin_dashboard')

   
    cursor.execute("SELECT capacity, occupied FROM rooms WHERE id=%s", (room_id,))
    room_data = cursor.fetchone()

    if room_data[1] >= room_data[0]:
        cursor.close()
        conn.close()
        return redirect('/admin_dashboard')

  
    cursor.execute(
        "INSERT INTO allocations(student_id, room_id) VALUES(%s,%s)",
        (student_id, room_id)
    )

   
    cursor.execute(
        "UPDATE rooms SET occupied = occupied + 1 WHERE id=%s",
        (room_id,)
    )

  
    cursor.execute(
        "UPDATE room_requests SET status='Approved' WHERE id=%s",
        (id,)
    )

    conn.commit()
    cursor.close()
    conn.close()

    return redirect('/admin_dashboard')

@app.route('/add_complaint', methods=['POST'])
def add_complaint():
    if 'student' not in session:
        return redirect('/login/student')

    complaint = request.form['complaint']
    student_email = session['student']

    conn = get_db_connection()
    cursor = conn.cursor()

  
    cursor.execute("SELECT id FROM students WHERE email=%s", (student_email,))
    student = cursor.fetchone()
    student_id = student[0]

    cursor.execute(
        "INSERT INTO complaints(student_id, complaint) VALUES(%s,%s)",
        (student_id, complaint)
    )

    conn.commit()
    cursor.close()
    conn.close()

    return redirect('/student_dashboard')


@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


if __name__ == '__main__':
    app.run(debug=True)