from datetime import datetime, date
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Author(db.Model):
    __tablename__="authors"
    id=db.Column(db.Integer,primary_key=True)
    name=db.Column(db.String(120),nullable=False)
    institution=db.Column(db.String(180),default="")
    email=db.Column(db.String(180),default="")
    agreed_fee=db.Column(db.Numeric(12,2),nullable=False,default=20000)
    sale_date=db.Column(db.Date,nullable=False,default=date.today)
    created_at=db.Column(db.DateTime,default=datetime.utcnow)
    publications=db.relationship("Publication",backref="author",cascade="all, delete-orphan")
    payments=db.relationship("Payment",backref="author",cascade="all, delete-orphan")

class Publication(db.Model):
    __tablename__="publications"
    id=db.Column(db.Integer,primary_key=True)
    author_id=db.Column(db.Integer,db.ForeignKey("authors.id"),nullable=False)
    title=db.Column(db.String(300),nullable=False)
    journal=db.Column(db.String(200),default="")
    status=db.Column(db.String(40),nullable=False,default="Drafting")
    submitted_date=db.Column(db.Date,nullable=True)
    updated_at=db.Column(db.DateTime,default=datetime.utcnow,onupdate=datetime.utcnow)

class Payment(db.Model):
    __tablename__="payments"
    id=db.Column(db.Integer,primary_key=True)
    author_id=db.Column(db.Integer,db.ForeignKey("authors.id"),nullable=False)
    amount=db.Column(db.Numeric(12,2),nullable=False)
    payment_date=db.Column(db.Date,nullable=False,default=date.today)
    reference=db.Column(db.String(120),default="")
    created_at=db.Column(db.DateTime,default=datetime.utcnow)

class ActivityLog(db.Model):
    __tablename__="activity_logs"
    id=db.Column(db.Integer,primary_key=True)
    entity_type=db.Column(db.String(40),nullable=False)
    entity_id=db.Column(db.Integer,nullable=False)
    action=db.Column(db.String(100),nullable=False)
    detail=db.Column(db.String(300),default="")
    created_at=db.Column(db.DateTime,default=datetime.utcnow)
