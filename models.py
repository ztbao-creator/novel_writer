from db import db
from datetime import datetime

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True)
    password = db.Column(db.String(200))


class Document(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), default="未命名")
    content = db.Column(db.Text)
    user_id = db.Column(db.Integer)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)



