"""Database models for users and the approved skills catalog."""
from datetime import datetime, timezone
import json
import uuid

from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


def new_id():
    return str(uuid.uuid4())


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.String(36), primary_key=True, default=new_id)
    first_name = db.Column(db.String(80), nullable=False)
    last_name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(254), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False, default="employee")
    skills_json = db.Column(db.Text, nullable=False, default="[]")
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    @property
    def skills(self):
        try:
            values = json.loads(self.skills_json or "[]")
        except (TypeError, json.JSONDecodeError):
            return []
        return values if isinstance(values, list) else []

    @skills.setter
    def skills(self, values):
        self.skills_json = json.dumps(values)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Skill(db.Model):
    __tablename__ = "skills"

    id = db.Column(db.String(36), primary_key=True, default=new_id)
    name = db.Column(db.String(100), unique=True, nullable=False, index=True)
    category = db.Column(db.String(80), nullable=True)
    description = db.Column(db.Text, nullable=True)
