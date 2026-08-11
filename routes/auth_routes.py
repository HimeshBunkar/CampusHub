from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, g, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from database.db import query_db, execute_db, log_activity

auth_bp = Blueprint('auth', __name__)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def role_required(*allowed_roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please log in to access this page.', 'warning')
                return redirect(url_for('auth.login'))
            user_role = session.get('user_role')
            if user_role not in allowed_roles:
                flash('Access denied: You do not have permission to view this resource.', 'danger')
                if user_role == 'admin':
                    return redirect(url_for('admin.dashboard'))
                elif user_role == 'faculty':
                    return redirect(url_for('faculty.dashboard'))
                elif user_role == 'student':
                    return redirect(url_for('student.dashboard'))
                return redirect(url_for('auth.login'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@auth_bp.route('/')
def index():
    if 'user_id' in session:
        role = session.get('user_role')
        if role == 'admin':
            return redirect(url_for('admin.dashboard'))
        elif role == 'faculty':
            return redirect(url_for('faculty.dashboard'))
        elif role == 'student':
            return redirect(url_for('student.dashboard'))
    return redirect(url_for('auth.login'))

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not email or not password:
            flash('Please provide both email and password.', 'warning')
            return render_template('auth/login.html')

        user = query_db('SELECT * FROM users WHERE email = ?', (email,), one=True)

        if user and check_password_hash(user['password_hash'], password):
            if not user['is_active']:
                flash('This account has been deactivated. Please contact support.', 'danger')
                return render_template('auth/login.html')

            # Set session
            session.clear()
            session['user_id'] = user['id']
            session['user_email'] = user['email']
            session['user_role'] = user['role']

            # Fetch extra profile info for friendly display in navbar
            if user['role'] == 'student':
                profile = query_db('SELECT id, first_name, last_name, student_id_number FROM students WHERE user_id = ?', (user['id'],), one=True)
                if profile:
                    session['student_id'] = profile['id']
                    session['user_name'] = f"{profile['first_name']} {profile['last_name']}"
                    session['identifier'] = profile['student_id_number']
            elif user['role'] == 'faculty':
                profile = query_db('SELECT id, first_name, last_name, employee_id_number, designation FROM faculty WHERE user_id = ?', (user['id'],), one=True)
                if profile:
                    session['faculty_id'] = profile['id']
                    session['user_name'] = f"{profile['first_name']} {profile['last_name']}"
                    session['identifier'] = profile['employee_id_number']
            else:
                session['user_name'] = 'System Administrator'
                session['identifier'] = 'ADMIN-HQ'

            # Update last_login
            execute_db('UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?', (user['id'],))
            log_activity(user['id'], 'User Login', f"{session.get('user_name', user['email'])} logged in as {user['role'].capitalize()}.")

            flash(f"Welcome back, {session.get('user_name', 'User')}!", 'success')

            # Role-based redirect
            if user['role'] == 'admin':
                return redirect(url_for('admin.dashboard'))
            elif user['role'] == 'faculty':
                return redirect(url_for('faculty.dashboard'))
            elif user['role'] == 'student':
                return redirect(url_for('student.dashboard'))

        flash('Invalid email or password. Please try again.', 'danger')

    return render_template('auth/login.html')

@auth_bp.route('/logout')
def logout():
    if 'user_id' in session:
        log_activity(session['user_id'], 'User Logout', f"User {session.get('user_email')} logged out.")
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('auth.login'))
