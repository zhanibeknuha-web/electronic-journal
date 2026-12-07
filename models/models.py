from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from . import db

# 1. users кестесі (Жүйе пайдаланушылары және рөлдері)
class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='student')  # 'admin', 'teacher', 'student'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Байланыстар (1-to-1)
    student = db.relationship('Student', backref='user', uselist=False, cascade='all, delete-orphan')
    teacher = db.relationship('Teacher', backref='user', uselist=False, cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username} ({self.role})>'


# 2. students кестесі (Студенттер профилі)
class Student(db.Model):
    __tablename__ = 'students'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True)
    full_name = db.Column(db.String(120), nullable=False)
    group_name = db.Column(db.String(50), nullable=False, index=True)
    phone = db.Column(db.String(30), nullable=True)
    email = db.Column(db.String(120), nullable=True)

    # Байланыстар (1-to-many)
    grades = db.relationship('Grade', backref='student', cascade='all, delete-orphan', lazy=True)

    @property
    def average_grade(self):
        if not self.grades:
            return 0.0
        return round(sum(g.grade for g in self.grades) / len(self.grades), 1)

    def __repr__(self):
        return f'<Student {self.full_name} ({self.group_name})>'


# 3. teachers кестесі (Оқытушылар профилі)
class Teacher(db.Model):
    __tablename__ = 'teachers'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True)
    full_name = db.Column(db.String(120), nullable=False)
    department = db.Column(db.String(120), nullable=False)  # Кафедрасы
    phone = db.Column(db.String(30), nullable=True)
    email = db.Column(db.String(120), nullable=True)

    # Байланыстар (1-to-many: бір мұғалім бірнеше пән жүргізе алады)
    subjects = db.relationship('Subject', backref='teacher', lazy=True)

    def __repr__(self):
        return f'<Teacher {self.full_name}>'


# 4. subjects кестесі (Пәндер)
class Subject(db.Model):
    __tablename__ = 'subjects'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False, index=True)
    description = db.Column(db.String(255), nullable=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey('teachers.id', ondelete='SET NULL'), nullable=True)

    # Байланыстар
    grades = db.relationship('Grade', backref='subject', cascade='all, delete-orphan', lazy=True)
    groups = db.relationship('SubjectGroup', backref='subject', cascade='all, delete-orphan', lazy=True)

    def __repr__(self):
        return f'<Subject {self.name}>'


# 5. subject_groups кестесі (Пән мен оқу топтарын, ағындарын бекіту)
class SubjectGroup(db.Model):
    __tablename__ = 'subject_groups'

    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id', ondelete='CASCADE'), nullable=False)
    group_name = db.Column(db.String(50), nullable=False, index=True) # мысалы: 'ПД-231', 'ПД-232'
    stream_type = db.Column(db.String(50), default='Дәріс')           # Дәріс (L), Зертхана (Lab), СӨЖ (SRO)
    stream_code = db.Column(db.String(50), nullable=True)             # 'DM 112252-4-L'
    academic_year = db.Column(db.String(20), default='2026-2027')
    semester = db.Column(db.Integer, default=1)

    def __repr__(self):
        return f'<SubjectGroup {self.group_name} -> Subject:{self.subject_id}>'


# 6. grades кестесі (Бағалар журналы)
class Grade(db.Model):
    __tablename__ = 'grades'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id', ondelete='CASCADE'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id', ondelete='CASCADE'), nullable=False)
    grade = db.Column(db.Float, nullable=False)  # 0 - 100 балл
    control_type = db.Column(db.String(50), default='Ағымдағы баға')  # ТК1, РК1, ТК2, РК2, Сессия, Жұмыс
    week_number = db.Column(db.Integer, nullable=True)                # 1 - 15 апта
    date = db.Column(db.String(20), default=lambda: datetime.now().strftime('%d.%m.%Y'))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<Grade {self.grade} (Student:{self.student_id}, Subject:{self.subject_id})>'

