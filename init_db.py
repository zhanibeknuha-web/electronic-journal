import os
import sys

# Windows консолінде қазақ әріптері дұрыс шығуы үшін
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

from flask import Flask
from models import db
from models.models import User, Student, Teacher, Subject, SubjectGroup, Grade

def create_app():
    app = Flask(__name__)
    app.secret_key = 'electronic_journal_secret_key_2026'
    base_dir = os.path.abspath(os.path.dirname(__file__))
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(base_dir, "database.db")}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    db.init_app(app)
    return app

def init_database():
    app = create_app()
    with app.app_context():
        # Кестелерді жаңартып құру
        db.drop_all()
        db.create_all()
        print("1. Деректер қорының барлық кестелері сәтті құрылды!")

        # ---------------- 1. ӘКІМШІ (ADMIN) ----------------
        admin_user = User(
            username='admin',
            email='admin@mail.kz',
            role='admin'
        )
        admin_user.set_password('admin123')
        db.session.add(admin_user)

        # ---------------- 2. МҰҒАЛІМДЕР (TEACHERS) ----------------
        teachers_data = [
            {'username': 'teacher', 'email': 'teacher@mail.kz', 'name': 'Сүлейменов А.', 'dept': 'Ақпараттық жүйелер', 'phone': '+7 701 111 2233'},
            {'username': 'kurova', 'email': 'kurova@mail.kz', 'name': 'Күріова М.', 'dept': 'Бағдарламалау', 'phone': '+7 701 222 3344'},
            {'username': 'zhaksybekov', 'email': 'zhaksybekov@mail.kz', 'name': 'Жақсыбеков Р.', 'dept': 'Web технологиялар', 'phone': '+7 701 333 4455'}
        ]

        teacher_objs = {}
        for t in teachers_data:
            user = User(username=t['username'], email=t['email'], role='teacher')
            user.set_password('teacher123')
            db.session.add(user)
            db.session.flush()

            teacher = Teacher(
                user_id=user.id,
                full_name=t['name'],
                department=t['dept'],
                phone=t['phone'],
                email=t['email']
            )
            db.session.add(teacher)
            teacher_objs[t['username']] = teacher

        # ---------------- 3. ПӘНДЕР (SUBJECTS) ----------------
        db.session.flush()
        subjects_data = [
            {'name': 'Деректер базасы', 'desc': 'SQL, PostgreSQL, Деректер қорын басқару', 'teacher': teacher_objs['teacher']},
            {'name': 'Бағдарламалау', 'desc': 'Python, C++, ООП концепциялары', 'teacher': teacher_objs['kurova']},
            {'name': 'Web технологиялар', 'desc': 'HTML, CSS, JavaScript, Flask', 'teacher': teacher_objs['zhaksybekov']},
            {'name': 'Алгоритмдер және деректер құрылымдары', 'desc': 'Логика, алгоритмдердің күрделілігі', 'teacher': teacher_objs['teacher']},
            {'name': 'Желілік технологиялар', 'desc': 'TCP/IP, компьютерлік желілер және қауіпсіздік', 'teacher': teacher_objs['zhaksybekov']}
        ]

        subject_objs = []
        for s in subjects_data:
            sub = Subject(name=s['name'], description=s['desc'], teacher_id=s['teacher'].id)
            db.session.add(sub)
            subject_objs.append(sub)

        db.session.flush()

        # ---------------- 4. ПӘНДЕР МЕН ТОПТАРДЫ, АҒЫНДАРДЫ БЕКІТУ (SUBJECT GROUPS) ----------------
        # ПД-231 тобы: Деректер базасы, Бағдарламалау, Web технологиялар, Алгоритмдер
        # ПД-232 тобы: Деректер базасы, Бағдарламалау, Web технологиялар, Алгоритмдер, Желілік технологиялар
        groups_data = [
            # Деректер базасы
            {'sub': subject_objs[0], 'group': 'ПД-231', 'type': 'Дәріс', 'code': 'DB 2201-1-L'},
            {'sub': subject_objs[0], 'group': 'ПД-232', 'type': 'Дәріс', 'code': 'DB 2201-2-L'},
            # Бағдарламалау
            {'sub': subject_objs[1], 'group': 'ПД-231', 'type': 'Зертханалық', 'code': 'PR 2202-1-Lab'},
            {'sub': subject_objs[1], 'group': 'ПД-232', 'type': 'Зертханалық', 'code': 'PR 2202-2-Lab'},
            # Web технологиялар
            {'sub': subject_objs[2], 'group': 'ПД-231', 'type': 'Дәріс', 'code': 'WT 2203-1-L'},
            {'sub': subject_objs[2], 'group': 'ПД-232', 'type': 'Дәріс', 'code': 'WT 2203-2-L'},
            # Алгоритмдер
            {'sub': subject_objs[3], 'group': 'ПД-231', 'type': 'СӨЖ', 'code': 'AL 2204-1-SRO'},
            {'sub': subject_objs[3], 'group': 'ПД-232', 'type': 'СӨЖ', 'code': 'AL 2204-2-SRO'},
            # Желілік технологиялар (тек ПД-232 тобына)
            {'sub': subject_objs[4], 'group': 'ПД-232', 'type': 'Дәріс', 'code': 'NW 2205-1-L'},
        ]

        for gd in groups_data:
            sg = SubjectGroup(
                subject_id=gd['sub'].id,
                group_name=gd['group'],
                stream_type=gd['type'],
                stream_code=gd['code'],
                academic_year='2026–2027',
                semester=1
            )
            db.session.add(sg)

        # ---------------- 5. СТУДЕНТТЕР (STUDENTS) ----------------
        students_data = [
            {'username': 'student', 'email': 'aijan@mail.kz', 'name': 'Айжан Қайратқызы', 'group': 'ПД-231', 'phone': '+7 700 123 4567'},
            {'username': 'bekzat', 'email': 'bekzat@mail.kz', 'name': 'Бекзат Ерланұлы', 'group': 'ПД-231', 'phone': '+7 700 234 5678'},
            {'username': 'dinara', 'email': 'dinara@mail.kz', 'name': 'Динара Нұрланқызы', 'group': 'ПД-231', 'phone': '+7 700 345 6789'},
            {'username': 'erasyl', 'email': 'erasyl@mail.kz', 'name': 'Ерасыл Сейітұлы', 'group': 'ПД-232', 'phone': '+7 700 456 7890'},
            {'username': 'zhanerke', 'email': 'zhanerke@mail.kz', 'name': 'Жанерке Әділқызы', 'group': 'ПД-232', 'phone': '+7 700 567 8901'}
        ]

        student_objs = []
        for st in students_data:
            user = User(username=st['username'], email=st['email'], role='student')
            user.set_password('student123')
            db.session.add(user)
            db.session.flush()

            student = Student(
                user_id=user.id,
                full_name=st['name'],
                group_name=st['group'],
                phone=st['phone'],
                email=st['email']
            )
            db.session.add(student)
            student_objs.append(student)

        # ---------------- 6. БАҒАЛАР (GRADES - ЖУРНАЛ СТРУКТУРАСЫ БОЙЫНША) ----------------
        db.session.flush()
        aijan = student_objs[0]    # ПД-231
        bekzat = student_objs[1]   # ПД-231
        dinara = student_objs[2]   # ПД-231
        erasyl = student_objs[3]   # ПД-232
        zhanerke = student_objs[4] # ПД-232

        db_sub = subject_objs[0]   # Деректер базасы

        # Айжанның «Деректер базасы» бойынша 15 апталық бағалары + РК1, РК2, Сессия
        aijan_grades_db = [
            (1, 'Апталық', 85.0), (2, 'Апталық', 90.0), (3, 'Апталық', 88.0), (4, 'Апталық', 92.0),
            (5, 'Апталық', 87.0), (6, 'Апталық', 91.0), (7, 'Апталық', 95.0),
            (None, 'РК1', 90.0),
            (8, 'Апталық', 88.0), (9, 'Апталық', 92.0), (10, 'Апталық', 89.0), (11, 'Апталық', 94.0),
            (12, 'Апталық', 90.0), (13, 'Апталық', 86.0), (14, 'Апталық', 92.0), (15, 'Апталық', 95.0),
            (None, 'РК2', 92.0),
            (None, 'Сессия', 90.0)
        ]
        for wn, ct, gr in aijan_grades_db:
            db.session.add(Grade(
                student_id=aijan.id,
                subject_id=db_sub.id,
                grade=gr,
                control_type=ct,
                week_number=wn,
                date='15.02.2026'
            ))

        # Бекзаттың бағалары (Деректер базасы)
        bekzat_grades_db = [
            (1, 'Апталық', 75.0), (2, 'Апталық', 80.0), (3, 'Апталық', 82.0), (4, 'Апталық', 78.0),
            (5, 'Апталық', 85.0), (6, 'Апталық', 80.0), (7, 'Апталық', 84.0),
            (None, 'РК1', 82.0),
            (8, 'Апталық', 80.0), (9, 'Апталық', 85.0), (10, 'Апталық', 82.0),
            (None, 'РК2', 84.0),
            (None, 'Сессия', 85.0)
        ]
        for wn, ct, gr in bekzat_grades_db:
            db.session.add(Grade(
                student_id=bekzat.id,
                subject_id=db_sub.id,
                grade=gr,
                control_type=ct,
                week_number=wn,
                date='15.02.2026'
            ))

        # Динараның бағалары (Деректер базасы)
        dinara_grades_db = [
            (1, 'Апталық', 95.0), (2, 'Апталық', 92.0), (3, 'Апталық', 90.0), (4, 'Апталық', 94.0),
            (5, 'Апталық', 96.0), (6, 'Апталық', 98.0), (7, 'Апталық', 95.0),
            (None, 'РК1', 95.0),
            (8, 'Апталық', 94.0), (9, 'Апталық', 96.0),
            (None, 'РК2', 96.0),
            (None, 'Сессия', 98.0)
        ]
        for wn, ct, gr in dinara_grades_db:
            db.session.add(Grade(
                student_id=dinara.id,
                subject_id=db_sub.id,
                grade=gr,
                control_type=ct,
                week_number=wn,
                date='15.02.2026'
            ))

        # Ерасыл мен Жанерке (ПД-232 тобы, Деректер базасы)
        db.session.add(Grade(student_id=erasyl.id, subject_id=db_sub.id, grade=78.0, control_type='Апталық', week_number=1, date='15.02.2026'))
        db.session.add(Grade(student_id=erasyl.id, subject_id=db_sub.id, grade=82.0, control_type='РК1', week_number=None, date='15.02.2026'))
        db.session.add(Grade(student_id=zhanerke.id, subject_id=db_sub.id, grade=92.0, control_type='Апталық', week_number=1, date='15.02.2026'))
        db.session.add(Grade(student_id=zhanerke.id, subject_id=db_sub.id, grade=90.0, control_type='РК1', week_number=None, date='15.02.2026'))

        # Айжанның басқа пәндері бойынша бағалары (Бағдарламалау, Web, Алгоритмдер)
        prog_sub = subject_objs[1]
        web_sub = subject_objs[2]
        algo_sub = subject_objs[3]

        for wn, gr in [(1, 90.0), (2, 85.0), (3, 95.0), (4, 88.0), (5, 92.0), (6, 90.0), (7, 94.0)]:
            db.session.add(Grade(student_id=aijan.id, subject_id=prog_sub.id, grade=gr, control_type='Апталық', week_number=wn, date='16.02.2026'))
        db.session.add(Grade(student_id=aijan.id, subject_id=prog_sub.id, grade=92.0, control_type='РК1', week_number=None, date='16.02.2026'))
        db.session.add(Grade(student_id=aijan.id, subject_id=prog_sub.id, grade=94.0, control_type='Сессия', week_number=None, date='16.02.2026'))

        for wn, gr in [(1, 78.0), (2, 82.0), (3, 80.0), (4, 85.0), (5, 83.0), (6, 79.0), (7, 84.0)]:
            db.session.add(Grade(student_id=aijan.id, subject_id=web_sub.id, grade=gr, control_type='Апталық', week_number=wn, date='08.02.2026'))
        db.session.add(Grade(student_id=aijan.id, subject_id=web_sub.id, grade=85.0, control_type='РК1', week_number=None, date='08.02.2026'))
        db.session.add(Grade(student_id=aijan.id, subject_id=web_sub.id, grade=82.0, control_type='Сессия', week_number=None, date='08.02.2026'))

        for wn, gr in [(1, 92.0), (2, 90.0), (3, 94.0), (4, 91.0), (5, 95.0), (6, 93.0), (7, 96.0)]:
            db.session.add(Grade(student_id=aijan.id, subject_id=algo_sub.id, grade=gr, control_type='Апталық', week_number=wn, date='05.02.2026'))
        db.session.add(Grade(student_id=aijan.id, subject_id=algo_sub.id, grade=90.0, control_type='РК1', week_number=None, date='05.02.2026'))
        db.session.add(Grade(student_id=aijan.id, subject_id=algo_sub.id, grade=95.0, control_type='Сессия', week_number=None, date='05.02.2026'))

        db.session.commit()
        print("2. Барлық сынақтық мәліметтер мен топтық байланыстар сәтті енгізілді!")

if __name__ == '__main__':
    init_database()
