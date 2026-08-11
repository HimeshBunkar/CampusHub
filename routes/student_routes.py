from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from database.db import query_db, execute_db, log_activity
from routes.auth_routes import login_required, role_required

student_bp = Blueprint('student', __name__, url_prefix='/student')

def get_student_profile(user_id):
    return query_db('''
        SELECT s.*, u.email, u.created_at as account_created
        FROM students s
        JOIN users u ON s.user_id = u.id
        WHERE s.user_id = ?
    ''', (user_id,), one=True)

@student_bp.route('/dashboard')
@login_required
@role_required('student')
def dashboard():
    user_id = session['user_id']
    student = get_student_profile(user_id)
    if not student:
        flash('Student profile not found.', 'danger')
        return redirect(url_for('auth.login'))

    # Fetch enrolled courses
    courses = query_db('''
        SELECT c.*, e.id as enrollment_id, e.enrollment_date, e.status,
               f.first_name as fac_fname, f.last_name as fac_lname, f.office_room,
               u_fac.email as fac_email,
               g.letter_grade, g.score, g.grade_points
        FROM enrollments e
        JOIN courses c ON e.course_id = c.id
        LEFT JOIN faculty f ON c.faculty_id = f.id
        LEFT JOIN users u_fac ON f.user_id = u_fac.id
        LEFT JOIN grades g ON g.enrollment_id = e.id
        WHERE e.student_id = ? AND e.status = 'enrolled'
        ORDER BY c.course_code ASC
    ''', (student['id'],))

    # Calculate GPA
    grade_records = query_db('''
        SELECT c.credits, g.grade_points, g.score
        FROM enrollments e
        JOIN courses c ON e.course_id = c.id
        JOIN grades g ON g.enrollment_id = e.id
        WHERE e.student_id = ?
    ''', (student['id'],))

    total_credits = 0
    weighted_points = 0.0
    for gr in grade_records:
        cr = gr['credits']
        gp = gr['grade_points']
        total_credits += cr
        weighted_points += (cr * gp)

    gpa = round(weighted_points / total_credits, 2) if total_credits > 0 else 0.0

    # Recent notifications
    notifications = query_db('''
        SELECT * FROM notifications 
        WHERE user_id = ? 
        ORDER BY created_at DESC 
        LIMIT 5
    ''', (user_id,))

    return render_template('student/dashboard.html',
                           student=student,
                           courses=courses,
                           gpa=gpa,
                           total_credits=total_credits,
                           graded_courses_count=len(grade_records),
                           notifications=notifications)

@student_bp.route('/my-courses')
@login_required
@role_required('student')
def my_courses():
    user_id = session['user_id']
    student = get_student_profile(user_id)
    if not student:
        flash('Student record not found.', 'danger')
        return redirect(url_for('auth.login'))

    courses = query_db('''
        SELECT c.*, e.id as enrollment_id, e.enrollment_date, e.status,
               f.first_name as fac_fname, f.last_name as fac_lname, f.office_room, f.designation,
               u_fac.email as fac_email, f.phone as fac_phone,
               g.letter_grade, g.score, g.feedback
        FROM enrollments e
        JOIN courses c ON e.course_id = c.id
        LEFT JOIN faculty f ON c.faculty_id = f.id
        LEFT JOIN users u_fac ON f.user_id = u_fac.id
        LEFT JOIN grades g ON g.enrollment_id = e.id
        WHERE e.student_id = ?
        ORDER BY e.status ASC, c.course_code ASC
    ''', (student['id'],))

    return render_template('student/my_courses.html', student=student, courses=courses)

@student_bp.route('/my-grades')
@login_required
@role_required('student')
def my_grades():
    user_id = session['user_id']
    student = get_student_profile(user_id)
    if not student:
        flash('Student record not found.', 'danger')
        return redirect(url_for('auth.login'))

    grades_list = query_db('''
        SELECT c.course_code, c.course_title, c.credits, c.semester,
               e.enrollment_date, e.status,
               f.first_name as fac_fname, f.last_name as fac_lname,
               g.assessment_type, g.score, g.max_score, g.letter_grade, g.grade_points, g.feedback, g.updated_at
        FROM enrollments e
        JOIN courses c ON e.course_id = c.id
        LEFT JOIN faculty f ON c.faculty_id = f.id
        LEFT JOIN grades g ON g.enrollment_id = e.id
        WHERE e.student_id = ?
        ORDER BY c.course_code ASC
    ''', (student['id'],))

    total_credits = 0
    earned_credits = 0
    weighted_points = 0.0

    for item in grades_list:
        total_credits += item['credits']
        if item['letter_grade']:
            earned_credits += item['credits']
            weighted_points += (item['credits'] * item['grade_points'])

    gpa = round(weighted_points / earned_credits, 2) if earned_credits > 0 else 0.0

    return render_template('student/my_grades.html',
                           student=student,
                           grades=grades_list,
                           gpa=gpa,
                           total_credits=total_credits,
                           earned_credits=earned_credits)

@student_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@role_required('student')
def profile():
    user_id = session['user_id']
    student = get_student_profile(user_id)
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'update_contact':
            phone = request.form.get('phone', '').strip()
            address = request.form.get('address', '').strip()
            execute_db('UPDATE students SET phone = ?, address = ? WHERE id = ?', (phone, address, student['id']))
            log_activity(user_id, 'Profile Update', 'Updated contact details.')
            flash('Contact information updated successfully.', 'success')
            return redirect(url_for('student.profile'))

        elif action == 'change_password':
            current_pwd = request.form.get('current_password', '')
            new_pwd = request.form.get('new_password', '')
            confirm_pwd = request.form.get('confirm_password', '')

            user = query_db('SELECT * FROM users WHERE id = ?', (user_id,), one=True)
            if not check_password_hash(user['password_hash'], current_pwd):
                flash('Current password is incorrect.', 'danger')
                return redirect(url_for('student.profile'))

            if len(new_pwd) < 6:
                flash('New password must be at least 6 characters.', 'warning')
                return redirect(url_for('student.profile'))

            if new_pwd != confirm_pwd:
                flash('New passwords do not match.', 'danger')
                return redirect(url_for('student.profile'))

            execute_db('UPDATE users SET password_hash = ? WHERE id = ?', (generate_password_hash(new_pwd), user_id))
            log_activity(user_id, 'Password Change', 'Changed user login password.')
            flash('Password changed successfully!', 'success')
            return redirect(url_for('student.profile'))

    return render_template('student/profile.html', student=student)
