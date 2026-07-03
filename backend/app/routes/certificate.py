from datetime import datetime
from flask import Blueprint, request, jsonify
from app.models import db
from app.models.certificate import Certificate
from app.models.cert_submission import CertSubmission
from app.utils.auth import admin_required, login_required, get_current_user

certificate_bp = Blueprint('certificate', __name__)


def _check_submission_complete(submission):
    """检查批次内所有证书是否审核完毕"""
    if not submission:
        return
    pending_count = submission.certificates.filter_by(status='pending').count()
    if pending_count == 0 and submission.submit_status == 'submitted':
        submission.submit_status = 'completed'
        submission.reviewed_at = datetime.utcnow()


@certificate_bp.route('', methods=['GET'])
@login_required
def list_certificates():
    """合格证列表"""
    user = get_current_user()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    keyword = request.args.get('keyword', '').strip()
    status = request.args.get('status', '').strip()
    cert_type_id = request.args.get('cert_type_id', type=int)
    submission_id = request.args.get('submission_id', type=int)

    query = Certificate.query
    # 供应商只能看自己企业的
    if user.role == 'supplier':
        query = query.filter_by(enterprise_id=user.enterprise_id)

    if keyword:
        query = query.filter(
            db.or_(
                Certificate.cert_no.contains(keyword),
                Certificate.product_name.contains(keyword)
            )
        )
    if status:
        query = query.filter_by(status=status)
    if cert_type_id:
        query = query.filter_by(cert_type_id=cert_type_id)
    if submission_id:
        query = query.filter_by(submission_id=submission_id)

    pagination = query.order_by(Certificate.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'code': 200,
        'data': {
            'items': [c.to_dict() for c in pagination.items],
            'total': pagination.total,
            'page': pagination.page,
            'per_page': pagination.per_page,
            'pages': pagination.pages
        }
    })


@certificate_bp.route('/<int:id>', methods=['GET'])
@login_required
def get_certificate(id):
    """合格证详情"""
    user = get_current_user()
    cert = Certificate.query.get_or_404(id)

    if user.role == 'supplier' and cert.enterprise_id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权访问该合格证'}), 403

    return jsonify({'code': 200, 'data': cert.to_dict()})


@certificate_bp.route('', methods=['POST'])
@login_required
def create_certificate():
    """创建合格证"""
    user = get_current_user()
    data = request.get_json()

    cert_no = data.get('cert_no', '').strip()
    product_name = data.get('product_name', '').strip()

    if not cert_no or not product_name:
        return jsonify({'code': 400, 'msg': '合格证编号和产品名称不能为空'}), 400

    if Certificate.query.filter_by(cert_no=cert_no).first():
        return jsonify({'code': 400, 'msg': '该合格证编号已存在'}), 400

    # 确定企业ID
    if user.role == 'admin':
        enterprise_id = data.get('enterprise_id')
        if not enterprise_id:
            return jsonify({'code': 400, 'msg': '请选择所属企业'}), 400
    else:
        enterprise_id = user.enterprise_id

    cert = Certificate(
        enterprise_id=enterprise_id,
        cert_type_id=data.get('cert_type_id'),
        cert_no=cert_no,
        product_name=product_name,
        batch_no=data.get('batch_no', '').strip(),
        cert_image=data.get('cert_image', '').strip() if data.get('cert_image') else None,
        issue_date=_parse_date(data.get('issue_date')),
        expiry_date=_parse_date(data.get('expiry_date')),
        status='draft',
        created_by=user.id
    )
    if data.get('core_field_values'):
        cert.set_core_field_values(data['core_field_values'])

    db.session.add(cert)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '创建成功', 'data': cert.to_dict()})


@certificate_bp.route('/<int:id>', methods=['PUT'])
@login_required
def update_certificate(id):
    """更新合格证"""
    user = get_current_user()
    cert = Certificate.query.get_or_404(id)

    # 权限校验：供应商只能改自己企业的，且状态不是 approved
    if user.role == 'supplier':
        if cert.enterprise_id != user.enterprise_id:
            return jsonify({'code': 403, 'msg': '无权修改该合格证'}), 403
        if cert.status == 'approved':
            return jsonify({'code': 400, 'msg': '已审批通过的合格证不能修改'}), 400
        if cert.status == 'pending':
            return jsonify({'code': 400, 'msg': '审批中的合格证不能修改'}), 400

    data = request.get_json()

    if data.get('cert_no'):
        cert_no = data['cert_no'].strip()
        existing = Certificate.query.filter_by(cert_no=cert_no).first()
        if existing and existing.id != id:
            return jsonify({'code': 400, 'msg': '该合格证编号已被使用'}), 400
        cert.cert_no = cert_no
    if data.get('product_name'):
        cert.product_name = data['product_name'].strip()
    if 'batch_no' in data:
        cert.batch_no = data['batch_no'].strip()
    if 'cert_type_id' in data:
        cert.cert_type_id = data['cert_type_id']
    if 'cert_image' in data:
        cert.cert_image = data['cert_image']
    if 'core_field_values' in data:
        cert.set_core_field_values(data.get('core_field_values'))
    if 'issue_date' in data:
        cert.issue_date = _parse_date(data['issue_date'])
    if 'expiry_date' in data:
        cert.expiry_date = _parse_date(data['expiry_date'])

    db.session.commit()
    return jsonify({'code': 200, 'msg': '更新成功', 'data': cert.to_dict()})


