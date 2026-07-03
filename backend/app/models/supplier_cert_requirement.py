from app.models import db
from datetime import datetime


class SupplierCertRequirement(db.Model):
    __tablename__ = 'supplier_cert_requirements'

    id = db.Column(db.Integer, primary_key=True)
    supplier_category = db.Column(db.String(50), nullable=False, comment='供应商大类: agricultural/prepackaged')
    supplier_subcategory = db.Column(db.String(50), nullable=False, comment='供应商子类')
    cert_type_id = db.Column(db.Integer, db.ForeignKey('cert_types.id'), nullable=False)
    is_required = db.Column(db.Boolean, default=True, comment='是否必须')
    sort_order = db.Column(db.Integer, default=0)
    remark = db.Column(db.String(200), nullable=True, comment='备注说明')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    cert_type = db.relationship('CertType', backref=db.backref('supplier_requirements', lazy='dynamic'))

    def to_dict(self):
        return {
            'id': self.id,
            'supplier_category': self.supplier_category,
            'supplier_subcategory': self.supplier_subcategory,
            'cert_type_id': self.cert_type_id,
            'cert_type_name': self.cert_type.type_name if self.cert_type else None,
            'is_required': self.is_required,
            'sort_order': self.sort_order,
            'remark': self.remark,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        }
