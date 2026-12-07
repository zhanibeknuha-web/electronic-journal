import os
import sys
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from models import db
from models.models import User, Student, Teacher, Subject, SubjectGroup, Grade
from routes.admin import admin_bp
from routes.teacher import teacher_bp
from test_calculator import calculate_student_journal_stats, get_letter_grade

# Windows консолінде кодтауды баптау
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

app = Flask(__name__)
app.secret_key = 'electronic_journal_secret_key_2026'

# Деректер қорының байланысы (SQLite ORM)
base_dir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv("JOURNAL_DATABASE_URI") or f'sqlite:///{os.path.join(base_dir, "database.db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# Блупринттерді тіркеу
app.register_blueprint(admin_bp)
app.register_blueprint(teacher_bp)

# Қауіпсіздік: Авторизацияны тексеру декораторы
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Бұл бетті көру үшін алдымен жүйеге кіріңіз.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Басты бетке бағыттау (Рөлге байланысты)
@app.route('/')
def home():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    role = session.get('user_role')
    if role == 'teacher':
        return redirect(url_for('teacher.dashboard'))
    return redirect(url_for('dashboard'))

# Жүйеге кіру (Login)
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        role = session.get('user_role')
        if role == 'teacher':
            return redirect(url_for('teacher.dashboard'))
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        identifier = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        # 1. Бос өрістерді тексеру
        if not identifier:
            flash('Логин немесе email өрісі бос болмауы керек.', 'danger')
            return render_template('login.html')
        
        if not password:
            flash('Құпиясөз өрісі бос болмауы керек.', 'danger')
            return render_template('login.html')

        # 2. Деректер қорынан пайдаланушыны іздеу
        user = User.query.filter(
            (User.username == identifier) | (User.email == identifier)
        ).first()

        # 3. Құпиясөз хэшін салыстыру
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['user_role'] = user.role

            # Пайдаланушының толық аты
            if user.role == 'student' and user.student:
                session['user_name'] = user.student.full_name
            elif user.role == 'teacher' and user.teacher:
                session['user_name'] = user.teacher.full_name
            else:
                session['user_name'] = 'Әкімшілік'

            flash(f'Қош келдіңіз, {session["user_name"]}!', 'success')
            
            if user.role == 'teacher':
                return redirect(url_for('teacher.dashboard'))
            return redirect(url_for('dashboard'))
        else:
            flash('Логин немесе пароль дұрыс емес', 'danger')

    return render_template('login.html')

# Басқару тақтасы (Рөлге байланысты бөлу: Студент тек өз кестесі мен бағаларын көреді)
@app.route('/dashboard')
@login_required
def dashboard():
    user_role = session.get('user_role')
    user_id = session.get('user_id')

    if user_role == 'student':
        student = Student.query.filter_by(user_id=user_id).first()
        if not student:
            flash('Студент профилі табылмады.', 'danger')
            return redirect(url_for('logout'))

        # Тек осы студенттің тобына бекітілген пәндер мен ағындар (SubjectGroup)
        student_groups = SubjectGroup.query.filter_by(group_name=student.group_name).all()
        assigned_subject_ids = [sg.subject_id for sg in student_groups]
        subjects = Subject.query.filter(Subject.id.in_(assigned_subject_ids)).all() if assigned_subject_ids else []

        # Тек осы студенттің жеке бағалары
        all_student_grades = Grade.query.filter_by(student_id=student.id).all()

        # Пәндер бойынша 15 апталық және қорытынды ведомость деректерін құру
        subjects_data = []
        all_totals = []
        for s in subjects:
            sg_item = next((sg for sg in student_groups if sg.subject_id == s.id), None)
            s_grades = [g for g in all_student_grades if g.subject_id == s.id]
            stats = calculate_student_journal_stats(s_grades)
            if stats['total'] > 0:
                all_totals.append(stats['total'])
            subjects_data.append({
                'subject': s,
                'stream': sg_item,
                'stats': stats
            })

        overall_gpa = round(sum(all_totals) / len(all_totals), 1) if all_totals else 0.0

        return render_template(
            'index.html',
            student=student,
            subjects_data=subjects_data,
            overall_gpa=overall_gpa,
            user_role='student'
        )

    # Әкімші (Admin) статистикасы
    students_count = Student.query.count()
    teachers_count = Teacher.query.count()
    subjects_count = Subject.query.count()
    users_count = User.query.count()
    recent_users = User.query.order_by(User.id.desc()).limit(5).all()

    return render_template(
        'index.html',
        students_count=students_count,
        teachers_count=teachers_count,
        subjects_count=subjects_count,
        users_count=users_count,
        recent_users=recent_users,
        user_role=user_role
    )

# 4. Нақты уақыттағы синхронизация (Polling API)
@app.route('/api/grades/poll')
@login_required
def api_grades_poll():
    user_role = session.get('user_role')
    user_id = session.get('user_id')
    subject_id = request.args.get('subject_id')
    since = request.args.get('since')

    query = Grade.query
    if subject_id and subject_id.isdigit():
        query = query.filter(Grade.subject_id == int(subject_id))

    # Көріну құқығын сақтау
    if user_role == 'student':
        student = Student.query.filter_by(user_id=user_id).first()
        if not student:
            return jsonify({'status': 'success', 'grades': []})
        query = query.filter(Grade.student_id == student.id)
    elif user_role == 'teacher':
        teacher = Teacher.query.filter_by(user_id=user_id).first()
        if teacher:
            teacher_subject_ids = [s.id for s in teacher.subjects]
            query = query.filter(Grade.subject_id.in_(teacher_subject_ids))

    if since:
        try:
            since_dt = datetime.fromisoformat(since)
            query = query.filter(Grade.updated_at > since_dt)
        except Exception:
            pass

    grades = query.order_by(Grade.updated_at.desc()).limit(100).all()

    result = []
    for g in grades:
        field_type = f"w{g.week_number}" if g.control_type == 'Апталық' and g.week_number else ('rk1' if g.control_type == 'РК1' else ('rk2' if g.control_type == 'РК2' else 'exam'))
        result.append({
            'id': g.id,
            'student_id': g.student_id,
            'subject_id': g.subject_id,
            'field_type': field_type,
            'grade': g.grade,
            'updated_at': g.updated_at.isoformat() if g.updated_at else datetime.utcnow().isoformat()
        })

    return jsonify({
        'status': 'success',
        'server_time': datetime.utcnow().isoformat(),
        'grades': result
    })

# Жүйеден шығу (Logout)
@app.route('/logout')
def logout():
    session.clear()
    flash('Сіз жүйеден сәтті шықтыңыз.', 'success')
    return redirect(url_for('login'))

if __name__ == '__main__':
    if not os.path.exists(os.path.join(base_dir, 'database.db')):
        with app.app_context():
            db.create_all()
    app.run(debug=True, port=5000)

