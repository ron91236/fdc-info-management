from app.models import db
from datetime import datetime
import json


class Enterprise(db.Model):
    __tablename__ = 'enterprises'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False, index=True)
    license_no = db.Column(db.String(100), unique=True, nullable=False, comment='营业执照号')
    type = db.Column(db.String(30), nullable=False, default='planting', comment='企业类型: planting/breeding/processing')
    supplier_category = db.Column(db.String(50), nullable=True, comment='供应商大类: agricultural/prepackaged')
    supplier_subcategory = db.Column(db.String(50), nullable=True, comment='供应商子类')
    archive_status = db.Column(db.String(20), default='incomplete', comment='档案状态: incomplete/complete/expired')
    contact_person = db.Column(db.String(50), nullable=True, comment='联系人')
    phone = db.Column(db.String(20), nullable=True)
    address = db.Column(db.String(500), nullable=True)
    status = db.Column(db.String(20), default='active')  # active / inactive
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    certificates = db.relationship('Certificate', backref='enterprise', lazy='dynamic')
    farms = db.relationship('Farm', backref='enterprise', lazy='dynamic')
    field_values = db.relationship('FieldValue', backref='enterprise', lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self, include_custom_fields=True):
        data = {
            'id': self.id,
            'name': self.name,
            'license_no': self.license_no,
            'type': self.type,
            'type_label': self.type_label(),
            'supplier_category': self.supplier_category,
            'supplier_subcategory': self.supplier_subcategory,
            'supplier_category_label': self.category_label(),
            'supplier_subcategory_label': self.subcategory_label(),
            'archive_status': self.archive_status,
            'contact_person': self.contact_person,
            'phone': self.phone,
            'address': self.address,
            'status': self.status,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }
        if include_custom_fields:
            data['custom_fields'] = self.get_custom_fields()
        return data

    def type_label(self):
        labels = {'planting': '种植', 'breeding': '养殖', 'processing': '加工'}
        return labels.get(self.type, self.type)

    def category_label(self):
        labels = {
            'agricultural': '食用农产品',
            'prepackaged': '预包装食品'
        }
        return labels.get(self.supplier_category, '')

    def subcategory_label(self):
        labels = {
            'livestock': '畜禽肉类', 'aquatic': '水产类', 'vegetable': '果蔬类', 'dried': '干调类',
            'production': '食品生产类', 'operation': '食品经营类'
        }
        return labels.get(self.supplier_subcategory, '')

    def get_custom_fields(self):
        """获取企业的自定义字段值列表"""
        result = []
        for fv in self.field_values:
            template = fv.template
            if not template:
                continue
            result.append({
                'field_template_id': fv.field_template_id,
                'field_name': template.field_name,
                'field_key': template.field_key,
                'field_type': template.field_type,
                'value': fv.get_value(),
                'options': template.get_options(),
                'required': template.required,
                'sort_order': template.sort_order,
            })
        result.sort(key=lambda x: x.get('sort_order', 0))
        return result
