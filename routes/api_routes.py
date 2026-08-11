from flask import Blueprint, jsonify, session, request
from database.db import query_db, execute_db
from routes.auth_routes import login_required

api_bp = Blueprint('api', __name__, url_prefix='/api')

@api_bp.route('/notifications')
@login_required
def get_notifications():
    user_id = session['user_id']
    notifications = query_db('''
        SELECT id, title, message, type, is_read, link_url, created_at
        FROM notifications
        WHERE user_id = ?
        ORDER BY created_at DESC
        LIMIT 15
    ''', (user_id,))
    
    unread_count = query_db('''
        SELECT COUNT(*) as count FROM notifications 
        WHERE user_id = ? AND is_read = 0
    ''', (user_id,), one=True)['count']

    items = []
    for n in notifications:
        items.append({
            'id': n['id'],
            'title': n['title'],
            'message': n['message'],
            'type': n['type'],
            'is_read': bool(n['is_read']),
            'link_url': n['link_url'],
            'created_at': str(n['created_at'])
        })

    return jsonify({
        'status': 'success',
        'unread_count': unread_count,
        'notifications': items
    })

@api_bp.route('/notifications/<int:notif_id>/read', methods=['POST'])
@login_required
def mark_read(notif_id):
    user_id = session['user_id']
    execute_db('UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?', (notif_id, user_id))
    return jsonify({'status': 'success'})

@api_bp.route('/notifications/mark-all-read', methods=['POST'])
@login_required
def mark_all_read():
    user_id = session['user_id']
    execute_db('UPDATE notifications SET is_read = 1 WHERE user_id = ?', (user_id,))
    return jsonify({'status': 'success'})

@api_bp.route('/stats/overview')
@login_required
def stats_overview():
    user_role = session.get('user_role')
    
    if user_role == 'admin':
        dept_stats = query_db('SELECT department, COUNT(*) as count FROM students GROUP BY department')
        grade_dist = query_db('SELECT letter_grade, COUNT(*) as count FROM grades GROUP BY letter_grade')
        return jsonify({
            'departments': [{'dept': d['department'], 'count': d['count']} for d in dept_stats],
            'grades': [{'grade': g['letter_grade'], 'count': g['count']} for g in grade_dist]
        })
    elif user_role == 'faculty':
        faculty_id = session.get('faculty_id')
        course_enrollments = query_db('''
            SELECT c.course_code, COUNT(e.id) as count
            FROM courses c
            LEFT JOIN enrollments e ON e.course_id = c.id AND e.status = 'enrolled'
            WHERE c.faculty_id = ?
            GROUP BY c.id
        ''', (faculty_id,))
        return jsonify({
            'courses': [{'code': c['course_code'], 'count': c['count']} for c in course_enrollments]
        })
    else:
        return jsonify({'status': 'ok'})