@certificate_bp.route('/<int:id>', methods=['DELETE'])
@login_required
def delete_certificate(id):
    """删除合格证"""
    user = get_current_user()
    cert = Certificate.query.get_or_404(id)

    if user.role == 'supplier':
        if cert.enterprise_id != user.enterprise_id:
            return jsonify({'code': 403, 'msg': '无权删除该合格证'}), 403
        if cert.status == 'approved':
            return jsonify({'code': 400, 'msg': '已审批通过的合格证不能删除'}), 400

    db.session.delete(cert)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '删除成功'})


@certificate_bp.route('/<int:id>/submit', methods=['POST'])
@login_required
def submit_certificate(id):
    """提交审批"""
    user = get_current_user()
    cert = Certificate.query.get_or_404(id)

    if user.role == 'supplier' and cert.enterprise_id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权操作该合格证'}), 403

    if cert.status not in ('draft', 'rejected'):
        return jsonify({'code': 400, 'msg': '只有草稿或被驳回的合格证可以提交审批'}), 400

    cert.status = 'pending'
    cert.reject_reason = None
    db.session.commit()
    return jsonify({'code': 200, 'msg': '已提交审批', 'data': cert.to_dict()})


@certificate_bp.route('/<int:id>/approve', methods=['POST'])
@admin_required
def approve_certificate(id):
    """审批通过"""
    cert = Certificate.query.get_or_404(id)
    user = get_current_user()

    if cert.status != 'pending':
        return jsonify({'code': 400, 'msg': '只有待审批的合格证可以审批'}), 400

    cert.status = 'approved'
    cert.approved_by = user.id
    cert.approved_at = datetime.utcnow()
    cert.reject_reason = None

    # 检查批次是否全部审核完毕
    _check_submission_complete(cert.submission)

    db.session.commit()
    return jsonify({'code': 200, 'msg': '审批通过', 'data': cert.to_dict()})


@certificate_bp.route('/<int:id>/reject', methods=['POST'])
@admin_required
def reject_certificate(id):
    """驳回合格证"""
    cert = Certificate.query.get_or_404(id)
    data = request.get_json()
    reason = data.get('reason', '').strip() if data else ''

    if cert.status != 'pending':
        return jsonify({'code': 400, 'msg': '只有待审批的合格证可以驳回'}), 400

    if not reason:
        return jsonify({'code': 400, 'msg': '请填写驳回原因'}), 400

    cert.status = 'rejected'
    cert.reject_reason = reason

    # 检查批次是否全部审核完毕
    _check_submission_complete(cert.submission)

    db.session.commit()
    return jsonify({'code': 200, 'msg': '已驳回', 'data': cert.to_dict()})


def _parse_date(date_str):
    """解析日期字符串"""
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return None
from datetime import datetime
from flask import Blueprint, request, jsonify
from app.models import db
from app.models.certificate import Certificate
from app.utils.auth import admin_required, login_required, get_current_user

certificate_bp = Blueprint('certificate', __name__)


@certificate_bp.route('', methods=['GET'])
@login_required
def list_certificates():
    """合格证列表"""
    user = get_current_user()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    keyword = request.args.get('keyword', '').strip()
    status = request.args.get('status', '').strip()

    query = Certificate.query
    # 供应商只能看自己企业的
    if user.role == 'supplier':
        query = query.filter_by(enterprise_id=user.enterprise_id)

    if keyword:
        query = query.filter(
            db.or_(
                Certificate.cert_no.contains(keyword),
                Certificate.product_name.contains(keyword)
            )
        )
    if status:
        query = query.filter_by(status=status)

    pagination = query.order_by(Certificate.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'code': 200,
        'data': {
            'items': [c.to_dict() for c in pagination.items],
            'total': pagination.total,
            'page': pagination.page,
            'per_page': pagination.per_page,
            'pages': pagination.pages
        }
    })


@certificate_bp.route('/<int:id>', methods=['GET'])
@login_required
def get_certificate(id):
    """合格证详情"""
    user = get_current_user()
    cert = Certificate.query.get_or_404(id)

    if user.role == 'supplier' and cert.enterprise_id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权访问该合格证'}), 403

    return jsonify({'code': 200, 'data': cert.to_dict()})


