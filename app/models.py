from datetime import datetime, timezone
import uuid
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, relationship
from sqlalchemy.dialects.sqlite import CHAR

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default='employee', nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Explicitly define foreign_keys to resolve the AmbiguousForeignKeysError
    profile = relationship('EmployeeProfile', back_populates='user', foreign_keys='EmployeeProfile.user_id', uselist=False, cascade='all, delete-orphan')


class EmployeeProfile(db.Model):
    __tablename__ = 'employee_profiles'

    id = db.Column(CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(CHAR(36), db.ForeignKey('users.id'), nullable=False, unique=True)
    manager_id = db.Column(CHAR(36), db.ForeignKey('users.id'), nullable=True)
    first_name = db.Column(db.String(80), nullable=True)
    last_name = db.Column(db.String(80), nullable=True)
    department = db.Column(db.String(100), nullable=True)

    user = relationship('User', back_populates='profile', foreign_keys=[user_id])
    manager = relationship('User', foreign_keys=[manager_id])
    skills = relationship('EmployeeSkill', back_populates='employee', cascade='all, delete-orphan')


class Skill(db.Model):
    __tablename__ = 'skills'

    id = db.Column(CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(100), unique=True, nullable=False)
    category = db.Column(db.String(80), nullable=True)
    description = db.Column(db.Text, nullable=True)

    employee_skills = relationship('EmployeeSkill', back_populates='skill', cascade='all, delete-orphan')


class EmployeeSkill(db.Model):
    __tablename__ = 'employee_skills'

    id = db.Column(CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    employee_id = db.Column(CHAR(36), db.ForeignKey('employee_profiles.id'), nullable=False)
    skill_id = db.Column(CHAR(36), db.ForeignKey('skills.id'), nullable=False)
    proficiency_level = db.Column(db.Integer, default=1, nullable=False) # e.g., 1-5 scale
    verified = db.Column(db.Boolean, default=False, nullable=False)

    employee = relationship('EmployeeProfile', back_populates='skills')
    skill = relationship('Skill', back_populates='employee_skills')
