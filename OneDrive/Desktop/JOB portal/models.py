from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

# Initialize SQLAlchemy instance
db = SQLAlchemy()

# -----------------------
# User Model
# -----------------------
class User(db.Model, UserMixin):
    __tablename__ = 'user'
    __table_args__ = {'extend_existing': True}

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)

    # One-to-many: User → SavedJob
    saved_jobs = db.relationship(
        'SavedJob',
        backref='user',
        lazy=True,
        cascade='all, delete-orphan'
    )

    def __repr__(self):
        return f"<User {self.email}>"


# -----------------------
# Job Model
# -----------------------
class Job(db.Model):
    __tablename__ = 'job'
    __table_args__ = {'extend_existing': True}

    id = db.Column(db.Integer, primary_key=True)
    source = db.Column(db.String(50))
    title = db.Column(db.String(200), nullable=False)
    company = db.Column(db.String(200))
    location = db.Column(db.String(200))
    salary = db.Column(db.String(100))
    url = db.Column(db.String(500))
    date_scraped = db.Column(db.DateTime, default=datetime.utcnow)

    # One-to-many: Job → SavedJob
    saved_jobs = db.relationship(
        'SavedJob',
        backref='job',
        lazy=True,
        cascade='all, delete-orphan'
    )

    def __repr__(self):
        return f"<Job {self.title} @ {self.company}>"


# -----------------------
# SavedJob Model
# -----------------------
class SavedJob(db.Model):
    __tablename__ = 'saved_job'
    __table_args__ = {'extend_existing': True}

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey('job.id'), nullable=False)

    def __repr__(self):
        return f"<SavedJob user_id={self.user_id}, job_id={self.job_id}>"