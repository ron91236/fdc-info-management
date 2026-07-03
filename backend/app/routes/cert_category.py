from flask import Blueprint, request, jsonify
from app.models import db
from app.models.cert_category import CertCategory
from app.models.cert_type import CertType
from app.models.supplier_cert_requirement import SupplierCertRequirement
from app.utils.auth import admin_required, login_required, get_current_user

cert_category_bp = Blueprint('cert_category', __name__)


@cert_category_bp.route('', methods=['GET'])
@login_required
def list_categories():
    """获取证件类别树"""
    categories = CertCategory.query.order_by(CertCategory.sort_order).all()

    # 构建树形结构
    tree = {}
    for cat in categories:
        parent_code = cat.parent_code
        if parent_code not in tree:
            tree[parent_code] = {
                'parent_code': cat.parent_code,
                'parent_label': cat.parent_label,
                'children': []
            }
        tree[parent_code]['children'].append({
            'id': cat.id,
            'category_code': cat.category_code,
            'category_label': cat.category_label,
            'sort_order': cat.sort_order,
        })

    result = list(tree.values())
    return jsonify({'code': 200, 'data': result})


@cert_category_bp.route('/types', methods=['GET'])
@login_required
def list_cert_types():
    """获取证件类型列表"""
    category_id = request.args.get('category_id', type=int)
    parent_code = request.args.get('parent_code', '').strip()
    category_code = request.args.get('category_code', '').strip()

    query = CertType.query

    if category_id:
        query = query.filter_by(category_id=category_id)
    elif category_code:
        cat = CertCategory.query.filter_by(category_code=category_code).first()
        if cat:
            query = query.filter_by(category_id=cat.id)
    elif parent_code:
        cat_ids = [c.id for c in CertCategory.query.filter_by(parent_code=parent_code).all()]
        query = query.filter(CertType.category_id.in_(cat_ids))

    types = query.order_by(CertType.sort_order).all()
    return jsonify({'code': 200, 'data': [t.to_dict() for t in types]})


@cert_category_bp.route('/types', methods=['POST'])
@admin_required
def create_cert_type():
    """管理员创建自定义证件类型"""
    data = request.get_json()
    category_id = data.get('category_id')
    type_code = data.get('type_code', '').strip()
    type_name = data.get('type_name', '').strip()

    if not category_id or not type_code or not type_name:
        return jsonify({'code': 400, 'msg': '类别、类型编码和名称不能为空'}), 400

    if CertType.query.filter_by(type_code=type_code).first():
        return jsonify({'code': 400, 'msg': '该类型编码已存在'}), 400

    cert_type = CertType(
        category_id=category_id,
        type_code=type_code,
        type_name=type_name,
        is_system_preset=False,
        sort_order=data.get('sort_order', 0)
    )
    cert_type.set_core_fields(data.get('core_fields', []))
    db.session.add(cert_type)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '创建成功', 'data': cert_type.to_dict()})


@cert_category_bp.route('/types/<int:id>', methods=['PUT'])
@admin_required
def update_cert_type(id):
    """更新证件类型"""
    cert_type = CertType.query.get_or_404(id)
    data = request.get_json()

    if data.get('type_name'):
        cert_type.type_name = data['type_name'].strip()
    if 'core_fields' in data:
        cert_type.set_core_fields(data['core_fields'])
    if 'sort_order' in data:
        cert_type.sort_order = data['sort_order']

    db.session.commit()
    return jsonify({'code': 200, 'msg': '更新成功', 'data': cert_type.to_dict()})


@cert_category_bp.route('/types/<int:id>', methods=['DELETE'])
@admin_required
def delete_cert_type(id):
    """删除证件类型（仅自定义类型）"""
    cert_type = CertType.query.get_or_404(id)
    if cert_type.is_system_preset:
        return jsonify({'code': 400, 'msg': '系统预设类型不能删除'}), 400

    db.session.delete(cert_type)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '删除成功'})


@cert_category_bp.route('/supplier-requirements', methods=['GET'])
@login_required
def list_supplier_requirements():
    """获取供应商证件需求配置"""
    supplier_category = request.args.get('supplier_category', '').strip()
    supplier_subcategory = request.args.get('supplier_subcategory', '').strip()

    query = SupplierCertRequirement.query
    if supplier_category:
        query = query.filter_by(supplier_category=supplier_category)
    if supplier_subcategory:
        query = query.filter_by(supplier_subcategory=supplier_subcategory)

    reqs = query.order_by(SupplierCertRequirement.sort_order).all()
    return jsonify({'code': 200, 'data': [r.to_dict() for r in reqs]})
