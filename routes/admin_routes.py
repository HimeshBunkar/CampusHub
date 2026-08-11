from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.security import generate_password_hash
from database.db import query_db, execute_db, log_activity, create_notification
from routes.auth_routes import login_required, role_required

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/dashboard')
@login_required
@role_required('admin')
def dashboard():
    total_students = query_db('SELECT COUNT(*) as count FROM students', one=True)['count']
    total_faculty = query_db('SELECT COUNT(*) as count FROM faculty', one=True)['count']
    total_courses = query_db('SELECT COUNT(*) as count FROM courses', one=True)['count']
    total_enrollments = query_db('SELECT COUNT(*) as count FROM enrollments WHERE status = "enrolled"', one=True)['count']
    
    recent_activities = query_db('''
        SELECT a.*, u.email, u.role 
        FROM activity_logs a 
        LEFT JOIN users u ON a.user_id = u.id 
        ORDER BY a.created_at DESC 
        LIMIT 10
    ''')

    dept_distribution = query_db('''
        SELECT department, COUNT(*) as student_count 
        FROM students 
        GROUP BY department
    ''')

    recent_enrollments = query_db('''
        SELECT e.id, e.enrollment_date, e.status, 
               s.first_name as student_fname, s.last_name as student_lname, s.student_id_number,
               c.course_code, c.course_title
        FROM enrollments e
        JOIN students s ON e.student_id = s.id
        JOIN courses c ON e.course_id = c.id
        ORDER BY e.enrollment_date DESC
        LIMIT 5
    ''')

    return render_template('admin/dashboard.html',
                           total_students=total_students,
                           total_faculty=total_faculty,
                           total_courses=total_courses,
                           total_enrollments=total_enrollments,
                           recent_activities=recent_activities,
                           dept_distribution=dept_distribution,
                           recent_enrollments=recent_enrollments)

# ----------------- STUDENTS MANAGEMENT -----------------
@admin_bp.route('/students')
@login_required
@role_required('admin')
def students():
    search = request.args.get('search', '').strip()
    department = request.args.get('department', '').strip()

    sql = '''
        SELECT s.*, u.email, u.is_active,
               (SELECT COUNT(*) FROM enrollments e WHERE e.student_id = s.id AND e.status = 'enrolled') as active_courses
        FROM students s
        JOIN users u ON s.user_id = u.id
        WHERE 1=1
    '''
    params = []
    if search:
        sql += ' AND (s.first_name LIKE ? OR s.last_name LIKE ? OR s.student_id_number LIKE ? OR u.email LIKE ?)'
        wildcard = f'%{search}%'
        params.extend([wildcard, wildcard, wildcard, wildcard])
    if department:
        sql += ' AND s.department = ?'
        params.append(department)

    sql += ' ORDER BY s.id DESC'
    students_list = query_db(sql, params)
    departments = [d['department'] for d in query_db('SELECT DISTINCT department FROM students WHERE department IS NOT NULL')]

    return render_template('admin/students.html', students=students_list, departments=departments, current_search=search, current_dept=department)

