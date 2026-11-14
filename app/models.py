import enum
import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Integer, Float, Text, Boolean, DateTime, ForeignKey, Enum
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

def generate_uuid():
    return str(uuid.uuid4())

def utc_now():
    return datetime.now(timezone.utc)


# Enums
class VerificationDecision(enum.Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"


class RecommendationRunStatus(enum.Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


# 1. Identity & Profile Models
class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default="employee")  # 'employee' or 'manager'
    created_at = Column(DateTime(timezone=True), default=utc_now)

    profile = relationship("EmployeeProfile", back_populates="user", uselist=False)


class EmployeeProfile(Base):
    __tablename__ = "employee_profiles"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), unique=True, nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    department = Column(String(100), nullable=True)
    manager_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    user = relationship("User", foreign_keys=[user_id], back_populates="profile")
    skills = relationship("EmployeeSkill", back_populates="employee")


# 2. Skill Catalog & Verification Models
class Skill(Base):
    __tablename__ = "skills"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False, index=True)
    category = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)

    employee_skills = relationship("EmployeeSkill", back_populates="skill")


class EmployeeSkill(Base):
    __tablename__ = "employee_skills"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employee_profiles.id"), nullable=False)
    skill_id = Column(UUID(as_uuid=True), ForeignKey("skills.id"), nullable=False)
    proficiency_level = Column(Integer, nullable=False)  # Scale 0 to 5
    verification_status = Column(Enum(VerificationDecision), default=VerificationDecision.PENDING, nullable=False)
    verified_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    manager_comment = Column(String(500), nullable=True)

    employee = relationship("EmployeeProfile", back_populates="skills")
    skill = relationship("Skill", back_populates="employee_skills")


# 3. Job Roles & Requirements Models
class JobRole(Base):
    __tablename__ = "job_roles"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(150), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    requirements = relationship("RoleRequirement", back_populates="job_role")


class RoleRequirement(Base):
    __tablename__ = "role_requirements"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_role_id = Column(UUID(as_uuid=True), ForeignKey("job_roles.id"), nullable=False)
    skill_id = Column(UUID(as_uuid=True), ForeignKey("skills.id"), nullable=False)
    required_proficiency_level = Column(Integer, nullable=False)  # Scale 0 to 5

    job_role = relationship("JobRole", back_populates="requirements")
    skill = relationship("Skill")


# 4. Courses & Learning Models
class Course(Base):
    __tablename__ = "courses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    provider = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    course_skills = relationship("CourseSkill", back_populates="course")


class CourseSkill(Base):
    __tablename__ = "course_skills"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    course_id = Column(UUID(as_uuid=True), ForeignKey("courses.id"), nullable=False)
    skill_id = Column(UUID(as_uuid=True), ForeignKey("skills.id"), nullable=False)
    target_proficiency_boost = Column(Integer, default=1)

    course = relationship("Course", back_populates="course_skills")
    skill = relationship("Skill")


# 5. Recommendation Models
class RecommendationRun(Base):
    __tablename__ = "recommendation_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    target_role_id = Column(UUID(as_uuid=True), ForeignKey("job_roles.id"), nullable=False)
    status = Column(Enum(RecommendationRunStatus), default=RecommendationRunStatus.QUEUED, nullable=False)
    model_version = Column(String(50), default="content-match-1.0", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(Text, nullable=True)

    skill_gaps = relationship("SkillGapResult", back_populates="run")
    recommendations = relationship("CourseRecommendationResult", back_populates="run")


class SkillGapResult(Base):
    __tablename__ = "skill_gap_results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("recommendation_runs.id"), nullable=False)
    skill_id = Column(UUID(as_uuid=True), ForeignKey("skills.id"), nullable=False)
    current_level = Column(Integer, nullable=False)
    required_level = Column(Integer, nullable=False)
    gap = Column(Integer, nullable=False)

    run = relationship("RecommendationRun", back_populates="skill_gaps")
    skill = relationship("Skill")


class CourseRecommendationResult(Base):
    __tablename__ = "course_recommendation_results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("recommendation_runs.id"), nullable=False)
    course_id = Column(UUID(as_uuid=True), ForeignKey("courses.id"), nullable=False)
    rank = Column(Integer, nullable=False)
    relevance_score = Column(Float, nullable=False)
    explanation = Column(Text, nullable=False)

    run = relationship("RecommendationRun", back_populates="recommendations")
    course = relationship("Course")
