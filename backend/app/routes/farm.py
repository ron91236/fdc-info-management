from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from app.models import db
from app.models.farm import Farm, FarmRecord
from app.utils.auth import admin_required, login_required, get_current_user
from app.utils.upload import save_upload

farm_bp = Blueprint('farm', __name__)


# ========== 基地管理 ==========

@farm_bp.route('', methods=['GET'])
@login_required
def list_farms():
    """基地列表"""
    user = get_current_user()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    keyword = request.args.get('keyword', '').strip()

    query = Farm.query
    if user.role == 'supplier':
        query = query.filter_by(enterprise_id=user.enterprise_id)

    if keyword:
        query = query.filter(
            db.or_(
                Farm.name.contains(keyword),
                Farm.location.contains(keyword)
            )
        )

    pagination = query.order_by(Farm.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'code': 200,
        'data': {
            'items': [f.to_dict() for f in pagination.items],
            'total': pagination.total,
            'page': pagination.page,
            'per_page': pagination.per_page,
            'pages': pagination.pages
        }
    })


@farm_bp.route('/<int:id>', methods=['GET'])
@login_required
def get_farm(id):
    """基地详情"""
    user = get_current_user()
    farm = Farm.query.get_or_404(id)

    if user.role == 'supplier' and farm.enterprise_id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权访问该基地'}), 403

    return jsonify({'code': 200, 'data': farm.to_dict()})


@farm_bp.route('', methods=['POST'])
@login_required
def create_farm():
    """创建基地"""
    user = get_current_user()
    data = request.get_json()

    name = data.get('name', '').strip()
    if not name:
        return jsonify({'code': 400, 'msg': '基地名称不能为空'}), 400

    if user.role == 'admin':
        enterprise_id = data.get('enterprise_id')
        if not enterprise_id:
            return jsonify({'code': 400, 'msg': '请选择所属企业'}), 400
    else:
        enterprise_id = user.enterprise_id

    farm = Farm(
        enterprise_id=enterprise_id,
        name=name,
        location=data.get('location', '').strip(),
        area=data.get('area'),
        crop_type=data.get('crop_type', '').strip(),
        status=data.get('status', 'active')
    )
    db.session.add(farm)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '创建成功', 'data': farm.to_dict()})


@farm_bp.route('/<int:id>', methods=['PUT'])
@login_required
def update_farm(id):
    """更新基地"""
    user = get_current_user()
    farm = Farm.query.get_or_404(id)

    if user.role == 'supplier' and farm.enterprise_id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权修改该基地'}), 403

    data = request.get_json()
    if data.get('name'):
        farm.name = data['name'].strip()
    if 'location' in data:
        farm.location = data['location'].strip()
    if 'area' in data:
        farm.area = data['area']
    if 'crop_type' in data:
        farm.crop_type = data['crop_type'].strip()
    if 'status' in data:
        farm.status = data['status']

    db.session.commit()
    return jsonify({'code': 200, 'msg': '更新成功', 'data': farm.to_dict()})


@farm_bp.route('/<int:id>', methods=['DELETE'])
@login_required
def delete_farm(id):
    """删除基地"""
    user = get_current_user()
    farm = Farm.query.get_or_404(id)

    if user.role == 'supplier' and farm.enterprise_id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权删除该基地'}), 403

    if farm.records.count() > 0:
        return jsonify({'code': 400, 'msg': '该基地下存在农事记录，无法删除'}), 400

    db.session.delete(farm)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '删除成功'})


# ========== 农事记录 ==========

@farm_bp.route('/<int:farm_id>/records', methods=['GET'])
@login_required
def list_records(farm_id):
    """农事记录列表"""
    user = get_current_user()
    farm = Farm.query.get_or_404(farm_id)

    if user.role == 'supplier' and farm.enterprise_id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权访问该基地'}), 403

    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    record_type = request.args.get('record_type', '').strip()

    query = farm.records
    if record_type:
        query = query.filter_by(record_type=record_type)
    pagination = query.paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'code': 200,
        'data': {
            'items': [r.to_dict() for r in pagination.items],
            'total': pagination.total,
            'page': pagination.page,
            'per_page': pagination.per_page,
            'pages': pagination.pages
        }
    })


@farm_bp.route('/records/<int:id>', methods=['GET'])
@login_required
def get_record(id):
    """农事记录详情"""
    user = get_current_user()
    record = FarmRecord.query.get_or_404(id)

    if user.role == 'supplier' and record.farm.enterprise_id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权访问该记录'}), 403

    return jsonify({'code': 200, 'data': record.to_dict()})