@admin_bp.route('/students/add', methods=['POST'])
@login_required
@role_required('admin')
def add_student():
    first_name = request.form.get('first_name', '').strip()
    last_name = request.form.get('last_name', '').strip()
    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', 'Student@123')
    student_id_number = request.form.get('student_id_number', '').strip().upper()
    department = request.form.get('department', '').strip()
    year_level = int(request.form.get('year_level', 1))
    phone = request.form.get('phone', '').strip()
    dob = request.form.get('date_of_birth', '').strip() or None
    address = request.form.get('address', '').strip()

    if not (first_name and last_name and email and student_id_number and department):
        flash('Please fill in all required fields.', 'warning')
        return redirect(url_for('admin.students'))

    # Check for duplicate email or student ID
    if query_db('SELECT id FROM users WHERE email = ?', (email,), one=True):
        flash(f'An account with email {email} already exists.', 'danger')
        return redirect(url_for('admin.students'))

    if query_db('SELECT id FROM students WHERE student_id_number = ?', (student_id_number,), one=True):
        flash(f'Student ID {student_id_number} is already assigned.', 'danger')
        return redirect(url_for('admin.students'))

    try:
        user_id = execute_db(
            'INSERT INTO users (email, password_hash, role) VALUES (?, ?, "student")',
            (email, generate_password_hash(password))
        )
        execute_db(
            '''INSERT INTO students (user_id, student_id_number, first_name, last_name, department, year_level, phone, date_of_birth, address)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (user_id, student_id_number, first_name, last_name, department, year_level, phone, dob, address)
        )
        log_activity(session['user_id'], 'Add Student', f"Registered student {first_name} {last_name} ({student_id_number}).")
        create_notification(user_id, 'Welcome to CampusHub', 'Your student account has been created by the Administrator.', 'info', '/student/profile')
        flash(f'Student {first_name} {last_name} successfully registered!', 'success')
    except Exception as e:
        flash(f'Error creating student: {str(e)}', 'danger')

    return redirect(url_for('admin.students'))

@admin_bp.route('/students/edit/<int:student_id>', methods=['POST'])
@login_required
@role_required('admin')
def edit_student(student_id):
    student = query_db('SELECT * FROM students WHERE id = ?', (student_id,), one=True)
    if not student:
        flash('Student record not found.', 'danger')
        return redirect(url_for('admin.students'))

    first_name = request.form.get('first_name', '').strip()
    last_name = request.form.get('last_name', '').strip()
    department = request.form.get('department', '').strip()
    year_level = int(request.form.get('year_level', 1))
    phone = request.form.get('phone', '').strip()
    dob = request.form.get('date_of_birth', '').strip() or None
    address = request.form.get('address', '').strip()
    is_active = 1 if request.form.get('is_active') == 'on' else 0

    try:
        execute_db(
            '''UPDATE students SET first_name = ?, last_name = ?, department = ?, year_level = ?, phone = ?, date_of_birth = ?, address = ?
               WHERE id = ?''',
            (first_name, last_name, department, year_level, phone, dob, address, student_id)
        )
        execute_db('UPDATE users SET is_active = ? WHERE id = ?', (is_active, student['user_id']))
        log_activity(session['user_id'], 'Edit Student', f"Updated profile for student ID {student['student_id_number']}.")
        flash('Student record updated successfully.', 'success')
    except Exception as e:
        flash(f'Error updating student: {str(e)}', 'danger')

    return redirect(url_for('admin.students'))

@admin_bp.route('/students/delete/<int:student_id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_student(student_id):
    student = query_db('SELECT * FROM students WHERE id = ?', (student_id,), one=True)
    if not student:
        flash('Student record not found.', 'danger')
        return redirect(url_for('admin.students'))

    try:
        # Delete user cascades to student, enrollments, etc.
        execute_db('DELETE FROM users WHERE id = ?', (student['user_id'],))
        log_activity(session['user_id'], 'Delete Student', f"Removed student {student['first_name']} {student['last_name']} ({student['student_id_number']}).")
        flash('Student record and associated accounts deleted.', 'success')
    except Exception as e:
        flash(f'Error deleting student: {str(e)}', 'danger')

    return redirect(url_for('admin.students'))

# ----------------- FACULTY MANAGEMENT -----------------
@admin_bp.route('/faculty')
@login_required
@role_required('admin')
def faculty():
    search = request.args.get('search', '').strip()
    department = request.args.get('department', '').strip()

    sql = '''
        SELECT f.*, u.email, u.is_active,
               (SELECT COUNT(*) FROM courses c WHERE c.faculty_id = f.id) as assigned_courses
        FROM faculty f
        JOIN users u ON f.user_id = u.id
        WHERE 1=1
    '''
    params = []
    if search:
        sql += ' AND (f.first_name LIKE ? OR f.last_name LIKE ? OR f.employee_id_number LIKE ? OR u.email LIKE ?)'
        wildcard = f'%{search}%'
        params.extend([wildcard, wildcard, wildcard, wildcard])
    if department:
        sql += ' AND f.department = ?'
        params.append(department)

    sql += ' ORDER BY f.id DESC'
    faculty_list = query_db(sql, params)
    departments = [d['department'] for d in query_db('SELECT DISTINCT department FROM faculty WHERE department IS NOT NULL')]

    return render_template('admin/faculty.html', faculty_members=faculty_list, departments=departments, current_search=search, current_dept=department)

@admin_bp.route('/faculty/add', methods=['POST'])
@login_required
@role_required('admin')
def add_faculty():
    first_name = request.form.get('first_name', '').strip()
    last_name = request.form.get('last_name', '').strip()
    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', 'Faculty@123')
    employee_id_number = request.form.get('employee_id_number', '').strip().upper()
    department = request.form.get('department', '').strip()
    designation = request.form.get('designation', '').strip()
    phone = request.form.get('phone', '').strip()
    office_room = request.form.get('office_room', '').strip()

    if not (first_name and last_name and email and employee_id_number and department and designation):
        flash('Please fill in all required fields.', 'warning')
        return redirect(url_for('admin.faculty'))

    if query_db('SELECT id FROM users WHERE email = ?', (email,), one=True):
        flash(f'An account with email {email} already exists.', 'danger')
        return redirect(url_for('admin.faculty'))

    if query_db('SELECT id FROM faculty WHERE employee_id_number = ?', (employee_id_number,), one=True):
        flash(f'Employee ID {employee_id_number} is already assigned.', 'danger')
        return redirect(url_for('admin.faculty'))

    try:
        user_id = execute_db(
            'INSERT INTO users (email, password_hash, role) VALUES (?, ?, "faculty")',
            (email, generate_password_hash(password))
        )
        execute_db(
            '''INSERT INTO faculty (user_id, employee_id_number, first_name, last_name, department, designation, phone, office_room)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
            (user_id, employee_id_number, first_name, last_name, department, designation, phone, office_room)
        )
        log_activity(session['user_id'], 'Add Faculty', f"Appointed faculty member {first_name} {last_name} ({employee_id_number}).")
        create_notification(user_id, 'Welcome to CampusHub Faculty Portal', 'Your faculty account has been activated.', 'info', '/faculty/dashboard')
        flash(f'Faculty member {first_name} {last_name} registered successfully!', 'success')
    except Exception as e:
        flash(f'Error creating faculty: {str(e)}', 'danger')

    return redirect(url_for('admin.faculty'))

