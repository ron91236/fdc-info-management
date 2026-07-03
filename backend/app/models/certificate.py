from app.models import db
from datetime import datetime
import json


class Certificate(db.Model):
    __tablename__ = 'certificates'

    id = db.Column(db.Integer, primary_key=True)
    enterprise_id = db.Column(db.Integer, db.ForeignKey('enterprises.id'), nullable=False)
    cert_type_id = db.Column(db.Integer, db.ForeignKey('cert_types.id'), nullable=True, comment='证件类型ID')
    submission_id = db.Column(db.Integer, db.ForeignKey('cert_submissions.id'), nullable=True, comment='批次提交ID')
    cert_no = db.Column(db.String(100), unique=True, nullable=False, comment='合格证编号')
    product_name = db.Column(db.String(200), nullable=False, comment='产品名称')
    batch_no = db.Column(db.String(100), nullable=True, comment='批次号')
    core_field_values = db.Column(db.Text, nullable=True, comment='核心字段值JSON')
    cert_image = db.Column(db.String(500), nullable=True, comment='证件图片路径')
    issue_date = db.Column(db.Date, nullable=True, comment='签发日期')
    expiry_date = db.Column(db.Date, nullable=True, comment='有效期至')
    status = db.Column(db.String(20), default='draft')  # draft/pending/approved/rejected
    reject_reason = db.Column(db.Text, nullable=True, comment='驳回原因')
    approved_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    approved_at = db.Column(db.DateTime, nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    creator = db.relationship('User', foreign_keys=[created_by])
    approver = db.relationship('User', foreign_keys=[approved_by])
    cert_type = db.relationship('CertType', backref=db.backref('certificates', lazy='dynamic'))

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
            'submission_id': self.submission_id,
            'submission_batch_no': self.submission.batch_no if self.submission else None,
            'cert_no': self.cert_no,
            'product_name': self.product_name,
            'batch_no': self.batch_no,
            'core_field_values': self.get_core_field_values(),
            'cert_image': self.cert_image,
            'issue_date': self.issue_date.strftime('%Y-%m-%d') if self.issue_date else None,
            'expiry_date': self.expiry_date.strftime('%Y-%m-%d') if self.expiry_date else None,
            'status': self.status,
            'reject_reason': self.reject_reason,
            'approved_by': self.approved_by,
            'approver_name': self.approver.username if self.approver else None,
            'approved_at': self.approved_at.strftime('%Y-%m-%d %H:%M:%S') if self.approved_at else None,
            'created_by': self.created_by,
            'creator_name': self.creator.username if self.creator else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None,
        }