@farm_bp.route('/<int:farm_id>/records', methods=['POST'])
@login_required
def create_record(farm_id):
    """创建农事记录"""
    user = get_current_user()
    farm = Farm.query.get_or_404(farm_id)

    if user.role == 'supplier' and farm.enterprise_id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权操作该基地'}), 403

    # 支持 multipart/form-data（含图片）和 JSON 两种格式
    if request.content_type and 'multipart/form-data' in request.content_type:
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        record_date_str = request.form.get('record_date', '').strip()

        # 处理多张图片上传
        images = []
        files = request.files.getlist('images')
        for f in files:
            path = save_upload(f, subfolder='farms')
            if path:
                images.append(path)
    else:
        data = request.get_json()
        title = data.get('title', '').strip()
        content = data.get('content', '').strip()
        record_date_str = data.get('record_date', '').strip()
        images = data.get('images', [])
        record_type = data.get('record_type', 'general')
        input_name = data.get('input_name', '').strip() if data.get('input_name') else None
        input_type = data.get('input_type')
        usage_amount = data.get('usage_amount', '').strip() if data.get('usage_amount') else None
        usage_time_str = data.get('usage_time')
        withdrawal_days = data.get('withdrawal_days')
        label_images = data.get('label_images', [])

    if not title or not record_date_str:
        return jsonify({'code': 400, 'msg': '标题和日期不能为空'}), 400

    try:
        record_date = datetime.strptime(record_date_str, '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return jsonify({'code': 400, 'msg': '日期格式错误，请使用 YYYY-MM-DD'}), 400

    # 计算休药到期日
    withdrawal_end = None
    if usage_time_str and withdrawal_days:
        try:
            usage_dt = datetime.strptime(usage_time_str, '%Y-%m-%d').date()
            withdrawal_end = usage_dt + timedelta(days=int(withdrawal_days))
        except (ValueError, TypeError):
            pass

    record = FarmRecord(
        farm_id=farm_id,
        title=title,
        content=content,
        record_date=record_date,
        record_type=record_type if record_type else 'general',
        input_name=input_name,
        input_type=input_type,
        usage_amount=usage_amount,
        usage_time=datetime.strptime(usage_time_str, '%Y-%m-%d') if usage_time_str else None,
        withdrawal_days=int(withdrawal_days) if withdrawal_days else None,
        withdrawal_end=withdrawal_end,
        created_by=user.id
    )
    record.set_images(images)
    if label_images:
        record.set_label_images(label_images)
    db.session.add(record)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '创建成功', 'data': record.to_dict()})


@farm_bp.route('/records/<int:id>', methods=['PUT'])
@login_required
def update_record(id):
    """更新农事记录"""
    user = get_current_user()
    record = FarmRecord.query.get_or_404(id)

    if user.role == 'supplier' and record.farm.enterprise_id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权修改该记录'}), 403

    # 支持 multipart/form-data（含图片）和 JSON 两种格式
    if request.content_type and 'multipart/form-data' in request.content_type:
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        record_date_str = request.form.get('record_date', '').strip()

        files = request.files.getlist('images')
        if files and files[0].filename:
            new_images = list(record.get_images())
            for f in files:
                path = save_upload(f, subfolder='farms')
                if path:
                    new_images.append(path)
            record.set_images(new_images)
    else:
        data = request.get_json()
        title = data.get('title', '').strip() if 'title' in data else None
        content = data.get('content', '').strip() if 'content' in data else None
        record_date_str = data.get('record_date') if 'record_date' in data else None
        if 'images' in data:
            record.set_images(data['images'])
        if 'record_type' in data:
            record.record_type = data['record_type']
        if 'input_name' in data:
            record.input_name = data['input_name']
        if 'input_type' in data:
            record.input_type = data['input_type']
        if 'usage_amount' in data:
            record.usage_amount = data['usage_amount']
        if 'usage_time' in data:
            record.usage_time = datetime.strptime(data['usage_time'], '%Y-%m-%d') if data['usage_time'] else None
        if 'withdrawal_days' in data:
            record.withdrawal_days = int(data['withdrawal_days']) if data['withdrawal_days'] else None
        if 'label_images' in data:
            record.set_label_images(data['label_images'])
        # 重新计算休药到期日
        if record.usage_time and record.withdrawal_days:
            usage_dt = record.usage_time.date() if hasattr(record.usage_time, 'date') else record.usage_time
            record.withdrawal_end = usage_dt + timedelta(days=record.withdrawal_days)

    if title is not None:
        record.title = title
    if content is not None:
        record.content = content
    if record_date_str:
        try:
            record.record_date = datetime.strptime(record_date_str, '%Y-%m-%d').date()
        except (ValueError, TypeError):
            return jsonify({'code': 400, 'msg': '日期格式错误'}), 400

    db.session.commit()
    return jsonify({'code': 200, 'msg': '更新成功', 'data': record.to_dict()})


@farm_bp.route('/records/<int:id>', methods=['DELETE'])
@login_required
def delete_record(id):
    """删除农事记录"""
    user = get_current_user()
    record = FarmRecord.query.get_or_404(id)

    if user.role == 'supplier' and record.farm.enterprise_id != user.enterprise_id:
        return jsonify({'code': 403, 'msg': '无权删除该记录'}), 403

    db.session.delete(record)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '删除成功'})


# ========== 图片上传 ==========

@farm_bp.route('/upload-image', methods=['POST'])
@login_required
def upload_image():
    """通用图片上传接口"""
    if 'file' not in request.files:
        return jsonify({'code': 400, 'msg': '未选择文件'}), 400

    file = request.files['file']
    path = save_upload(file, subfolder='farms')
    if not path:
        return jsonify({'code': 400, 'msg': '文件类型不支持或上传失败'}), 400

    return jsonify({'code': 200, 'msg': '上传成功', 'data': {'url': path}})
