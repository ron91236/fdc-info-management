from app.models import db
from datetime import datetime
import json


class FieldTemplate(db.Model):
    __tablename__ = 'field_templates'

    id = db.Column(db.Integer, primary_key=True)
    enterprise_type = db.Column(db.String(30), nullable=False, comment='企业类型: planting/breeding/processing')
    field_name = db.Column(db.String(100), nullable=False, comment='字段显示名称')
    field_key = db.Column(db.String(100), nullable=False, comment='字段标识')
    field_type = db.Column(db.String(30), nullable=False, comment='字段类型: text/number/date/select/multi_select/image')
    options = db.Column(db.Text, nullable=True, comment='选项JSON数组(select/multi_select用)')
    required = db.Column(db.Boolean, default=False, comment='是否必填')
    sort_order = db.Column(db.Integer, default=0, comment='排序')
    is_expiry_field = db.Column(db.Boolean, default=False, comment='是否作为过期判断字段(仅date类型有效)')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    field_values = db.relationship('FieldValue', backref='template', lazy='dynamic', cascade='all, delete-orphan')

    def get_options(self):
        if self.options:
            try:
                return json.loads(self.options)
            except (json.JSONDecodeError, TypeError):
                return []
        return []

    def set_options(self, options_list):
        self.options = json.dumps(options_list, ensure_ascii=False) if options_list else None

    def to_dict(self):
        return {
            'id': self.id,
            'enterprise_type': self.enterprise_type,
            'field_name': self.field_name,
            'field_key': self.field_key,
            'field_type': self.field_type,
            'options': self.get_options(),
            'required': self.required,
            'sort_order': self.sort_order,
            'is_expiry_field': self.is_expiry_field,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }
