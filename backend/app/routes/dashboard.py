"""Dashboard 数据接口"""
import os
from datetime import date, timedelta, datetime
from flask import Blueprint, jsonify
from app.utils.auth import admin_required

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/expiry', methods=['GET'])
@admin_required
def expiry_overview():
    """获取即将过期的信息（合格证 + 企业自定义日期字段 + 企业证件 + 休药期）"""
    from app.models.certificate import Certificate
    from app.models.enterprise import Enterprise
    from app.models.field_template import FieldTemplate
    from app.models.field_value import FieldValue
    from app.models.enterprise_cert import EnterpriseCert
    from app.models.farm import FarmRecord

    warn_days_str = os.environ.get('EXPIRY_WARN_DAYS', '30,15,7')
    max_days = max(int(d.strip()) for d in warn_days_str.split(','))
    today = date.today()
    deadline = today + timedelta(days=max_days)

    items = []

    # 1. 合格证即将过期
    certs = Certificate.query.filter(
        Certificate.expiry_date.isnot(None),
        Certificate.expiry_date >= today,
        Certificate.expiry_date <= deadline,
        Certificate.status == 'approved'
    ).order_by(Certificate.expiry_date.asc()).all()

    for cert in certs:
        days_left = (cert.expiry_date - today).days
        items.append({
            'kind': 'certificate',
            'kind_label': '合格证',
            'name': f'[{cert.cert_no}] {cert.product_name}',
            'enterprise_name': cert.enterprise.name if cert.enterprise else '-',
            'expire_date': cert.expiry_date.strftime('%Y-%m-%d'),
            'days_left': days_left,
        })

    # 2. 企业自定义过期字段
    expiry_templates = FieldTemplate.query.filter_by(is_expiry_field=True, field_type='date').all()
    for tpl in expiry_templates:
        field_values = FieldValue.query.filter_by(field_template_id=tpl.id).all()
        for fv in field_values:
            try:
                expire_dt = datetime.strptime(fv.value, '%Y-%m-%d').date()
            except (ValueError, TypeError):
                continue
            if today <= expire_dt <= deadline:
                enterprise = Enterprise.query.get(fv.enterprise_id)
                days_left = (expire_dt - today).days
                items.append({
                    'kind': 'enterprise_field',
                    'kind_label': '企业字段',
                    'name': f'{tpl.field_name}',
                    'enterprise_name': enterprise.name if enterprise else '-',
                    'expire_date': expire_dt.strftime('%Y-%m-%d'),
                    'days_left': days_left,
                })

    # 3. 企业证件即将过期
    ecerts = EnterpriseCert.query.filter(
        EnterpriseCert.expiry_date.isnot(None),
        EnterpriseCert.expiry_date >= today,
        EnterpriseCert.expiry_date <= deadline,
        EnterpriseCert.status == 'approved'
    ).all()
    for ec in ecerts:
        days_left = (ec.expiry_date - today).days
        enterprise = Enterprise.query.get(ec.enterprise_id)
        items.append({
            'kind': 'enterprise_cert',
            'kind_label': '企业证件',
            'name': ec.cert_no or ec.cert_type.type_name if ec.cert_type else '证件',
            'enterprise_name': enterprise.name if enterprise else '-',
            'expire_date': ec.expiry_date.strftime('%Y-%m-%d'),
            'days_left': days_left,
        })

    # 4. 休药期即将到期（未来7天内）
    withdrawal_deadline = today + timedelta(days=7)
    farm_records = FarmRecord.query.filter(
        FarmRecord.withdrawal_end.isnot(None),
        FarmRecord.withdrawal_end >= today,
        FarmRecord.withdrawal_end <= withdrawal_deadline,
        FarmRecord.record_type == 'input'
    ).all()
    for rec in farm_records:
        we = rec.withdrawal_end
        if hasattr(we, 'date'):
            we = we.date()
        days_left = (we - today).days
        farm = rec.farm
        items.append({
            'kind': 'withdrawal',
            'kind_label': '休药期',
            'name': f'{rec.input_name or rec.title} (投入品: {rec.input_name or "-"})',
            'enterprise_name': f'基地: {farm.name}' if farm else '-',
            'expire_date': we.strftime('%Y-%m-%d'),
            'days_left': days_left,
        })

    # 按剩余天数排序
    items.sort(key=lambda x: x['days_left'])

    return jsonify({'code': 200, 'data': {'items': items}})


@dashboard_bp.route('/stats', methods=['GET'])
@admin_required
def dashboard_stats():
    """Dashboard统计数据"""
    from app.models.enterprise import Enterprise
    from app.models.certificate import Certificate
    from app.models.farm import Farm
    from app.models.cert_submission import CertSubmission
    from app.models.enterprise_cert import EnterpriseCert

    return jsonify({'code': 200, 'data': {
        'enterprises': Enterprise.query.count(),
        'certificates': Certificate.query.count(),
        'pending_certs': Certificate.query.filter_by(status='pending').count(),
        'farms': Farm.query.count(),
        'pending_submissions': CertSubmission.query.filter_by(submit_status='submitted').count(),
        'pending_enterprise_certs': EnterpriseCert.query.filter_by(status='pending').count(),
    }})
