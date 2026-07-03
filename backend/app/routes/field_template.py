from flask import Blueprint, request, jsonify
from app.models import db
from app.models.field_template import FieldTemplate
from app.utils.auth import admin_required, login_required

field_template_bp = Blueprint('field_template', __name__)


@field_template_bp.route('', methods=['GET'])
@login_required
def list_templates():
    """获取字段模板列表"""
    enterprise_type = request.args.get('type', '').strip()
    query = FieldTemplate.query
    if enterprise_type:
        query = query.filter_by(enterprise_type=enterprise_type)
    templates = query.order_by(FieldTemplate.enterprise_type, FieldTemplate.sort_order).all()
    return jsonify({
        'code': 200,
        'data': [t.to_dict() for t in templates]
    })


@field_template_bp.route('/<int:id>', methods=['GET'])
@login_required
def get_template(id):
    """获取单个字段模板"""
    template = FieldTemplate.query.get_or_404(id)
    return jsonify({'code': 200, 'data': template.to_dict()})


@field_template_bp.route('', methods=['POST'])
@admin_required
def create_template():
    """创建字段模板"""
    data = request.get_json()
    if not data:
        return jsonify({'code': 400, 'msg': '请求数据不能为空'}), 400

    field_name = data.get('field_name', '').strip()
    field_key = data.get('field_key', '').strip()
    enterprise_type = data.get('enterprise_type', '').strip()
    field_type = data.get('field_type', '').strip()

    if not all([field_name, field_key, enterprise_type, field_type]):
        return jsonify({'code': 400, 'msg': '字段名、标识、类型和企业类型不能为空'}), 400

    if enterprise_type not in ('planting', 'breeding', 'processing'):
        return jsonify({'code': 400, 'msg': '企业类型无效'}), 400

    if field_type not in ('text', 'number', 'date', 'select', 'multi_select', 'image'):
        return jsonify({'code': 400, 'msg': '字段类型无效'}), 400

    # 检查同类型下 field_key 唯一
    existing = FieldTemplate.query.filter_by(
        enterprise_type=enterprise_type, field_key=field_key
    ).first()
    if existing:
        return jsonify({'code': 400, 'msg': '该类型下已存在相同标识的字段'}), 400

    # is_expiry_field 只有 date 类型才能设置
    is_expiry = data.get('is_expiry_field', False)
    if is_expiry and field_type != 'date':
        return jsonify({'code': 400, 'msg': '只有日期类型字段可作为过期判断字段'}), 400

    template = FieldTemplate(
        enterprise_type=enterprise_type,
        field_name=field_name,
        field_key=field_key,
        field_type=field_type,
        required=data.get('required', False),
        sort_order=data.get('sort_order', 0),
        is_expiry_field=is_expiry
    )
    template.set_options(data.get('options', []))

    db.session.add(template)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '创建成功', 'data': template.to_dict()})


@field_template_bp.route('/<int:id>', methods=['PUT'])
@admin_required
def update_template(id):
    """更新字段模板"""
    template = FieldTemplate.query.get_or_404(id)
    data = request.get_json()

    if data.get('field_name'):
        template.field_name = data['field_name'].strip()
    if data.get('field_key'):
        field_key = data['field_key'].strip()
        existing = FieldTemplate.query.filter_by(
            enterprise_type=template.enterprise_type, field_key=field_key
        ).first()
        if existing and existing.id != id:
            return jsonify({'code': 400, 'msg': '该类型下已存在相同标识的字段'}), 400
        template.field_key = field_key
    if 'field_type' in data:
        ft = data['field_type'].strip()
        if ft in ('text', 'number', 'date', 'select', 'multi_select', 'image'):
            template.field_type = ft
    if 'required' in data:
        template.required = data['required']
    if 'sort_order' in data:
        template.sort_order = data['sort_order']
    if 'is_expiry_field' in data:
        is_expiry = data['is_expiry_field']
        if is_expiry and template.field_type != 'date':
            return jsonify({'code': 400, 'msg': '只有日期类型字段可作为过期判断字段'}), 400
        template.is_expiry_field = is_expiry
    if 'options' in data:
        template.set_options(data['options'])

    db.session.commit()
    return jsonify({'code': 200, 'msg': '更新成功', 'data': template.to_dict()})


@field_template_bp.route('/<int:id>', methods=['DELETE'])
@admin_required
def delete_template(id):
    """删除字段模板（同时删除关联的字段值）"""
    template = FieldTemplate.query.get_or_404(id)
    db.session.delete(template)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '删除成功'})
