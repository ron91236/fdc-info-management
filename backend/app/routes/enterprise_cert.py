from datetime import datetime
from flask import Blueprint, request, jsonify
from app.models import db
from app.models.enterprise_cert import EnterpriseCert
from app.models.enterprise import Enterprise
from app.models.supplier_cert_requirement import SupplierCertRequirement
from app.utils.auth import admin_required, login_required, get_current_user

enterprise_cert_bp = Blueprint('enterprise_cert', __name__)


def _parse_date(date_str):
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return None


@enterprise_cert_bp.route('/enterprises/<int:enterprise_id>/certs', methods=['GET'])
@login_required
def list_enterprise_certs(enterprise_id):
    """获取企业证件列表"""
    user = get_current_user()
    if user.role == 'supplier' and enterprise_id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权访问'}), 403

    Enterprise.query.get_or_404(enterprise_id)
    certs = EnterpriseCert.query.filter_by(enterprise_id=enterprise_id).all()
    return jsonify({'code': 200, 'data': [c.to_dict() for c in certs]})


@enterprise_cert_bp.route('/enterprises/<int:enterprise_id>/certs', methods=['POST'])
@login_required
def create_enterprise_cert(enterprise_id):
    """提交/上传企业证件"""
    user = get_current_user()
    if user.role == 'supplier' and enterprise_id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权操作'}), 403

    Enterprise.query.get_or_404(enterprise_id)
    data = request.get_json()

    cert_type_id = data.get('cert_type_id')
    if not cert_type_id:
        return jsonify({'code': 400, 'msg': '请选择证件类型'}), 400

    ec = EnterpriseCert(
        enterprise_id=enterprise_id,
        cert_type_id=cert_type_id,
        cert_no=data.get('cert_no', '').strip() if data.get('cert_no') else None,
        cert_image=data.get('cert_image', '').strip() if data.get('cert_image') else None,
        issue_date=_parse_date(data.get('issue_date')),
        expiry_date=_parse_date(data.get('expiry_date')),
        status='pending'
    )
    if data.get('core_field_values'):
        ec.set_core_field_values(data['core_field_values'])

    db.session.add(ec)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '提交成功', 'data': ec.to_dict()})


@enterprise_cert_bp.route('/enterprise-certs/<int:id>', methods=['PUT'])
@login_required
def update_enterprise_cert(id):
    """更新企业证件"""
    user = get_current_user()
    ec = EnterpriseCert.query.get_or_404(id)

    if user.role == 'supplier' and ec.enterprise_id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权操作'}), 403
    if ec.status == 'approved':
        return jsonify({'code': 400, 'msg': '已审批通过的证件不能修改'}), 400

    data = request.get_json()
    if 'cert_no' in data:
        ec.cert_no = data['cert_no'].strip() if data['cert_no'] else None
    if 'cert_image' in data:
        ec.cert_image = data['cert_image']
    if 'core_field_values' in data:
        ec.set_core_field_values(data.get('core_field_values'))
    if 'issue_date' in data:
        ec.issue_date = _parse_date(data['issue_date'])
    if 'expiry_date' in data:
        ec.expiry_date = _parse_date(data['expiry_date'])

    db.session.commit()
    return jsonify({'code': 200, 'msg': '更新成功', 'data': ec.to_dict()})


@enterprise_cert_bp.route('/enterprise-certs/<int:id>', methods=['DELETE'])
@admin_required
def delete_enterprise_cert(id):
    """删除企业证件"""
    ec = EnterpriseCert.query.get_or_404(id)
    db.session.delete(ec)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '删除成功'})


@enterprise_cert_bp.route('/enterprise-certs/<int:id>/approve', methods=['POST'])
@admin_required
def approve_enterprise_cert(id):
    """审批企业证件"""
    ec = EnterpriseCert.query.get_or_404(id)
    user = get_current_user()

    if ec.status != 'pending':
        return jsonify({'code': 400, 'msg': '只有待审批的证件可以审批'}), 400

    ec.status = 'approved'
    ec.approved_by = user.id
    ec.approved_at = datetime.utcnow()
    db.session.commit()

    # 更新企业档案状态
    _update_archive_status(ec.enterprise_id)

    return jsonify({'code': 200, 'msg': '审批通过', 'data': ec.to_dict()})


@enterprise_cert_bp.route('/enterprises/<int:enterprise_id>/archive-status', methods=['GET'])
@login_required
def get_archive_status(enterprise_id):
    """获取企业档案完整度"""
    user = get_current_user()
    if user.role == 'supplier' and enterprise_id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权访问'}), 403

    enterprise = Enterprise.query.get_or_404(enterprise_id)

    # 获取该供应商类别需要的证件
    requirements = []
    if enterprise.supplier_category and enterprise.supplier_subcategory:
        requirements = SupplierCertRequirement.query.filter_by(
            supplier_category=enterprise.supplier_category,
            supplier_subcategory=enterprise.supplier_subcategory
        ).all()

    # 检查每个需要的证件类型是否已提交且审批通过
    cert_status_list = []
    completed_count = 0
    for req in requirements:
        ec = EnterpriseCert.query.filter_by(
            enterprise_id=enterprise_id,
            cert_type_id=req.cert_type_id
        ).first()
        status = 'missing'
        if ec:
            status = ec.status
        if status == 'approved':
            completed_count += 1

        cert_status_list.append({
            'cert_type_id': req.cert_type_id,
            'cert_type_name': req.cert_type.type_name if req.cert_type else None,
            'is_required': req.is_required,
            'status': status,
            'enterprise_cert': ec.to_dict() if ec else None
        })

    total_required = len(requirements)
    completeness = int((completed_count / total_required * 100)) if total_required > 0 else 0

    return jsonify({
        'code': 200,
        'data': {
            'enterprise_id': enterprise_id,
            'supplier_category': enterprise.supplier_category,
            'supplier_subcategory': enterprise.supplier_subcategory,
            'total_required': total_required,
            'completed_count': completed_count,
            'completeness': completeness,
            'certs': cert_status_list
        }
    })


def _update_archive_status(enterprise_id):
    """更新企业档案状态"""
    enterprise = Enterprise.query.get(enterprise_id)
    if not enterprise or not enterprise.supplier_category:
        return

    requirements = SupplierCertRequirement.query.filter_by(
        supplier_category=enterprise.supplier_category,
        supplier_subcategory=enterprise.supplier_subcategory,
        is_required=True
    ).all()

    if not requirements:
        enterprise.archive_status = 'complete'
        return

    all_approved = True
    has_expired = False
    for req in requirements:
        ec = EnterpriseCert.query.filter_by(
            enterprise_id=enterprise_id,
            cert_type_id=req.cert_type_id
        ).first()
        if not ec or ec.status != 'approved':
            all_approved = False
        if ec and ec.status == 'expired':
            has_expired = True

    if has_expired:
        enterprise.archive_status = 'expired'
    elif all_approved:
        enterprise.archive_status = 'complete'
    else:
        enterprise.archive_status = 'incomplete'
