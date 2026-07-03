from flask import Blueprint, request, jsonify
from app.models import db
from app.models.enterprise import Enterprise
from app.models.user import User
from app.models.field_value import FieldValue
from app.models.field_template import FieldTemplate
from app.utils.auth import admin_required, login_required, get_current_user

enterprise_bp = Blueprint('enterprise', __name__)


@enterprise_bp.route('', methods=['GET'])
@login_required
def list_enterprises():
    """企业列表"""
    user = get_current_user()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    keyword = request.args.get('keyword', '').strip()
    ent_type = request.args.get('type', '').strip()
    supplier_category = request.args.get('supplier_category', '').strip()
    supplier_subcategory = request.args.get('supplier_subcategory', '').strip()

    query = Enterprise.query
    # 供应商只能看自己的企业
    if user.role == 'supplier':
        query = query.filter_by(id=user.enterprise_id)

    if keyword:
        query = query.filter(
            db.or_(
                Enterprise.name.contains(keyword),
                Enterprise.license_no.contains(keyword)
            )
        )
    if ent_type:
        query = query.filter_by(type=ent_type)
    if supplier_category:
        query = query.filter_by(supplier_category=supplier_category)
    if supplier_subcategory:
        query = query.filter_by(supplier_subcategory=supplier_subcategory)

    pagination = query.order_by(Enterprise.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'code': 200,
        'data': {
            'items': [e.to_dict() for e in pagination.items],
            'total': pagination.total,
            'page': pagination.page,
            'per_page': pagination.per_page,
            'pages': pagination.pages
        }
    })


@enterprise_bp.route('/<int:id>', methods=['GET'])
@login_required
def get_enterprise(id):
    """获取企业详情"""
    user = get_current_user()
    enterprise = Enterprise.query.get_or_404(id)

    if user.role == 'supplier' and enterprise.id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权访问该企业'}), 403

    return jsonify({'code': 200, 'data': enterprise.to_dict()})


@enterprise_bp.route('', methods=['POST'])
@admin_required
def create_enterprise():
    """创建企业（管理员）"""
    data = request.get_json()
    if not data:
        return jsonify({'code': 400, 'msg': '请求数据不能为空'}), 400

    name = data.get('name', '').strip()
    license_no = data.get('license_no', '').strip()

    if not name or not license_no:
        return jsonify({'code': 400, 'msg': '企业名称和营业执照号不能为空'}), 400

    if Enterprise.query.filter_by(license_no=license_no).first():
        return jsonify({'code': 400, 'msg': '该营业执照号已存在'}), 400

    enterprise = Enterprise(
        name=name,
        license_no=license_no,
        type=data.get('type', 'planting'),
        supplier_category=data.get('supplier_category'),
        supplier_subcategory=data.get('supplier_subcategory'),
        contact_person=data.get('contact_person', '').strip(),
        phone=data.get('phone', '').strip(),
        address=data.get('address', '').strip(),
        status=data.get('status', 'active')
    )
    db.session.add(enterprise)

    # 如果提供了供应商账号信息，自动创建对应的用户
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    if username and password:
        if User.query.filter_by(username=username).first():
            db.session.rollback()
            return jsonify({'code': 400, 'msg': '该用户名已存在'}), 400
        db.session.flush()  # 先获取 enterprise.id
        supplier_user = User(
            username=username,
            role='supplier',
            enterprise_id=enterprise.id
        )
        supplier_user.set_password(password)
        db.session.add(supplier_user)

    # 保存自定义字段值
    custom_fields = data.get('custom_fields', [])
    if custom_fields:
        db.session.flush()
        _save_custom_fields(enterprise.id, custom_fields)

    db.session.commit()
    return jsonify({'code': 200, 'msg': '创建成功', 'data': enterprise.to_dict()})


@enterprise_bp.route('/<int:id>', methods=['PUT'])
@admin_required
def update_enterprise(id):
    """更新企业（管理员）"""
    enterprise = Enterprise.query.get_or_404(id)
    data = request.get_json()

    if data.get('name'):
        enterprise.name = data['name'].strip()
    if data.get('license_no'):
        license_no = data['license_no'].strip()
        existing = Enterprise.query.filter_by(license_no=license_no).first()
        if existing and existing.id != id:
            return jsonify({'code': 400, 'msg': '该营业执照号已被其他企业使用'}), 400
        enterprise.license_no = license_no
    if 'contact_person' in data:
        enterprise.contact_person = data['contact_person'].strip()
    if 'phone' in data:
        enterprise.phone = data['phone'].strip()
    if 'address' in data:
        enterprise.address = data['address'].strip()
    if 'status' in data:
        enterprise.status = data['status']
    if 'type' in data:
        enterprise.type = data['type']
    if 'supplier_category' in data:
        enterprise.supplier_category = data['supplier_category']
    if 'supplier_subcategory' in data:
        enterprise.supplier_subcategory = data['supplier_subcategory']

    # 保存自定义字段值
    custom_fields = data.get('custom_fields', [])
    if custom_fields:
        _save_custom_fields(enterprise.id, custom_fields)

    db.session.commit()
    return jsonify({'code': 200, 'msg': '更新成功', 'data': enterprise.to_dict()})


@enterprise_bp.route('/<int:id>', methods=['DELETE'])
@admin_required
def delete_enterprise(id):
    """删除企业（管理员）"""
    enterprise = Enterprise.query.get_or_404(id)
    # 检查是否有关联数据
    if enterprise.certificates.count() > 0 or enterprise.farms.count() > 0:
        return jsonify({'code': 400, 'msg': '该企业下存在合格证或基地数据，无法删除'}), 400

    # 删除关联的供应商用户
    User.query.filter_by(enterprise_id=id).delete()
    db.session.delete(enterprise)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '删除成功'})


def _save_custom_fields(enterprise_id, custom_fields):
    """保存企业自定义字段值
    custom_fields: [{field_template_id: int, value: any}, ...]
    """
    for cf in custom_fields:
        template_id = cf.get('field_template_id')
        value = cf.get('value')
        if not template_id:
            continue
        # 查找已有的值记录
        fv = FieldValue.query.filter_by(
            enterprise_id=enterprise_id, field_template_id=template_id
        ).first()
        if fv:
            fv.set_value(value)
        else:
            fv = FieldValue(
                enterprise_id=enterprise_id,
                field_template_id=template_id
            )
            fv.set_value(value)
            db.session.add(fv)
