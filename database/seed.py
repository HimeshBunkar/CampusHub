import sqlite3
import os
import sys
from werkzeug.security import generate_password_hash

# Add parent directory to path so config can be imported
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config import Config

def seed_database():
    print("Seeding CampusHub database...")
    db_path = Config.DATABASE_PATH
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    # Remove existing db if fresh seed is requested or re-initialize
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    with open(schema_path, 'r', encoding='utf-8') as f:
        conn.executescript(f.read())
    
    cur = conn.cursor()
    
    # Check if admin already exists
    cur.execute("SELECT id FROM users WHERE email = ?", ('admin@campushub.com',))
    if cur.fetchone():
        print("Database already contains data. Skipping re-seed.")
        conn.close()
        return

    # 1. Create Core Users
    users_data = [
        ('admin@campushub.com', generate_password_hash('Admin@123'), 'admin'),
        ('faculty@campushub.com', generate_password_hash('Faculty@123'), 'faculty'),
        ('student@campushub.com', generate_password_hash('Student@123'), 'student'),
        ('sarah.connor@campushub.com', generate_password_hash('Faculty@123'), 'faculty'),
        ('alan.turing@campushub.com', generate_password_hash('Faculty@123'), 'faculty'),
        ('emma.watson@campushub.com', generate_password_hash('Student@123'), 'student'),
        ('david.miller@campushub.com', generate_password_hash('Student@123'), 'student'),
        ('sophia.chen@campushub.com', generate_password_hash('Student@123'), 'student'),
        ('marcus.vance@campushub.com', generate_password_hash('Student@123'), 'student')
    ]
    
    user_ids = {}
    for email, pwd_hash, role in users_data:
        cur.execute(
            "INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)",
            (email, pwd_hash, role)
        )
        user_ids[email] = cur.lastrowid
        
    # 2. Create Faculty Profiles
    faculty_data = [
        (user_ids['faculty@campushub.com'], 'FAC-1001', 'Robert', 'Langdon', 'Computer Science', 'Professor & Chair', '+1-555-0101', 'Room CS-301'),
        (user_ids['sarah.connor@campushub.com'], 'FAC-1002', 'Sarah', 'Connor', 'Information Systems', 'Associate Professor', '+1-555-0102', 'Room IS-204'),
        (user_ids['alan.turing@campushub.com'], 'FAC-1003', 'Alan', 'Turing', 'Data Science', 'Distinguished Professor', '+1-555-0103', 'Room DS-105')
    ]
    
    faculty_ids = {}
    for uid, emp_num, fname, lname, dept, desig, phone, room in faculty_data:
        cur.execute(
            """INSERT INTO faculty (user_id, employee_id_number, first_name, last_name, department, designation, phone, office_room)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (uid, emp_num, fname, lname, dept, desig, phone, room)
        )
        faculty_ids[emp_num] = cur.lastrowid

    # 3. Create Student Profiles
    student_data = [
        (user_ids['student@campushub.com'], 'STU-2026-001', 'Alex', 'Johnson', 'Computer Science', 3, '+1-555-0201', '2004-05-15', '42 Campus Way, North Wing'),
        (user_ids['emma.watson@campushub.com'], 'STU-2026-002', 'Emma', 'Watson', 'Computer Science', 3, '+1-555-0202', '2004-09-20', '18 University Ave, Apt 4B'),
        (user_ids['david.miller@campushub.com'], 'STU-2026-003', 'David', 'Miller', 'Information Systems', 2, '+1-555-0203', '2005-02-10', '77 College Blvd, Dorm 3'),
        (user_ids['sophia.chen@campushub.com'], 'STU-2026-004', 'Sophia', 'Chen', 'Data Science', 4, '+1-555-0204', '2003-11-28', '100 Innovation Dr, Suite 12'),
        (user_ids['marcus.vance@campushub.com'], 'STU-2026-005', 'Marcus', 'Vance', 'Computer Science', 1, '+1-555-0205', '2006-07-04', '5 West Quad Hall')
    ]
    
    student_ids = {}
    for uid, stu_num, fname, lname, dept, yr, phone, dob, addr in student_data:
        cur.execute(
            """INSERT INTO students (user_id, student_id_number, first_name, last_name, department, year_level, phone, date_of_birth, address)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (uid, stu_num, fname, lname, dept, yr, phone, dob, addr)
        )
        student_ids[stu_num] = cur.lastrowid

    # 4. Create Courses
    courses_data = [
        ('CS-301', 'Advanced Web Architecture & APIs', 'Modern full-stack web engineering, REST microservices, scalable distributed databases, and security.', 4, 'Computer Science', faculty_ids['FAC-1001'], 'Fall 2026'),
        ('CS-205', 'Data Structures & Algorithms', 'Fundamental algorithmic techniques, complexity analysis, trees, dynamic programming, and graphs.', 4, 'Computer Science', faculty_ids['FAC-1001'], 'Fall 2026'),
        ('IS-410', 'Enterprise Cloud & Cybersecurity', 'Identity access management, cloud deployments, defense-in-depth, and incident response architecture.', 3, 'Information Systems', faculty_ids['FAC-1002'], 'Fall 2026'),
        ('DS-350', 'Applied Machine Learning & AI', 'Supervised learning, deep neural nets, NLP, computer vision pipelines, and model monitoring.', 4, 'Data Science', faculty_ids['FAC-1003'], 'Fall 2026'),
        ('CS-101', 'Introduction to Computing & Python', 'Introductory computational thinking, OOP, algorithms, and modular design in Python.', 3, 'Computer Science', faculty_ids['FAC-1001'], 'Fall 2026')
    ]
    
    course_ids = {}
    for code, title, desc, credits, dept, fac_id, sem in courses_data:
        cur.execute(
            """INSERT INTO courses (course_code, course_title, description, credits, department, faculty_id, semester)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (code, title, desc, credits, dept, fac_id, sem)
        )
        course_ids[code] = cur.lastrowid

    # 5. Enrollments
    enrollment_pairs = [
        (student_ids['STU-2026-001'], course_ids['CS-301']),
        (student_ids['STU-2026-001'], course_ids['CS-205']),
        (student_ids['STU-2026-001'], course_ids['DS-350']),
        (student_ids['STU-2026-002'], course_ids['CS-301']),
        (student_ids['STU-2026-002'], course_ids['DS-350']),
        (student_ids['STU-2026-003'], course_ids['IS-410']),
        (student_ids['STU-2026-004'], course_ids['DS-350']),
        (student_ids['STU-2026-004'], course_ids['CS-301']),
        (student_ids['STU-2026-005'], course_ids['CS-101'])
    ]
    
    enrollment_ids = []
    for stu_id, c_id in enrollment_pairs:
        cur.execute(
            "INSERT INTO enrollments (student_id, course_id, status) VALUES (?, ?, 'enrolled')",
            (stu_id, c_id)
        )
        enrollment_ids.append(cur.lastrowid)

    # 6. Sample Grades
    # Alex Johnson grades:
    # CS-301 (Enrollment 1) -> Score 94 (A, 4.0)
    # CS-205 (Enrollment 2) -> Score 88 (B+, 3.5)
    # DS-350 (Enrollment 3) -> Score 96 (A+, 4.0)
    grades_data = [
        (1, 'Overall', 94.0, 100.0, 'A', 4.0, 'Outstanding full-stack milestone submission and clean code design.', user_ids['faculty@campushub.com']),
        (2, 'Overall', 88.5, 100.0, 'B+', 3.5, 'Good grasp of graph algorithms and balanced search trees.', user_ids['faculty@campushub.com']),
        (3, 'Overall', 96.0, 100.0, 'A+', 4.0, 'Top percentile model accuracy in deep learning benchmark!', user_ids['alan.turing@campushub.com']),
        (4, 'Overall', 91.0, 100.0, 'A-', 3.7, 'Great UI execution on web project.', user_ids['faculty@campushub.com']),
        (6, 'Overall', 84.0, 100.0, 'B', 3.0, 'Solid presentation on cloud security vulnerability audits.', user_ids['sarah.connor@campushub.com'])
    ]
    
    for enr_id, a_type, score, max_s, l_grade, gp, fb, u_by in grades_data:
        cur.execute(
            """INSERT INTO grades (enrollment_id, assessment_type, score, max_score, letter_grade, grade_points, feedback, updated_by)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (enr_id, a_type, score, max_s, l_grade, gp, fb, u_by)
        )

    # 7. Notifications
    notifs = [
        (user_ids['student@campushub.com'], 'Grade Published: CS-301', 'Your final evaluation for CS-301 has been posted: A (94/100).', 'grade', '/student/my-grades'),
        (user_ids['student@campushub.com'], 'Welcome to Fall 2026', 'You have been successfully enrolled in 3 core academic courses.', 'enrollment', '/student/my-courses'),
        (user_ids['student@campushub.com'], 'Campus Maintenance Notice', 'Library high-speed fiber upgrades scheduled for this Saturday.', 'announcement', '/student/dashboard'),
        (user_ids['faculty@campushub.com'], 'Grading Deadline Reminder', 'Mid-semester grade submissions close by next Friday 5:00 PM.', 'info', '/faculty/gradebook'),
        (user_ids['faculty@campushub.com'], 'New Enrolled Students', '2 new students enrolled in CS-301 Advanced Web Architecture.', 'enrollment', '/faculty/my-courses'),
        (user_ids['admin@campushub.com'], 'System Initialized', 'CampusHub platform initialized with standard academic registry.', 'info', '/admin/dashboard')
    ]
    for uid, title, msg, n_type, link in notifs:
        cur.execute(
            "INSERT INTO notifications (user_id, title, message, type, link_url) VALUES (?, ?, ?, ?, ?)",
            (uid, title, msg, n_type, link)
        )

    # 8. Activity Logs
    logs = [
        (user_ids['admin@campushub.com'], 'System Seed', 'Initialized academic catalog with 5 courses and 5 student records.'),
        (user_ids['faculty@campushub.com'], 'Grade Update', 'Submitted final evaluation score for Alex Johnson in CS-301.'),
        (user_ids['admin@campushub.com'], 'Faculty Assigned', 'Assigned Prof. Robert Langdon to CS-301 and CS-205.'),
        (user_ids['student@campushub.com'], 'Student Login', 'Alex Johnson logged into CampusHub portal.')
    ]
    for uid, action, details in logs:
        cur.execute(
            "INSERT INTO activity_logs (user_id, action, details) VALUES (?, ?, ?)",
            (uid, action, details)
        )

    conn.commit()
    conn.close()
    print("Database seeded successfully with Demo Accounts, Courses, Students, Grades & Notifications!")

if __name__ == '__main__':
    seed_database()
