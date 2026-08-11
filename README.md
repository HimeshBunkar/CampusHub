# CampusHub - Modern Full-Stack College Management Platform

CampusHub is a modern, responsive, production-ready College Management System built using **Python Flask**, **SQLite**, and **HTML5/CSS3/Vanilla JavaScript**. It incorporates Role-Based Access Control (RBAC) across three distinct user roles: **Admin**, **Faculty**, and **Student**.

---

## 🌟 Key Features

### 🛡️ 1. Authentication & Role-Based Access Control (RBAC)
- Secure session management with encrypted password hashing (`Werkzeug`).
- Multi-role support with strict route protection and automatic redirects:
  - **Admin**: Full university governance, faculty/student registries, curriculum, enrollments, broadcasts.
  - **Faculty**: Assigned course rosters, interactive gradebook, student feedback, and course announcements.
  - **Student**: Enrolled modules, GPA transcript tracker, professor contacts, notifications, and profile settings.
- ⚡ **1-Click Instant Demo Login Switcher** on the login page for effortless testing.

### 🏛️ 2. Administrator Capabilities
- **KPI Metrics**: Real-time summary of Total Students, Total Faculty, Active Courses, and Active Enrollments.
- **Department Distribution Analytics**: Visual distribution chart using Chart.js.
- **Student Management (CRUD)**: Add, edit, deactivate, or delete student profiles with auto-user account creation.
- **Faculty Management (CRUD)**: Appoint faculty members, assign designations, rooms, and departments.
- **Course Management (CRUD)**: Create courses, assign/re-assign faculty instructors, specify credits and semesters.
- **Enrollment Management**: Register students into courses, update enrollment status (enrolled, completed, dropped), and unenroll.
- **System Broadcasts**: Dispatch platform-wide or targeted announcements to students/faculty.
- **Audit Activity Logs**: Track user logins, course assignments, and grading actions.

### 👨‍🏫 3. Faculty Capabilities
- **Teaching Overview**: View active course modules, total enrolled student count, and recent grading logs.
- **Class Roster**: Access complete student rosters with contact information and current grade standing.
- **Interactive Gradebook**:
  - Assign assessment scores (Overall, Final, Midterm, Assignments, Quizzes).
  - Automated letter grade (`A`, `B+`, etc.) & GPA points calculation.
  - Leave personalized feedback comments.
  - Automatically pushes instant notifications to the student upon grading.
- **Course Announcements**: Broadcast specific updates directly to students enrolled in that course.

### 👨‍🎓 4. Student Capabilities
- **Academic Dashboard**: View cumulative GPA, enrolled credit hours, academic standing, and recent notifications.
- **Enrolled Courses**: Detailed course cards with syllabus, professor info, email, and office location.
- **Grades & Transcript**: Full breakdown of scores, letter grades, points, instructor feedback, and print-ready transcript.
- **Real-time Notifications**: Notification bell with unread count badge, mark-as-read API, and quick links.
- **Profile & Security**: Update contact phone/address, change account password securely.

---

## 📋 Demo Credentials

| Role | Email | Password |
|---|---|---|
| **Admin** | `admin@campushub.com` | `Admin@123` |
| **Faculty** | `faculty@campushub.com` | `Faculty@123` |
| **Student** | `student@campushub.com` | `Student@123` |

---

## 🚀 Quickstart & Running Locally

### Prerequisites
- Python 3.8+ installed

### Step 1: Install Dependencies
```bash
cd CampusHub
pip install -r requirements.txt
```

### Step 2: Seed the Database (Optional / Automatic)
The database auto-seeds on first application start, or you can manually run:
```bash
python database/seed.py
```

### Step 3: Run the Application
```bash
python app.py
```

Open your browser and visit: **`http://127.0.0.1:5000`**

---

## 📂 Project Structure

```
CampusHub/
├── app.py                      # Application factory & context processor
├── config.py                   # App configuration & DB path
├── requirements.txt            # Python dependencies
├── database/
│   ├── schema.sql              # Normalized SQLite schema
│   ├── db.py                   # SQLite connection & helper utilities
│   ├── seed.py                 # Initial data seeder (users, courses, grades)
│   └── campus_hub.db           # SQLite database
├── routes/
│   ├── __init__.py
│   ├── auth_routes.py          # Authentication & RBAC decorators
│   ├── admin_routes.py         # Admin management (CRUD students, faculty, courses, enrollments)
│   ├── faculty_routes.py       # Faculty portal (rosters, gradebook, announcements)
│   ├── student_routes.py       # Student portal (courses, grades, transcript, profile)
│   └── api_routes.py           # REST APIs for notifications & stats
├── static/
│   ├── css/
│   │   ├── style.css           # Core design system tokens & utilities
│   │   └── dashboard.css       # Sidebar, topbar, tables, modal, cards
│   ├── js/
│   │   └── main.js             # Notifications, modals, table filters, demo autofill
│   └── images/
│       └── logo.svg            # CampusHub SVG branding
├── templates/
│   ├── base.html               # Main dashboard shell with notifications & sidebar
│   ├── auth/
│   │   └── login.html          # Split auth card with 1-click demo buttons
│   ├── admin/
│   │   ├── dashboard.html      # Admin KPI overview & audit log
│   │   ├── students.html       # Student directory & CRUD modal
│   │   ├── faculty.html        # Faculty directory & appointment modal
│   │   ├── courses.html        # Course catalog & faculty assign modal
│   │   ├── enrollments.html    # Enrollment management
│   │   └── announcements.html  # System broadcasts
│   ├── faculty/
│   │   ├── dashboard.html      # Faculty summary & recent grades
│   │   ├── my_courses.html     # Class roster & quick grading
│   │   ├── gradebook.html      # Gradebook & score evaluation modal
│   │   └── announcements.html  # Course-specific notice dispatch
│   └── student/
│       ├── dashboard.html      # Academic GPA summary & notifications
│       ├── my_courses.html     # Enrolled modules & instructor details
│       ├── my_grades.html      # Transcript report & GPA breakdown
│       └── profile.html        # Personal details & password changer
└── test_suite.py               # Automated verification test suite
```
