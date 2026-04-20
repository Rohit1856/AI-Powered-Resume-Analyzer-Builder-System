from datetime import datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class ResumeAnalysis(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    candidate_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=True)
    target_role = db.Column(db.String(120), nullable=False)
    overall_score = db.Column(db.Float, nullable=False)
    ats_score = db.Column(db.Float, nullable=False)
    extracted_skills = db.Column(db.Text, nullable=False)
    missing_keywords = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class ResumeProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(40), nullable=True)
    city = db.Column(db.String(80), nullable=True)
    summary = db.Column(db.Text, nullable=True)
    skills = db.Column(db.Text, nullable=True)
    experience = db.Column(db.Text, nullable=True)
    education = db.Column(db.Text, nullable=True)
    template_name = db.Column(db.String(60), nullable=False, default="executive")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)