@admin_bp.route('/faculty/edit/<int:fac_id>', methods=['POST'])
@login_required
@role_required('admin')
def edit_faculty(fac_id):
    fac = query_db('SELECT * FROM faculty WHERE id = ?', (fac_id,), one=True)
    if not fac:
        flash('Faculty member not found.', 'danger')
        return redirect(url_for('admin.faculty'))

    first_name = request.form.get('first_name', '').strip()
    last_name = request.form.get('last_name', '').strip()
    department = request.form.get('department', '').strip()
    designation = request.form.get('designation', '').strip()
    phone = request.form.get('phone', '').strip()
    office_room = request.form.get('office_room', '').strip()
    is_active = 1 if request.form.get('is_active') == 'on' else 0

    try:
        execute_db(
            '''UPDATE faculty SET first_name = ?, last_name = ?, department = ?, designation = ?, phone = ?, office_room = ?
               WHERE id = ?''',
            (first_name, last_name, department, designation, phone, office_room, fac_id)
        )
        execute_db('UPDATE users SET is_active = ? WHERE id = ?', (is_active, fac['user_id']))
        log_activity(session['user_id'], 'Edit Faculty', f"Updated faculty profile for {fac['employee_id_number']}.")
        flash('Faculty profile updated successfully.', 'success')
    except Exception as e:
        flash(f'Error updating faculty: {str(e)}', 'danger')

    return redirect(url_for('admin.faculty'))

