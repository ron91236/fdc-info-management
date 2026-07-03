from app.models import db
from datetime import datetime


class CertCategory(db.Model):
    __tablename__ = 'cert_categories'

    id = db.Column(db.Integer, primary_key=True)
    parent_code = db.Column(db.String(50), nullable=False, comment='大类编码: agricultural/prepackaged')
    parent_label = db.Column(db.String(100), nullable=False, comment='大类名称: 食用农产品/预包装食品')
    category_code = db.Column(db.String(50), nullable=False, comment='子类编码')
    category_label = db.Column(db.String(100), nullable=False, comment='子类名称')
    sort_order = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    cert_types = db.relationship('CertType', backref='category', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'parent_code': self.parent_code,
            'parent_label': self.parent_label,
            'category_code': self.category_code,
            'category_label': self.category_label,
            'sort_order': self.sort_order,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }
