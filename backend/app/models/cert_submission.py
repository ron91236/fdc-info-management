from app.models import db
from datetime import datetime


class CertSubmission(db.Model):
    __tablename__ = 'cert_submissions'

    id = db.Column(db.Integer, primary_key=True)
    batch_no = db.Column(db.String(100), unique=True, nullable=False, comment='提交批次号')
    enterprise_id = db.Column(db.Integer, db.ForeignKey('enterprises.id'), nullable=False)
    submit_status = db.Column(db.String(20), default='draft', comment='draft/submitted/completed')
    submitted_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    submitted_at = db.Column(db.DateTime, nullable=True)
    reviewed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    submitter = db.relationship('User', foreign_keys=[submitted_by])
    enterprise = db.relationship('Enterprise', backref=db.backref('cert_submissions', lazy='dynamic'))
    certificates = db.relationship('Certificate', backref='submission', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'batch_no': self.batch_no,
            'enterprise_id': self.enterprise_id,
            'enterprise_name': self.enterprise.name if self.enterprise else None,
            'submit_status': self.submit_status,
            'submitted_by': self.submitted_by,
            'submitter_name': self.submitter.username if self.submitter else None,
            'submitted_at': self.submitted_at.strftime('%Y-%m-%d %H:%M:%S') if self.submitted_at else None,
            'reviewed_at': self.reviewed_at.strftime('%Y-%m-%d %H:%M:%S') if self.reviewed_at else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'certificate_count': self.certificates.count(),
        }
