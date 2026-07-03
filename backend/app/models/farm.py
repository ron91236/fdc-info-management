from app.models import db
from datetime import datetime
import json


class Farm(db.Model):
    __tablename__ = 'farms'

    id = db.Column(db.Integer, primary_key=True)
    enterprise_id = db.Column(db.Integer, db.ForeignKey('enterprises.id'), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    location = db.Column(db.String(500), nullable=True, comment='基地地址')
    area = db.Column(db.Float, nullable=True, comment='面积（亩）')
    crop_type = db.Column(db.String(200), nullable=True, comment='种植品种')
    status = db.Column(db.String(20), default='active')  # active / inactive
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    records = db.relationship('FarmRecord', backref='farm', lazy='dynamic',
                              order_by='FarmRecord.record_date.desc()')

    def to_dict(self):
        return {
            'id': self.id,
            'enterprise_id': self.enterprise_id,
            'enterprise_name': self.enterprise.name if self.enterprise else None,
            'name': self.name,
            'location': self.location,
            'area': self.area,
            'crop_type': self.crop_type,
            'status': self.status,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }


class FarmRecord(db.Model):
    __tablename__ = 'farm_records'

    id = db.Column(db.Integer, primary_key=True)
    farm_id = db.Column(db.Integer, db.ForeignKey('farms.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False, comment='记录标题')
    content = db.Column(db.Text, nullable=True, comment='农事描述')
    images = db.Column(db.Text, nullable=True, comment='图片路径JSON数组')
    record_date = db.Column(db.Date, nullable=False, comment='农事日期')
    # 投入品使用相关字段
    record_type = db.Column(db.String(30), default='general', comment='记录类型: general/input_usage')
    input_name = db.Column(db.String(200), nullable=True, comment='投入品名称')
    input_type = db.Column(db.String(30), nullable=True, comment='投入品类型: fertilize/spray')
    usage_amount = db.Column(db.String(100), nullable=True, comment='使用量(含单位)')
    usage_time = db.Column(db.DateTime, nullable=True, comment='使用时间')
    withdrawal_days = db.Column(db.Integer, nullable=True, comment='休药期天数')
    withdrawal_end = db.Column(db.Date, nullable=True, comment='休药到期日')
    label_images = db.Column(db.Text, nullable=True, comment='投入品标签图片JSON数组')

    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    creator = db.relationship('User')

    def get_images(self):
        if self.images:
            return json.loads(self.images)
        return []

    def set_images(self, image_list):
        self.images = json.dumps(image_list, ensure_ascii=False)

    def get_label_images(self):
        if self.label_images:
            try:
                return json.loads(self.label_images)
            except (json.JSONDecodeError, TypeError):
                return []
        return []

    def set_label_images(self, image_list):
        self.label_images = json.dumps(image_list, ensure_ascii=False) if image_list else None

    def to_dict(self):
        return {
            'id': self.id,
            'farm_id': self.farm_id,
            'farm_name': self.farm.name if self.farm else None,
            'title': self.title,
            'content': self.content,
            'images': self.get_images(),
            'record_date': self.record_date.strftime('%Y-%m-%d'),
            'record_type': self.record_type,
            'input_name': self.input_name,
            'input_type': self.input_type,
            'input_type_label': {'fertilize': '施肥', 'spray': '施药'}.get(self.input_type, ''),
            'usage_amount': self.usage_amount,
            'usage_time': self.usage_time.strftime('%Y-%m-%d') if self.usage_time else None,
            'withdrawal_days': self.withdrawal_days,
            'withdrawal_end': self.withdrawal_end.strftime('%Y-%m-%d') if self.withdrawal_end else None,
            'label_images': self.get_label_images(),
            'created_by': self.created_by,
            'creator_name': self.creator.username if self.creator else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        }