@certificate_bp.route('', methods=['POST'])
@login_required
def create_certificate():
    """创建合格证"""
    user = get_current_user()
    data = request.get_json()

    cert_no = data.get('cert_no', '').strip()
    product_name = data.get('product_name', '').strip()

    if not cert_no or not product_name:
        return jsonify({'code': 400, 'msg': '合格证编号和产品名称不能为空'}), 400

    if Certificate.query.filter_by(cert_no=cert_no).first():
        return jsonify({'code': 400, 'msg': '该合格证编号已存在'}), 400

    # 确定企业ID
    if user.role == 'admin':
        enterprise_id = data.get('enterprise_id')
        if not enterprise_id:
            return jsonify({'code': 400, 'msg': '请选择所属企业'}), 400
    else:
        enterprise_id = user.enterprise_id

    cert = Certificate(
        enterprise_id=enterprise_id,
        cert_no=cert_no,
        product_name=product_name,
        batch_no=data.get('batch_no', '').strip(),
        issue_date=_parse_date(data.get('issue_date')),
        expiry_date=_parse_date(data.get('expiry_date')),
        status='draft',
        created_by=user.id
    )
    db.session.add(cert)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '创建成功', 'data': cert.to_dict()})


@certificate_bp.route('/<int:id>', methods=['PUT'])
@login_required
def update_certificate(id):
    """更新合格证"""
    user = get_current_user()
    cert = Certificate.query.get_or_404(id)

    # 权限校验：供应商只能改自己企业的，且状态不是 approved
    if user.role == 'supplier':
        if cert.enterprise_id != user.enterprise_id:
            return jsonify({'code': 403, 'msg': '无权修改该合格证'}), 403
        if cert.status == 'approved':
            return jsonify({'code': 400, 'msg': '已审批通过的合格证不能修改'}), 400
        if cert.status == 'pending':
            return jsonify({'code': 400, 'msg': '审批中的合格证不能修改'}), 400

    data = request.get_json()

    if data.get('cert_no'):
        cert_no = data['cert_no'].strip()
        existing = Certificate.query.filter_by(cert_no=cert_no).first()
        if existing and existing.id != id:
            return jsonify({'code': 400, 'msg': '该合格证编号已被使用'}), 400
        cert.cert_no = cert_no
    if data.get('product_name'):
        cert.product_name = data['product_name'].strip()
    if 'batch_no' in data:
        cert.batch_no = data['batch_no'].strip()
    if 'issue_date' in data:
        cert.issue_date = _parse_date(data['issue_date'])
    if 'expiry_date' in data:
        cert.expiry_date = _parse_date(data['expiry_date'])

    db.session.commit()
    return jsonify({'code': 200, 'msg': '更新成功', 'data': cert.to_dict()})


@certificate_bp.route('/<int:id>', methods=['DELETE'])
@login_required
def delete_certificate(id):
    """删除合格证"""
    user = get_current_user()
    cert = Certificate.query.get_or_404(id)

    if user.role == 'supplier':
        if cert.enterprise_id != user.enterprise_id:
            return jsonify({'code': 403, 'msg': '无权删除该合格证'}), 403
        if cert.status == 'approved':
            return jsonify({'code': 400, 'msg': '已审批通过的合格证不能删除'}), 400

    db.session.delete(cert)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '删除成功'})


@certificate_bp.route('/<int:id>/submit', methods=['POST'])
@login_required
def submit_certificate(id):
    """提交审批"""
    user = get_current_user()
    cert = Certificate.query.get_or_404(id)

    if user.role == 'supplier' and cert.enterprise_id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权操作该合格证'}), 403

    if cert.status not in ('draft', 'rejected'):
        return jsonify({'code': 400, 'msg': '只有草稿或被驳回的合格证可以提交审批'}), 400

    cert.status = 'pending'
    cert.reject_reason = None
    db.session.commit()
    return jsonify({'code': 200, 'msg': '已提交审批', 'data': cert.to_dict()})


@certificate_bp.route('/<int:id>/approve', methods=['POST'])
@admin_required
def approve_certificate(id):
    """审批通过"""
    cert = Certificate.query.get_or_404(id)
    user = get_current_user()

    if cert.status != 'pending':
        return jsonify({'code': 400, 'msg': '只有待审批的合格证可以审批'}), 400

    cert.status = 'approved'
    cert.approved_by = user.id
    cert.approved_at = datetime.utcnow()
    cert.reject_reason = None
    db.session.commit()
    return jsonify({'code': 200, 'msg': '审批通过', 'data': cert.to_dict()})


@certificate_bp.route('/<int:id>/reject', methods=['POST'])
@admin_required
def reject_certificate(id):
    """驳回合格证"""
    cert = Certificate.query.get_or_404(id)
    data = request.get_json()
    reason = data.get('reason', '').strip() if data else ''

    if cert.status != 'pending':
        return jsonify({'code': 400, 'msg': '只有待审批的合格证可以驳回'}), 400

    if not reason:
        return jsonify({'code': 400, 'msg': '请填写驳回原因'}), 400

    cert.status = 'rejected'
    cert.reject_reason = reason
    db.session.commit()
    return jsonify({'code': 200, 'msg': '已驳回', 'data': cert.to_dict()})


def _parse_date(date_str):
    """解析日期字符串"""
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return None
