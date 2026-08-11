import unittest
import os
import json
from app import create_app
from database.seed import seed_database
from database.db import query_db, get_db

class CampusHubTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        with self.app.app_context():
            seed_database()

    def test_01_database_seed_verification(self):
        """Verify seeded accounts and courses exist in database."""
        with self.app.app_context():
            admin = query_db('SELECT * FROM users WHERE email = ?', ('admin@campushub.com',), one=True)
            self.assertIsNotNone(admin)
            self.assertEqual(admin['role'], 'admin')

            faculty = query_db('SELECT * FROM users WHERE email = ?', ('faculty@campushub.com',), one=True)
            self.assertIsNotNone(faculty)
            self.assertEqual(faculty['role'], 'faculty')

            student = query_db('SELECT * FROM users WHERE email = ?', ('student@campushub.com',), one=True)
            self.assertIsNotNone(student)
            self.assertEqual(student['role'], 'student')

            courses = query_db('SELECT COUNT(*) as count FROM courses', one=True)
            self.assertGreaterEqual(courses['count'], 3)

    def test_02_authentication_and_rbac(self):
        """Test logins and role-based route access controls."""
        # 1. Unauthenticated access to admin dashboard should redirect to login
        res = self.client.get('/admin/dashboard', follow_redirects=False)
        self.assertEqual(res.status_code, 302)
        self.assertIn('/login', res.headers['Location'])

        # 2. Student Login
        res = self.client.post('/login', data={
            'email': 'student@campushub.com',
            'password': 'Student@123'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Student Overview', res.data)

        # 3. Student attempting to access Admin route should be blocked
        res = self.client.get('/admin/dashboard', follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        # Should be redirected back to student dashboard with error
        self.assertIn(b'Access denied', res.data)

        # 4. Logout
        self.client.get('/logout')

        # 5. Admin Login
        res = self.client.post('/login', data={
            'email': 'admin@campushub.com',
            'password': 'Admin@123'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'University Overview', res.data)

    def test_03_admin_crud_workflow(self):
        """Test Admin creating student, course, and enrollment."""
        # Log in as admin
        self.client.post('/login', data={'email': 'admin@campushub.com', 'password': 'Admin@123'})

        # Add Student
        res = self.client.post('/admin/students/add', data={
            'first_name': 'Grace',
            'last_name': 'Hopper',
            'email': 'grace.hopper@campushub.com',
            'student_id_number': 'STU-TEST-999',
            'department': 'Computer Science',
            'year_level': '2',
            'phone': '+1-555-9999',
            'date_of_birth': '2005-12-09',
            'address': 'Naval Yard 4'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Grace Hopper', res.data)

        # Add Course
        res = self.client.post('/admin/courses/add', data={
            'course_code': 'CS-999',
            'course_title': 'Quantum Computing Fundamentals',
            'department': 'Computer Science',
            'credits': '4',
            'semester': 'Fall 2026',
            'description': 'Intro to qubits and quantum algorithms.'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'CS-999', res.data)

        # Verify created records in DB
        with self.app.app_context():
            new_stu = query_db('SELECT id FROM students WHERE student_id_number = ?', ('STU-TEST-999',), one=True)
            new_course = query_db('SELECT id FROM courses WHERE course_code = ?', ('CS-999',), one=True)
            self.assertIsNotNone(new_stu)
            self.assertIsNotNone(new_course)

            # Enroll Student
            res = self.client.post('/admin/enrollments/add', data={
                'student_id': new_stu['id'],
                'course_id': new_course['id']
            }, follow_redirects=True)
            self.assertEqual(res.status_code, 200)

            # Check enrollment in DB
            enr = query_db('SELECT * FROM enrollments WHERE student_id = ? AND course_id = ?', (new_stu['id'], new_course['id']), one=True)
            self.assertIsNotNone(enr)

    def test_04_faculty_grading_and_notification(self):
        """Test Faculty assigning grades and checking automated notification triggers."""
        # Log in as faculty
        self.client.post('/login', data={'email': 'faculty@campushub.com', 'password': 'Faculty@123'})

        # Post grade
        res = self.client.post('/faculty/gradebook', data={
            'enrollment_id': 1,
            'assessment_type': 'Final',
            'score': '95.0',
            'max_score': '100.0',
            'letter_grade': 'A',
            'feedback': 'Exceptional performance in final examination!'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)

        # Log in as student to check notification & transcript
        self.client.get('/logout')
        self.client.post('/login', data={'email': 'student@campushub.com', 'password': 'Student@123'})

        # Check notification API
        notif_res = self.client.get('/api/notifications')
        self.assertEqual(notif_res.status_code, 200)
        notif_data = json.loads(notif_res.data)
        self.assertEqual(notif_data['status'], 'success')
        self.assertGreater(len(notif_data['notifications']), 0)

        # Check transcript view
        grades_view = self.client.get('/student/my-grades')
        self.assertEqual(grades_view.status_code, 200)
        self.assertIn(b'Exceptional performance', grades_view.data)

if __name__ == '__main__':
    unittest.main()