@admin_bp.route('/faculty/delete/<int:fac_id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_faculty(fac_id):
    fac = query_db('SELECT * FROM faculty WHERE id = ?', (fac_id,), one=True)
    if not fac:
        flash('Faculty member not found.', 'danger')
        return redirect(url_for('admin.faculty'))

    try:
        execute_db('DELETE FROM users WHERE id = ?', (fac['user_id'],))
        log_activity(session['user_id'], 'Delete Faculty', f"Removed faculty member {fac['first_name']} {fac['last_name']} ({fac['employee_id_number']}).")
        flash('Faculty member deleted successfully.', 'success')
    except Exception as e:
        flash(f'Error deleting faculty: {str(e)}', 'danger')

    return redirect(url_for('admin.faculty'))

# ----------------- COURSES MANAGEMENT -----------------
@admin_bp.route('/courses')
@login_required
@role_required('admin')
def courses():
    search = request.args.get('search', '').strip()
    department = request.args.get('department', '').strip()

    sql = '''
        SELECT c.*, 
               f.first_name as fac_fname, f.last_name as fac_lname, f.employee_id_number,
               (SELECT COUNT(*) FROM enrollments e WHERE e.course_id = c.id AND e.status = 'enrolled') as enrolled_count
        FROM courses c
        LEFT JOIN faculty f ON c.faculty_id = f.id
        WHERE 1=1
    '''
    params = []
    if search:
        sql += ' AND (c.course_code LIKE ? OR c.course_title LIKE ? OR c.description LIKE ?)'
        wildcard = f'%{search}%'
        params.extend([wildcard, wildcard, wildcard])
    if department:
        sql += ' AND c.department = ?'
        params.append(department)

    sql += ' ORDER BY c.course_code ASC'
    courses_list = query_db(sql, params)
    faculty_members = query_db('SELECT id, first_name, last_name, department, employee_id_number FROM faculty ORDER BY first_name ASC')
    departments = [d['department'] for d in query_db('SELECT DISTINCT department FROM courses WHERE department IS NOT NULL')]

    return render_template('admin/courses.html', courses=courses_list, faculty_members=faculty_members, departments=departments, current_search=search, current_dept=department)

@admin_bp.route('/courses/add', methods=['POST'])
@login_required
@role_required('admin')
def add_course():
    course_code = request.form.get('course_code', '').strip().upper()
    course_title = request.form.get('course_title', '').strip()
    description = request.form.get('description', '').strip()
    credits = int(request.form.get('credits', 3))
    department = request.form.get('department', '').strip()
    faculty_id = request.form.get('faculty_id') or None
    semester = request.form.get('semester', 'Fall 2026').strip()

    if not (course_code and course_title and department):
        flash('Please fill in required course fields.', 'warning')
        return redirect(url_for('admin.courses'))

    if query_db('SELECT id FROM courses WHERE course_code = ?', (course_code,), one=True):
        flash(f'Course code {course_code} already exists.', 'danger')
        return redirect(url_for('admin.courses'))

    try:
        execute_db(
            '''INSERT INTO courses (course_code, course_title, description, credits, department, faculty_id, semester)
               VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (course_code, course_title, description, credits, department, faculty_id, semester)
        )
        log_activity(session['user_id'], 'Add Course', f"Created course {course_code} - {course_title}.")
        
        # If faculty assigned, notify them
        if faculty_id:
            fac_user = query_db('SELECT user_id FROM faculty WHERE id = ?', (faculty_id,), one=True)
            if fac_user:
                create_notification(fac_user['user_id'], 'Assigned New Course', f"You have been assigned as instructor for {course_code}: {course_title}.", 'info', '/faculty/my-courses')

        flash(f'Course {course_code} added successfully!', 'success')
    except Exception as e:
        flash(f'Error adding course: {str(e)}', 'danger')

    return redirect(url_for('admin.courses'))

@admin_bp.route('/courses/edit/<int:course_id>', methods=['POST'])
@login_required
@role_required('admin')
def edit_course(course_id):
    course = query_db('SELECT * FROM courses WHERE id = ?', (course_id,), one=True)
    if not course:
        flash('Course not found.', 'danger')
        return redirect(url_for('admin.courses'))

    course_title = request.form.get('course_title', '').strip()
    description = request.form.get('description', '').strip()
    credits = int(request.form.get('credits', 3))
    department = request.form.get('department', '').strip()
    faculty_id = request.form.get('faculty_id') or None
    semester = request.form.get('semester', 'Fall 2026').strip()

    try:
        execute_db(
            '''UPDATE courses SET course_title = ?, description = ?, credits = ?, department = ?, faculty_id = ?, semester = ?
               WHERE id = ?''',
            (course_title, description, credits, department, faculty_id, semester, course_id)
        )
        log_activity(session['user_id'], 'Edit Course', f"Updated course details for {course['course_code']}.")
        flash(f'Course {course["course_code"]} updated successfully.', 'success')
    except Exception as e:
        flash(f'Error updating course: {str(e)}', 'danger')

    return redirect(url_for('admin.courses'))

@admin_bp.route('/courses/delete/<int:course_id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_course(course_id):
    course = query_db('SELECT * FROM courses WHERE id = ?', (course_id,), one=True)
    if not course:
        flash('Course not found.', 'danger')
        return redirect(url_for('admin.courses'))

    try:
        execute_db('DELETE FROM courses WHERE id = ?', (course_id,))
        log_activity(session['user_id'], 'Delete Course', f"Deleted course {course['course_code']}.")
        flash('Course deleted successfully.', 'success')
    except Exception as e:
        flash(f'Error deleting course: {str(e)}', 'danger')

    return redirect(url_for('admin.courses'))

# ----------------- ENROLLMENT MANAGEMENT -----------------
@admin_bp.route('/enrollments')
@login_required
@role_required('admin')
def enrollments():
    course_id = request.args.get('course_id')
    
    sql = '''
        SELECT e.id, e.enrollment_date, e.status,
               s.id as student_id, s.first_name as stu_fname, s.last_name as stu_lname, s.student_id_number, s.department as stu_dept,
               c.id as course_id, c.course_code, c.course_title, c.credits,
               g.letter_grade, g.score
        FROM enrollments e
        JOIN students s ON e.student_id = s.id
        JOIN courses c ON e.course_id = c.id
        LEFT JOIN grades g ON g.enrollment_id = e.id
        WHERE 1=1
    '''
    params = []
    if course_id:
        sql += ' AND e.course_id = ?'
        params.append(course_id)
        
    sql += ' ORDER BY e.id DESC'
    enrollments_list = query_db(sql, params)
    students_list = query_db('SELECT id, first_name, last_name, student_id_number, department FROM students ORDER BY first_name ASC')
    courses_list = query_db('SELECT id, course_code, course_title FROM courses ORDER BY course_code ASC')

    return render_template('admin/enrollments.html', 
                           enrollments=enrollments_list, 
                           students=students_list, 
                           courses=courses_list, 
                           selected_course=course_id)

@admin_bp.route('/enrollments/add', methods=['POST'])
@login_required
@role_required('admin')
def add_enrollment():
    student_id = request.form.get('student_id')
    course_id = request.form.get('course_id')

    if not (student_id and course_id):
        flash('Please select both a student and a course.', 'warning')
        return redirect(url_for('admin.enrollments'))

    # Check if already enrolled
    existing = query_db('SELECT id, status FROM enrollments WHERE student_id = ? AND course_id = ?', (student_id, course_id), one=True)
    if existing:
        if existing['status'] == 'enrolled':
            flash('This student is already actively enrolled in this course.', 'warning')
        else:
            execute_db('UPDATE enrollments SET status = "enrolled" WHERE id = ?', (existing['id'],))
            flash('Enrollment status reactivated to enrolled.', 'success')
        return redirect(url_for('admin.enrollments'))

    try:
        execute_db('INSERT INTO enrollments (student_id, course_id, status) VALUES (?, ?, "enrolled")', (student_id, course_id))
        
        student = query_db('SELECT user_id, first_name, last_name FROM students WHERE id = ?', (student_id,), one=True)
        course = query_db('SELECT course_code, course_title FROM courses WHERE id = ?', (course_id,), one=True)

        if student and course:
            create_notification(
                student['user_id'],
                f"Enrolled in {course['course_code']}",
                f"You have been successfully registered for {course['course_code']}: {course['course_title']}.",
                'enrollment',
                '/student/my-courses'
            )
            log_activity(session['user_id'], 'Course Enrollment', f"Enrolled {student['first_name']} {student['last_name']} into {course['course_code']}.")

        flash('Student successfully enrolled in course!', 'success')
    except Exception as e:
        flash(f'Error enrolling student: {str(e)}', 'danger')

    return redirect(url_for('admin.enrollments'))

@admin_bp.route('/enrollments/status/<int:enrollment_id>', methods=['POST'])
@login_required
@role_required('admin')
def update_enrollment_status(enrollment_id):
    status = request.form.get('status')
    if status in ['enrolled', 'completed', 'dropped']:
        execute_db('UPDATE enrollments SET status = ? WHERE id = ?', (status, enrollment_id))
        flash(f'Enrollment status updated to {status}.', 'success')
    return redirect(url_for('admin.enrollments'))

@admin_bp.route('/enrollments/delete/<int:enrollment_id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_enrollment(enrollment_id):
    try:
        execute_db('DELETE FROM enrollments WHERE id = ?', (enrollment_id,))
        flash('Enrollment deleted successfully.', 'success')
    except Exception as e:
        flash(f'Error deleting enrollment: {str(e)}', 'danger')
    return redirect(url_for('admin.enrollments'))

# ----------------- SYSTEM ANNOUNCEMENTS -----------------
@admin_bp.route('/announcements', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def announcements():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        message = request.form.get('message', '').strip()
        target_group = request.form.get('target_group', 'all')
        notif_type = request.form.get('type', 'announcement')

        if not (title and message):
            flash('Announcement title and message are required.', 'warning')
            return redirect(url_for('admin.announcements'))

        # Determine target users
        if target_group == 'students':
            users = query_db('SELECT id FROM users WHERE role = "student"')
        elif target_group == 'faculty':
            users = query_db('SELECT id FROM users WHERE role = "faculty"')
        elif target_group == 'admins':
            users = query_db('SELECT id FROM users WHERE role = "admin"')
        else:
            users = query_db('SELECT id FROM users')

        for u in users:
            create_notification(u['id'], title, message, notif_type, None)

        log_activity(session['user_id'], 'Broadcast Announcement', f"Sent announcement '{title}' to {target_group} ({len(users)} users).")
        flash(f'Announcement dispatched to {len(users)} users successfully!', 'success')
        return redirect(url_for('admin.announcements'))

    recent_announcements = query_db('''
        SELECT n.title, n.message, n.type, n.created_at, COUNT(*) as recipient_count
        FROM notifications n
        WHERE n.type IN ('announcement', 'info', 'warning')
        GROUP BY n.title, n.message, n.type, n.created_at
        ORDER BY n.created_at DESC
        LIMIT 10
    ''')

    return render_template('admin/announcements.html', announcements=recent_announcements)
