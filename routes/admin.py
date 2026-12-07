from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from models import db
from models.models import User, Student, Teacher, Subject, Grade

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

# Қауіпсіздік: Тек әкімшіге (Admin) ғана рұқсат беру
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Бұл бетті көру үшін жүйеге кіріңіз.', 'danger')
            return redirect(url_for('login'))
        if session.get('user_role') != 'admin':
            flash('Бұл бетке тек әкімші (Admin) кіре алады! Рұқсат шектелген.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function


# ==========================================
# 1. СТУДЕНТТЕРДІ БАСҚАРУ (STUDENT CRUD)
# ==========================================

@admin_bp.route('/students')
@admin_required
def students():
    search_query = request.args.get('search', '').strip()
    group_filter = request.args.get('group', '').strip()

    query = Student.query

    if search_query:
        query = query.filter(Student.full_name.ilike(f'%{search_query}%'))
    if group_filter:
        query = query.filter(Student.group_name == group_filter)

    students_list = query.all()

    # Барлық топтардың бірегей тізімі (Фильтр үшін)
    all_groups = db.session.query(Student.group_name).distinct().all()
    groups = [g[0] for g in all_groups if g[0]]

    return render_template(
        'admin/students.html',
        students=students_list,
        groups=groups,
        selected_group=group_filter,
        search_query=search_query
    )


@admin_bp.route('/students/add', methods=['GET', 'POST'])
@admin_required
def student_add():
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        group_name = request.form.get('group_name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        # Валидация
        if not full_name or not group_name or not email:
            flash('Аты-жөні, тобы және Email міндетті түрде толтырылуы керек!', 'danger')
            return render_template('admin/student_form.html', student=None)

        if not username:
            # Email префиксінен логин жасау
            username = email.split('@')[0]
        if not password:
            password = 'student123'  # Әдепкі құпиясөз

        # Логин немесе Email бар-жоғын тексеру
        existing_user = User.query.filter((User.username == username) | (User.email == email)).first()
        if existing_user:
            flash(f'Бұл логин немесе Email ({email}) жүйеде тіркелген!', 'danger')
            return render_template('admin/student_form.html', student=None)

        # 1. User жасау
        new_user = User(username=username, email=email, role='student')
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.flush()

        # 2. Student жасау
        new_student = Student(
            user_id=new_user.id,
            full_name=full_name,
            group_name=group_name,
            phone=phone,
            email=email
        )
        db.session.add(new_student)
        db.session.commit()

        flash(f'Жаңа студент «{full_name}» сәтті қосылды! (Логин: {username})', 'success')
        return redirect(url_for('admin.students'))

    # Барлық белгілі топтарды формаға ұсыну
    all_groups = db.session.query(Student.group_name).distinct().all()
    groups = [g[0] for g in all_groups if g[0]]
    return render_template('admin/student_form.html', student=None, groups=groups)


@admin_bp.route('/students/edit/<int:student_id>', methods=['GET', 'POST'])
@admin_required
def student_edit(student_id):
    student = Student.query.get_or_404(student_id)

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        group_name = request.form.get('group_name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()

        if not full_name or not group_name or not email:
            flash('Аты-жөні, тобы және Email бос болмауы керек!', 'danger')
            return render_template('admin/student_form.html', student=student)

        student.full_name = full_name
        student.group_name = group_name
        student.phone = phone
        student.email = email

        if student.user:
            student.user.email = email

        db.session.commit()
        flash(f'«{full_name}» мәліметтері сәтті жаңартылды!', 'success')
        return redirect(url_for('admin.students'))

    all_groups = db.session.query(Student.group_name).distinct().all()
    groups = [g[0] for g in all_groups if g[0]]
    return render_template('admin/student_form.html', student=student, groups=groups)


@admin_bp.route('/students/delete/<int:student_id>', methods=['POST'])
@admin_required
def student_delete(student_id):
    student = Student.query.get_or_404(student_id)
    student_name = student.full_name
    user = student.user

    db.session.delete(student)
    if user:
        db.session.delete(user)
    db.session.commit()

    flash(f'«{student_name}» жүйеден және деректер қорынан өшірілді.', 'success')
    return redirect(url_for('admin.students'))


# ==========================================
# 2. МҰҒАЛІМДЕРДІ БАСҚАРУ (TEACHER CRUD)
# ==========================================

@admin_bp.route('/teachers')
@admin_required
def teachers():
    teachers_list = Teacher.query.all()
    return render_template('admin/teachers.html', teachers=teachers_list)


@admin_bp.route('/teachers/add', methods=['GET', 'POST'])
@admin_required
def teacher_add():
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        department = request.form.get('department', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if not full_name or not department or not email:
            flash('Аты-жөні, кафедрасы және Email міндетті!', 'danger')
            return redirect(url_for('admin.teachers'))

        if not username:
            username = email.split('@')[0]
        if not password:
            password = 'teacher123'

        existing_user = User.query.filter((User.username == username) | (User.email == email)).first()
        if existing_user:
            flash(f'Бұл пайдаланушы немесе Email ({email}) бұрыннан бар!', 'danger')
            return redirect(url_for('admin.teachers'))

        new_user = User(username=username, email=email, role='teacher')
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.flush()

        new_teacher = Teacher(
            user_id=new_user.id,
            full_name=full_name,
            department=department,
            phone=phone,
            email=email
        )
        db.session.add(new_teacher)
        db.session.commit()

        flash(f'Мұғалім «{full_name}» сәтті тіркелді! (Логин: {username})', 'success')
        return redirect(url_for('admin.teachers'))

    return redirect(url_for('admin.teachers'))


@admin_bp.route('/teachers/edit/<int:teacher_id>', methods=['POST'])
@admin_required
def teacher_edit(teacher_id):
    teacher = Teacher.query.get_or_404(teacher_id)
    full_name = request.form.get('full_name', '').strip()
    department = request.form.get('department', '').strip()
    email = request.form.get('email', '').strip()
    phone = request.form.get('phone', '').strip()

    if full_name and department and email:
        teacher.full_name = full_name
        teacher.department = department
        teacher.email = email
        teacher.phone = phone
        if teacher.user:
            teacher.user.email = email
        db.session.commit()
        flash(f'«{full_name}» мәліметтері сәтті жаңартылды!', 'success')
    else:
        flash('Міндетті өрістер толтырылмады!', 'danger')

    return redirect(url_for('admin.teachers'))


@admin_bp.route('/teachers/delete/<int:teacher_id>', methods=['POST'])
@admin_required
def teacher_delete(teacher_id):
    teacher = Teacher.query.get_or_404(teacher_id)
    name = teacher.full_name
    user = teacher.user

    db.session.delete(teacher)
    if user:
        db.session.delete(user)
    db.session.commit()

    flash(f'Мұғалім «{name}» өшірілді.', 'success')
    return redirect(url_for('admin.teachers'))


# ==========================================
# 3. ПӘНДЕРДІ БАСҚАРУ (SUBJECT CRUD)
# ==========================================

@admin_bp.route('/subjects')
@admin_required
def subjects():
    subjects_list = Subject.query.all()
    teachers_list = Teacher.query.all()
    return render_template('admin/subjects.html', subjects=subjects_list, teachers=teachers_list)


@admin_bp.route('/subjects/add', methods=['POST'])
@admin_required
def subject_add():
    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()
    teacher_id = request.form.get('teacher_id')

    if not name:
        flash('Пән атауы бос болмауы керек!', 'danger')
        return redirect(url_for('admin.subjects'))

    new_subject = Subject(
        name=name,
        description=description,
        teacher_id=int(teacher_id) if teacher_id and teacher_id.isdigit() else None
    )
    db.session.add(new_subject)
    db.session.commit()

    flash(f'«{name}» пәні сәтті қосылды!', 'success')
    return redirect(url_for('admin.subjects'))


@admin_bp.route('/subjects/edit/<int:subject_id>', methods=['POST'])
@admin_required
def subject_edit(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()
    teacher_id = request.form.get('teacher_id')

    if not name:
        flash('Пән атауы бос болмауы керек!', 'danger')
        return redirect(url_for('admin.subjects'))

    subject.name = name
    subject.description = description
    subject.teacher_id = int(teacher_id) if teacher_id and teacher_id.isdigit() else None
    db.session.commit()

    flash(f'«{name}» пәні сәтті өзгертілді!', 'success')
    return redirect(url_for('admin.subjects'))


@admin_bp.route('/subjects/delete/<int:subject_id>', methods=['POST'])
@admin_required
def subject_delete(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    name = subject.name
    db.session.delete(subject)
    db.session.commit()

    flash(f'«{name}» пәні өшірілді.', 'success')
    return redirect(url_for('admin.subjects'))


# ==========================================
# 4. ПАЙДАЛАНУШЫЛАР ЖӘНЕ РӨЛДЕРДІ БАСҚАРУ
# ==========================================

@admin_bp.route('/users')
@admin_required
def users():
    users_list = User.query.order_by(User.id.asc()).all()
    return render_template('admin/users.html', users=users_list)


@admin_bp.route('/users/role/<int:user_id>', methods=['POST'])
@admin_required
def user_change_role(user_id):
    user = User.query.get_or_404(user_id)
    new_role = request.form.get('role')

    if new_role in ['admin', 'teacher', 'student']:
        user.role = new_role
        db.session.commit()
        flash(f'«{user.username}» пайдаланушысының рөлі «{new_role}» болып өзгертілді.', 'success')
    else:
        flash('Қате рөл таңдалды!', 'danger')

    return redirect(url_for('admin.users'))
