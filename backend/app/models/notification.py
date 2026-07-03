from app.models import db
from datetime import datetime


class Notification(db.Model):
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=True)
    type = db.Column(db.String(30), default='system', comment='notification type: expiry/system')
    is_read = db.Column(db.Boolean, default=False)
    related_type = db.Column(db.String(30), nullable=True, comment='related entity: enterprise/certificate')
    related_id = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref=db.backref('notifications', lazy='dynamic'))

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'title': self.title,
            'content': self.content,
            'type': self.type,
            'is_read': self.is_read,
            'related_type': self.related_type,
            'related_id': self.related_id,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }
