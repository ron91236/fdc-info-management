from app.models import db
from datetime import datetime
import json


class CertType(db.Model):
    __tablename__ = 'cert_types'

    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey('cert_categories.id'), nullable=False)
    type_code = db.Column(db.String(50), unique=True, nullable=False, comment='类型编码')
    type_name = db.Column(db.String(100), nullable=False, comment='类型名称')
    core_fields = db.Column(db.Text, nullable=True, comment='核心字段定义JSON数组')
    is_system_preset = db.Column(db.Boolean, default=False, comment='是否系统预设')
    sort_order = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def get_core_fields(self):
        if self.core_fields:
            try:
                return json.loads(self.core_fields)
            except (json.JSONDecodeError, TypeError):
                return []
        return []

    def set_core_fields(self, fields_list):
        self.core_fields = json.dumps(fields_list, ensure_ascii=False) if fields_list else None

    def to_dict(self):
        return {
            'id': self.id,
            'category_id': self.category_id,
            'category_label': self.category.category_label if self.category else None,
            'category_code': self.category.category_code if self.category else None,
            'parent_code': self.category.parent_code if self.category else None,
            'parent_label': self.category.parent_label if self.category else None,
            'type_code': self.type_code,
            'type_name': self.type_name,
            'core_fields': self.get_core_fields(),
            'is_system_preset': self.is_system_preset,
            'sort_order': self.sort_order,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }
