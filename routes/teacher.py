from datetime import datetime
from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from models import db
from models.models import User, Student, Teacher, Subject, SubjectGroup, Grade
from test_calculator import calculate_student_journal_stats, get_letter_grade

teacher_bp = Blueprint('teacher', __name__, url_prefix='/teacher')

# Қауіпсіздік: Мұғалімге рұқсатты тексеру декораторы
def teacher_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Бұл бетті көру үшін жүйеге кіріңіз.', 'danger')
            return redirect(url_for('login'))
        if session.get('user_role') not in ['teacher', 'admin']:
            flash('Бұл бетке тек оқытушылар (Мұғалім) кіре алады!', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function


# 1. Мұғалімнің басты беті (Teacher Dashboard - Тек өзі жүргізетін пәндер)
@teacher_bp.route('/dashboard')
@teacher_required
def dashboard():
    user_id = session.get('user_id')
    user_role = session.get('user_role')

    if user_role == 'admin':
        # Әкімші барлық пәндерді қадағалай алады
        teacher = Teacher.query.first()
        subjects = Subject.query.all()
    else:
        teacher = Teacher.query.filter_by(user_id=user_id).first()
        subjects = teacher.subjects if teacher else []

    subject_ids = [s.id for s in subjects]
    
    # Тек осы мұғалімнің пәндері бойынша соңғы қойылған бағалар
    recent_grades = Grade.query.filter(Grade.subject_id.in_(subject_ids)).order_by(Grade.id.desc()).limit(10).all() if subject_ids else []

    # Мұғалімнің жүктемесіндегі оқу топтары мен студенттер саны
    groups_taught = db.session.query(SubjectGroup.group_name).filter(SubjectGroup.subject_id.in_(subject_ids)).distinct().all() if subject_ids else []
    group_names = [g[0] for g in groups_taught if g[0]]
    total_students = Student.query.filter(Student.group_name.in_(group_names)).count() if group_names else 0

    return render_template(
        'teacher/dashboard.html',
        teacher=teacher,
        subjects=subjects,
        recent_grades=recent_grades,
        total_students=total_students,
        group_names=group_names
    )


# 2. Пәннің электрондық академиялық журналы (Топты таңдау және студенттерді көру)
@teacher_bp.route('/subject/<int:subject_id>')
@teacher_required
def subject_journal(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    user_id = session.get('user_id')
    user_role = session.get('user_role')
    teacher = Teacher.query.filter_by(user_id=user_id).first()

    # Рұқсатты тексеру: Тек осы пәннің оқытушысы немесе әкімші көре алады
    if user_role != 'admin' and (not teacher or subject.teacher_id != teacher.id):
        flash('Қате! Сіз бұл пәннің жетекшісі емессіз және журналды көруге рұқсатыңыз жоқ.', 'danger')
        return redirect(url_for('teacher.dashboard'))

    # Пәнге бекітілген оқу топтары мен ағындар
    subject_groups = SubjectGroup.query.filter_by(subject_id=subject.id).all()
    
    # Егер топтар әзірге бекітілмеген болса, бар топтарды бекіту
    if not subject_groups:
        all_st_groups = db.session.query(Student.group_name).distinct().all()
        for gr in all_st_groups:
            if gr[0]:
                sg = SubjectGroup(
                    subject_id=subject.id,
                    group_name=gr[0],
                    stream_type='Дәріс',
                    stream_code=f'{subject.name[:2].upper()} 110-L',
                    academic_year='2026–2027',
                    semester=1
                )
                db.session.add(sg)
        db.session.commit()
        subject_groups = SubjectGroup.query.filter_by(subject_id=subject.id).all()

    # Таңдалған оқу тобы (Group Filter)
    available_groups = [sg.group_name for sg in subject_groups]
    selected_group = request.args.get('group', '').strip()
    if not selected_group or selected_group not in available_groups:
        selected_group = available_groups[0] if available_groups else ''

    active_group_info = next((sg for sg in subject_groups if sg.group_name == selected_group), None)

    # Іздеу сұранысы (студент аты бойынша)
    search_query = request.args.get('search', '').strip()

    # Тек осы топтағы студенттерді ғана жүктеу!
    st_query = Student.query.filter_by(group_name=selected_group) if selected_group else Student.query
    if search_query:
        st_query = st_query.filter(Student.full_name.ilike(f'%{search_query}%'))
    students = st_query.order_by(Student.full_name.asc()).all()

    # Тек осы студенттердің бағалары
    student_ids = [st.id for st in students]
    grades = Grade.query.filter(Grade.subject_id == subject.id, Grade.student_id.in_(student_ids)).all() if student_ids else []

    # 15 апталық бағалар мен рейтингтер матрицасы
    student_matrix = []
    for st in students:
        st_grades = [g for g in grades if g.student_id == st.id]
        stats = calculate_student_journal_stats(st_grades)
        student_matrix.append({
            'student': st,
            'weeks': stats['weeks'],
            'tk1_avg': stats['tk1_avg'],
            'rk1': stats['rk1'],
            'r1': stats['r1'],
            'tk2_avg': stats['tk2_avg'],
            'rk2': stats['rk2'],
            'r2': stats['r2'],
            'rdop': stats['rdop'],
            'exam': stats['exam'],
            'total': stats['total'],
            'letter': stats['letter'],
            'gpa': stats['gpa']
        })

    # Орташа балл есептеу
    all_scores = [m['total'] for m in student_matrix if m['total'] > 0]
    avg_score = round(sum(all_scores) / len(all_scores), 1) if all_scores else 0.0

    return render_template(
        'teacher/subject_journal.html',
        subject=subject,
        subject_groups=subject_groups,
        selected_group=selected_group,
        active_group_info=active_group_info,
        student_matrix=student_matrix,
        students=students,
        avg_score=avg_score,
        search_query=search_query
    )


# 3. Синхронизация: Нақты уақыттағы API арқылы бағаны сақтау (Real-Time Grade Sync)
@teacher_bp.route('/api/grade/save', methods=['POST'])
@teacher_required
def api_grade_save():
    user_id = session.get('user_id')
    user_role = session.get('user_role')
    teacher = Teacher.query.filter_by(user_id=user_id).first()

    data = request.get_json(silent=True) or request.form
    student_id = data.get('student_id')
    subject_id = data.get('subject_id')
    field_type = data.get('field_type') # 'w1'..'w15', 'rk1', 'rk2', 'exam'
    raw_val = data.get('grade')

    if not student_id or not subject_id or not field_type:
        return jsonify({'status': 'error', 'message': 'Міндетті параметрлер толық емес'}), 400

    # API тек журналдағы 15 апта, РК1/РК2 және емтихан өрістерін қабылдайды.
    is_week_field = (
        field_type.startswith('w')
        and field_type[1:].isdigit()
        and 1 <= int(field_type[1:]) <= 15
    )
    if field_type not in {'rk1', 'rk2', 'exam'} and not is_week_field:
        return jsonify({'status': 'error', 'message': 'Журнал өрісі жарамсыз'}), 400

    subject = Subject.query.get(subject_id)
    if not subject:
        return jsonify({'status': 'error', 'message': 'Пән табылмады'}), 404

    if user_role != 'admin' and (not teacher or subject.teacher_id != teacher.id):
        return jsonify({'status': 'error', 'message': 'Бұл пәнге баға қою құқығы шектелген'}), 403

    student_id = int(student_id)
    subject_id = int(subject_id)

    # Мән бос болса (өшіру немесе тазарту)
    if raw_val is None or str(raw_val).strip() == '':
        if field_type.startswith('w'):
            wn = int(field_type[1:])
            Grade.query.filter_by(student_id=student_id, subject_id=subject_id, control_type='Апталық', week_number=wn).delete()
        elif field_type == 'rk1':
            Grade.query.filter_by(student_id=student_id, subject_id=subject_id, control_type='РК1').delete()
        elif field_type == 'rk2':
            Grade.query.filter_by(student_id=student_id, subject_id=subject_id, control_type='РК2').delete()
        elif field_type == 'exam':
            Grade.query.filter(Grade.student_id == student_id, Grade.subject_id == subject_id, Grade.control_type.in_(['Сессия', 'Емтихан'])).delete()
        db.session.commit()
    else:
        try:
            grade_float = float(raw_val)
        except ValueError:
            return jsonify({'status': 'error', 'message': 'Баға сан болуы керек'}), 400

        if grade_float < 0 or grade_float > 100:
            return jsonify({'status': 'error', 'message': 'Баға 0 мен 100 аралығында болуы керек'}), 400

        grade_float = round(grade_float, 1)

        if field_type.startswith('w'):
            wn = int(field_type[1:])
            g_obj = Grade.query.filter_by(student_id=student_id, subject_id=subject_id, control_type='Апталық', week_number=wn).first()
            if not g_obj:
                g_obj = Grade(student_id=student_id, subject_id=subject_id, control_type='Апталық', week_number=wn)
                db.session.add(g_obj)
            g_obj.grade = grade_float
            g_obj.updated_at = datetime.utcnow()
        elif field_type == 'rk1':
            g_obj = Grade.query.filter_by(student_id=student_id, subject_id=subject_id, control_type='РК1').first()
            if not g_obj:
                g_obj = Grade(student_id=student_id, subject_id=subject_id, control_type='РК1')
                db.session.add(g_obj)
            g_obj.grade = grade_float
            g_obj.updated_at = datetime.utcnow()
        elif field_type == 'rk2':
            g_obj = Grade.query.filter_by(student_id=student_id, subject_id=subject_id, control_type='РК2').first()
            if not g_obj:
                g_obj = Grade(student_id=student_id, subject_id=subject_id, control_type='РК2')
                db.session.add(g_obj)
            g_obj.grade = grade_float
            g_obj.updated_at = datetime.utcnow()
        elif field_type == 'exam':
            g_obj = Grade.query.filter_by(student_id=student_id, subject_id=subject_id, control_type='Сессия').first()
            if not g_obj:
                g_obj = Grade(student_id=student_id, subject_id=subject_id, control_type='Сессия')
                db.session.add(g_obj)
            g_obj.grade = grade_float
            g_obj.updated_at = datetime.utcnow()

        db.session.commit()

    # Студенттің жаңартылған рейтингтерін есептеп қайтару
    st_grades = Grade.query.filter_by(student_id=student_id, subject_id=subject_id).all()
    stats = calculate_student_journal_stats(st_grades)

    return jsonify({
        'status': 'success',
        'student_id': student_id,
        'subject_id': subject_id,
        'field_type': field_type,
        'grade': raw_val,
        'stats': stats,
        'server_time': datetime.utcnow().isoformat()
    })


# 4. Баға қою (Дәстүрлі формамен - Legacy Form Support)
@teacher_bp.route('/grade/add', methods=['POST'])
@teacher_required
def grade_add():
    student_id = request.form.get('student_id')
    subject_id = request.form.get('subject_id')
    grade_val = request.form.get('grade')
    control_type = request.form.get('control_type', 'Апталық')
    week_number = request.form.get('week_number')
    grade_date = request.form.get('date') or datetime.now().strftime('%d.%m.%Y')

    if not student_id or not subject_id or not grade_val:
        flash('Студентті және бағаны міндетті түрде көрсетіңіз!', 'danger')
        return redirect(request.referrer or url_for('teacher.dashboard'))

    try:
        grade_float = float(grade_val)
    except ValueError:
        flash('Баға сан түрінде енгізілуі керек!', 'danger')
        return redirect(request.referrer or url_for('teacher.dashboard'))

    if grade_float < 0 or grade_float > 100:
        flash(f'Қате! Баға 0 мен 100 аралығында болуы керек! (Енгізілген балл: {grade_val})', 'danger')
        return redirect(request.referrer or url_for('teacher.dashboard'))

    wn_int = int(week_number) if week_number and week_number.isdigit() else None

    new_grade = Grade(
        student_id=int(student_id),
        subject_id=int(subject_id),
        grade=grade_float,
        control_type=control_type,
        week_number=wn_int,
        date=grade_date,
        updated_at=datetime.utcnow()
    )
    db.session.add(new_grade)
    db.session.commit()

    student = Student.query.get(student_id)
    student_name = student.full_name if student else 'Студентке'
    flash(f'«{student_name}» студентіне {grade_float} балл сәтті қойылды!', 'success')
    return redirect(request.referrer or url_for('teacher.subject_journal', subject_id=subject_id))


# 5. Бағаны өзгерту (Grade Editing)
@teacher_bp.route('/grade/edit/<int:grade_id>', methods=['POST'])
@teacher_required
def grade_edit(grade_id):
    grade_obj = Grade.query.get_or_404(grade_id)
    grade_val = request.form.get('grade')
    control_type = request.form.get('control_type')

    try:
        grade_float = float(grade_val)
    except (ValueError, TypeError):
        flash('Баға сан түрінде енгізілуі керек!', 'danger')
        return redirect(request.referrer or url_for('teacher.dashboard'))

    if grade_float < 0 or grade_float > 100:
        flash('Қате! Баға 0 мен 100 аралығында болуы керек!', 'danger')
        return redirect(request.referrer or url_for('teacher.dashboard'))

    grade_obj.grade = grade_float
    if control_type:
        grade_obj.control_type = control_type
    grade_obj.updated_at = datetime.utcnow()
    db.session.commit()

    flash(f'Баға {grade_float} балға сәтті өзгертілді!', 'success')
    return redirect(request.referrer or url_for('teacher.dashboard'))


# 6. Бағаны өшіру (Grade Deletion)
@teacher_bp.route('/grade/delete/<int:grade_id>', methods=['POST'])
@teacher_required
def grade_delete(grade_id):
    grade_obj = Grade.query.get_or_404(grade_id)
    subject_id = grade_obj.subject_id
    db.session.delete(grade_obj)
    db.session.commit()

    flash('Баға журналдан сәтті өшірілді.', 'success')
    return redirect(request.referrer or url_for('teacher.subject_journal', subject_id=subject_id))
