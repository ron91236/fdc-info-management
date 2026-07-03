from datetime import datetime
from flask import Blueprint, request, jsonify
from app.models import db
from app.models.cert_submission import CertSubmission
from app.models.certificate import Certificate
from app.utils.auth import admin_required, login_required, get_current_user

cert_submission_bp = Blueprint('cert_submission', __name__)


def _generate_batch_no():
    """生成批次号 SUB-YYYYMMDD-NNN"""
    today = datetime.now().strftime('%Y%m%d')
    prefix = f'SUB-{today}-'
    last = CertSubmission.query.filter(
        CertSubmission.batch_no.like(f'{prefix}%')
    ).order_by(CertSubmission.batch_no.desc()).first()
    if last:
        seq = int(last.batch_no.split('-')[-1]) + 1
    else:
        seq = 1
    return f'{prefix}{seq:03d}'


def _parse_date(date_str):
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return None


@cert_submission_bp.route('', methods=['GET'])
@login_required
def list_submissions():
    """批次提交列表"""
    user = get_current_user()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status', '').strip()
    keyword = request.args.get('keyword', '').strip()

    query = CertSubmission.query
    if user.role == 'supplier':
        query = query.filter_by(enterprise_id=user.enterprise_id)

    if status:
        query = query.filter_by(submit_status=status)
    if keyword:
        query = query.filter(CertSubmission.batch_no.contains(keyword))

    pagination = query.order_by(CertSubmission.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return jsonify({
        'code': 200,
        'data': {
            'items': [s.to_dict() for s in pagination.items],
            'total': pagination.total,
            'page': pagination.page,
            'per_page': pagination.per_page,
            'pages': pagination.pages
        }
    })


@cert_submission_bp.route('/<int:id>', methods=['GET'])
@login_required
def get_submission(id):
    """批次详情（含该批次所有证书）"""
    user = get_current_user()
    submission = CertSubmission.query.get_or_404(id)

    if user.role == 'supplier' and submission.enterprise_id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权访问该批次'}), 403

    certs = submission.certificates.order_by(Certificate.created_at).all()
    data = submission.to_dict()
    data['certificates'] = [c.to_dict() for c in certs]
    return jsonify({'code': 200, 'data': data})


@cert_submission_bp.route('', methods=['POST'])
@login_required
def create_submission():
    """批量提交证书（供应商）"""
    user = get_current_user()
    data = request.get_json()
    certificates_data = data.get('certificates', [])

    if not certificates_data:
        return jsonify({'code': 400, 'msg': '请至少添加一条证书'}), 400

    enterprise_id = user.enterprise_id
    if not enterprise_id:
        return jsonify({'code': 400, 'msg': '供应商未关联企业'}), 400

    # 创建批次
    batch_no = _generate_batch_no()
    submission = CertSubmission(
        batch_no=batch_no,
        enterprise_id=enterprise_id,
        submit_status='draft',
        submitted_by=user.id,
        submitted_at=datetime.utcnow()
    )
    db.session.add(submission)
    db.session.flush()

    # 创建证书
    created_certs = []
    for cert_data in certificates_data:
        cert_no = cert_data.get('cert_no', '').strip()
        product_name = cert_data.get('product_name', '').strip()
        if not cert_no or not product_name:
            db.session.rollback()
            return jsonify({'code': 400, 'msg': '每条证书的编号和产品名称不能为空'}), 400

        if Certificate.query.filter_by(cert_no=cert_no).first():
            db.session.rollback()
            return jsonify({'code': 400, 'msg': f'证书编号 {cert_no} 已存在'}), 400

        cert = Certificate(
            enterprise_id=enterprise_id,
            submission_id=submission.id,
            cert_type_id=cert_data.get('cert_type_id'),
            cert_no=cert_no,
            product_name=product_name,
            batch_no=cert_data.get('batch_no', '').strip(),
            cert_image=cert_data.get('cert_image', '').strip() if cert_data.get('cert_image') else None,
            issue_date=_parse_date(cert_data.get('issue_date')),
            expiry_date=_parse_date(cert_data.get('expiry_date')),
            status='draft',
            created_by=user.id
        )
        if cert_data.get('core_field_values'):
            cert.set_core_field_values(cert_data['core_field_values'])
        db.session.add(cert)
        created_certs.append(cert)

    db.session.commit()
    return jsonify({
        'code': 200,
        'msg': f'成功创建批次 {batch_no}，共 {len(created_certs)} 条证书',
        'data': submission.to_dict()
    })


@cert_submission_bp.route('/<int:id>/submit', methods=['POST'])
@login_required
def submit_for_review(id):
    """整批提交审核"""
    user = get_current_user()
    submission = CertSubmission.query.get_or_404(id)

    if user.role == 'supplier' and submission.enterprise_id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权操作该批次'}), 403

    if submission.submit_status not in ('draft',):
        return jsonify({'code': 400, 'msg': '只有草稿状态的批次可以提交审核'}), 400

    # 将批次内所有草稿证书状态改为 pending
    certs = submission.certificates.filter_by(status='draft').all()
    for cert in certs:
        cert.status = 'pending'

    submission.submit_status = 'submitted'
    submission.submitted_at = datetime.utcnow()
    db.session.commit()

    return jsonify({'code': 200, 'msg': '已提交审核', 'data': submission.to_dict()})


@cert_submission_bp.route('/<int:id>/delete', methods=['DELETE'])
@login_required
def delete_submission(id):
    """删除批次（仅草稿状态）"""
    user = get_current_user()
    submission = CertSubmission.query.get_or_404(id)

    if user.role == 'supplier' and submission.enterprise_id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权操作该批次'}), 403

    if submission.submit_status != 'draft':
        return jsonify({'code': 400, 'msg': '只能删除草稿状态的批次'}), 400

    # 删除批次内的证书
    submission.certificates.delete()
    db.session.delete(submission)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '删除成功'})
