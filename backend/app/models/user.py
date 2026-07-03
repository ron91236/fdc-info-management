from app.models import db
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='supplier')  # admin / supplier
    enterprise_id = db.Column(db.Integer, db.ForeignKey('enterprises.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    enterprise = db.relationship('Enterprise', backref=db.backref('users', lazy='dynamic'))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'role': self.role,
            'enterprise_id': self.enterprise_id,
            'enterprise_name': self.enterprise.name if self.enterprise else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }
