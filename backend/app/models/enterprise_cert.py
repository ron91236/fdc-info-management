from app.models import db
from datetime import datetime
import json


class EnterpriseCert(db.Model):
    __tablename__ = 'enterprise_certs'

    id = db.Column(db.Integer, primary_key=True)
    enterprise_id = db.Column(db.Integer, db.ForeignKey('enterprises.id'), nullable=False)
    cert_type_id = db.Column(db.Integer, db.ForeignKey('cert_types.id'), nullable=False)
    cert_no = db.Column(db.String(100), nullable=True, comment='证件编号')
    core_field_values = db.Column(db.Text, nullable=True, comment='核心字段值JSON')
    cert_image = db.Column(db.String(500), nullable=True, comment='证件扫描件路径')
    issue_date = db.Column(db.Date, nullable=True, comment='签发日期')
    expiry_date = db.Column(db.Date, nullable=True, comment='有效期至')
    status = db.Column(db.String(20), default='pending', comment='pending/approved/expired')
    approved_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    approved_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    enterprise = db.relationship('Enterprise', backref=db.backref('enterprise_certs', lazy='dynamic'))
    cert_type = db.relationship('CertType', backref=db.backref('enterprise_certs', lazy='dynamic'))
    approver = db.relationship('User', foreign_keys=[approved_by])

    def get_core_field_values(self):
        if self.core_field_values:
            try:
                return json.loads(self.core_field_values)
            except (json.JSONDecodeError, TypeError):
                return {}
        return {}

    def set_core_field_values(self, values):
        self.core_field_values = json.dumps(values, ensure_ascii=False) if values else None

    def to_dict(self):
        return {
            'id': self.id,
            'enterprise_id': self.enterprise_id,
            'enterprise_name': self.enterprise.name if self.enterprise else None,
            'cert_type_id': self.cert_type_id,
            'cert_type_name': self.cert_type.type_name if self.cert_type else None,
            'cert_no': self.cert_no,
            'core_field_values': self.get_core_field_values(),
            'cert_image': self.cert_image,
            'issue_date': self.issue_date.strftime('%Y-%m-%d') if self.issue_date else None,
            'expiry_date': self.expiry_date.strftime('%Y-%m-%d') if self.expiry_date else None,
            'status': self.status,
            'approved_by': self.approved_by,
            'approver_name': self.approver.username if self.approver else None,
            'approved_at': self.approved_at.strftime('%Y-%m-%d %H:%M:%S') if self.approved_at else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        }
