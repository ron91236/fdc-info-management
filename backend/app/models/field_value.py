from app.models import db
import json


class FieldValue(db.Model):
    __tablename__ = 'field_values'

    id = db.Column(db.Integer, primary_key=True)
    enterprise_id = db.Column(db.Integer, db.ForeignKey('enterprises.id'), nullable=False)
    field_template_id = db.Column(db.Integer, db.ForeignKey('field_templates.id'), nullable=False)
    value = db.Column(db.Text, nullable=True, comment='字段值(文本/JSON)')

    __table_args__ = (
        db.UniqueConstraint('enterprise_id', 'field_template_id', name='uq_enterprise_field'),
    )

    def get_value(self):
        """根据模板字段类型解析值"""
        if not self.value:
            return None
        template = self.template
        if not template:
            return self.value
        if template.field_type in ('multi_select', 'image'):
            try:
                return json.loads(self.value)
            except (json.JSONDecodeError, TypeError):
                return self.value
        if template.field_type == 'number':
            try:
                return float(self.value)
            except (ValueError, TypeError):
                return self.value
        return self.value

    def set_value(self, val):
        """根据类型序列化值"""
        if val is None:
            self.value = None
        elif isinstance(val, (list, dict)):
            self.value = json.dumps(val, ensure_ascii=False)
        else:
            self.value = str(val) if val is not None else None

    def to_dict(self):
        return {
            'id': self.id,
            'enterprise_id': self.enterprise_id,
            'field_template_id': self.field_template_id,
            'value': self.get_value()
        }
