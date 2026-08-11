from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from database.db import query_db, execute_db, log_activity, create_notification
from routes.auth_routes import login_required, role_required

faculty_bp = Blueprint('faculty', __name__, url_prefix='/faculty')

def calculate_letter_and_points(score, max_score=100.0):
    pct = (score / max_score) * 100.0
    if pct >= 93.0:
        return 'A', 4.0
    elif pct >= 90.0:
        return 'A-', 3.7
    elif pct >= 87.0:
        return 'B+', 3.3
    elif pct >= 83.0:
        return 'B', 3.0
    elif pct >= 80.0:
        return 'B-', 2.7
    elif pct >= 77.0:
        return 'C+', 2.3
    elif pct >= 73.0:
        return 'C', 2.0
    elif pct >= 70.0:
        return 'C-', 1.7
    elif pct >= 60.0:
        return 'D', 1.0
    else:
        return 'F', 0.0

@faculty_bp.route('/dashboard')
@login_required
@role_required('faculty')
def dashboard():
    faculty_id = session.get('faculty_id')
    if not faculty_id:
        fac = query_db('SELECT id FROM faculty WHERE user_id = ?', (session['user_id'],), one=True)
        if fac:
            faculty_id = fac['id']
            session['faculty_id'] = faculty_id

    courses = query_db('''
        SELECT c.*, 
               (SELECT COUNT(*) FROM enrollments e WHERE e.course_id = c.id AND e.status = 'enrolled') as student_count,
               (SELECT COUNT(*) FROM enrollments e JOIN grades g ON g.enrollment_id = e.id WHERE e.course_id = c.id) as graded_count
        FROM courses c
        WHERE c.faculty_id = ?
        ORDER BY c.course_code ASC
    ''', (faculty_id,))

    total_students = query_db('''
        SELECT COUNT(DISTINCT e.student_id) as count
        FROM enrollments e
        JOIN courses c ON e.course_id = c.id
        WHERE c.faculty_id = ? AND e.status = 'enrolled'
    ''', (faculty_id,), one=True)['count']

    recent_grades = query_db('''
        SELECT g.*, s.first_name, s.last_name, s.student_id_number, c.course_code
        FROM grades g
        JOIN enrollments e ON g.enrollment_id = e.id
        JOIN students s ON e.student_id = s.id
        JOIN courses c ON e.course_id = c.id
        WHERE c.faculty_id = ?
        ORDER BY g.updated_at DESC
        LIMIT 6
    ''', (faculty_id,))

    return render_template('faculty/dashboard.html',
                           courses=courses,
                           total_courses=len(courses),
                           total_students=total_students,
                           recent_grades=recent_grades)

@faculty_bp.route('/my-courses')
@login_required
@role_required('faculty')
def my_courses():
    faculty_id = session.get('faculty_id')
    course_id = request.args.get('course_id')

    courses = query_db('''
        SELECT c.*, 
               (SELECT COUNT(*) FROM enrollments e WHERE e.course_id = c.id AND e.status = 'enrolled') as student_count
        FROM courses c
        WHERE c.faculty_id = ?
        ORDER BY c.course_code ASC
    ''', (faculty_id,))

    selected_course = None
    roster = []

    if courses:
        selected_course_id = int(course_id) if course_id else courses[0]['id']
        selected_course = query_db('SELECT * FROM courses WHERE id = ? AND faculty_id = ?', (selected_course_id, faculty_id), one=True)

        if selected_course:
            roster = query_db('''
                SELECT e.id as enrollment_id, e.enrollment_date, e.status,
                       s.id as student_id, s.first_name, s.last_name, s.student_id_number, s.department, s.year_level, s.phone,
                       u.email,
                       g.id as grade_id, g.assessment_type, g.score, g.max_score, g.letter_grade, g.grade_points, g.feedback, g.updated_at
                FROM enrollments e
                JOIN students s ON e.student_id = s.id
                JOIN users u ON s.user_id = u.id
                LEFT JOIN grades g ON g.enrollment_id = e.id
                WHERE e.course_id = ?
                ORDER BY s.last_name ASC
            ''', (selected_course['id'],))

    return render_template('faculty/my_courses.html',
                           courses=courses,
                           selected_course=selected_course,
                           roster=roster)

@faculty_bp.route('/gradebook', methods=['GET', 'POST'])
@login_required
@role_required('faculty')
def gradebook():
    faculty_id = session.get('faculty_id')
    course_id = request.args.get('course_id')

    courses = query_db('SELECT id, course_code, course_title FROM courses WHERE faculty_id = ? ORDER BY course_code ASC', (faculty_id,))

    selected_course_id = int(course_id) if course_id else (courses[0]['id'] if courses else None)
    
    if request.method == 'POST':
        enrollment_id = request.form.get('enrollment_id')
        assessment_type = request.form.get('assessment_type', 'Overall')
        try:
            score = float(request.form.get('score', 0))
            max_score = float(request.form.get('max_score', 100))
        except ValueError:
            flash('Invalid score values.', 'danger')
            return redirect(url_for('faculty.gradebook', course_id=selected_course_id))

        custom_letter = request.form.get('letter_grade', '').strip().upper()
        feedback = request.form.get('feedback', '').strip()

        calc_letter, calc_points = calculate_letter_and_points(score, max_score)
        letter_grade = custom_letter if custom_letter else calc_letter
        grade_points = calc_points

        # Verify enrollment belongs to faculty's course
        enr = query_db('''
            SELECT e.id, e.student_id, e.course_id, s.user_id as student_user_id, s.first_name, s.last_name, c.course_code, c.course_title
            FROM enrollments e
            JOIN courses c ON e.course_id = c.id
            JOIN students s ON e.student_id = s.id
            WHERE e.id = ? AND c.faculty_id = ?
        ''', (enrollment_id, faculty_id), one=True)

        if not enr:
            flash('Unauthorized or invalid enrollment.', 'danger')
            return redirect(url_for('faculty.gradebook', course_id=selected_course_id))

        # Check if existing grade entry
        existing_grade = query_db('SELECT id FROM grades WHERE enrollment_id = ?', (enrollment_id,), one=True)
        if existing_grade:
            execute_db('''
                UPDATE grades 
                SET assessment_type = ?, score = ?, max_score = ?, letter_grade = ?, grade_points = ?, feedback = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ?
                WHERE id = ?
            ''', (assessment_type, score, max_score, letter_grade, grade_points, feedback, session['user_id'], existing_grade['id']))
        else:
            execute_db('''
                INSERT INTO grades (enrollment_id, assessment_type, score, max_score, letter_grade, grade_points, feedback, updated_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (enrollment_id, assessment_type, score, max_score, letter_grade, grade_points, feedback, session['user_id']))

        # Auto notify student
        create_notification(
            enr['student_user_id'],
            f"Grade Posted: {enr['course_code']}",
            f"Your grade for {enr['course_code']} ({assessment_type}) has been recorded: {letter_grade} ({score}/{max_score}).",
            'grade',
            '/student/my-grades'
        )

        log_activity(session['user_id'], 'Grade Update', f"Assigned {letter_grade} ({score}/{max_score}) to {enr['first_name']} {enr['last_name']} in {enr['course_code']}.")
        flash(f'Grade updated for {enr["first_name"]} {enr["last_name"]} ({letter_grade}). Notification sent!', 'success')
        return redirect(url_for('faculty.gradebook', course_id=enr['course_id']))

    roster = []
    if selected_course_id:
        roster = query_db('''
            SELECT e.id as enrollment_id, e.status,
                   s.id as student_id, s.first_name, s.last_name, s.student_id_number, s.department,
                   g.id as grade_id, g.assessment_type, g.score, g.max_score, g.letter_grade, g.grade_points, g.feedback, g.updated_at
            FROM enrollments e
            JOIN students s ON e.student_id = s.id
            LEFT JOIN grades g ON g.enrollment_id = e.id
            WHERE e.course_id = ?
            ORDER BY s.last_name ASC
        ''', (selected_course_id,))

    return render_template('faculty/gradebook.html',
                           courses=courses,
                           selected_course_id=selected_course_id,
                           roster=roster)

@faculty_bp.route('/announcements', methods=['GET', 'POST'])
@login_required
@role_required('faculty')
def announcements():
    faculty_id = session.get('faculty_id')
    courses = query_db('SELECT id, course_code, course_title FROM courses WHERE faculty_id = ? ORDER BY course_code ASC', (faculty_id,))

    if request.method == 'POST':
        course_id = request.form.get('course_id')
        title = request.form.get('title', '').strip()
        message = request.form.get('message', '').strip()

        if not (course_id and title and message):
            flash('Please select a course and enter both title and message.', 'warning')
            return redirect(url_for('faculty.announcements'))

        course = query_db('SELECT * FROM courses WHERE id = ? AND faculty_id = ?', (course_id, faculty_id), one=True)
        if not course:
            flash('Course not found or permission denied.', 'danger')
            return redirect(url_for('faculty.announcements'))

        # Fetch enrolled students
        enrolled_students = query_db('''
            SELECT s.user_id 
            FROM enrollments e
            JOIN students s ON e.student_id = s.id
            WHERE e.course_id = ? AND e.status = 'enrolled'
        ''', (course_id,))

        for stu in enrolled_students:
            create_notification(
                stu['user_id'],
                f"[{course['course_code']}] {title}",
                message,
                'announcement',
                '/student/my-courses'
            )

        log_activity(session['user_id'], 'Course Announcement', f"Posted '{title}' to {len(enrolled_students)} students in {course['course_code']}.")
        flash(f'Announcement dispatched to {len(enrolled_students)} students in {course["course_code"]}!', 'success')
        return redirect(url_for('faculty.announcements'))

    return render_template('faculty/announcements.html', courses=courses)
