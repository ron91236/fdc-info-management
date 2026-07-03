from flask import Blueprint, request, jsonify
from app.models import db
from app.models.notification import Notification
from app.utils.auth import login_required, get_current_user

notification_bp = Blueprint('notification', __name__)


@notification_bp.route('', methods=['GET'])
@login_required
def list_notifications():
    """获取当前用户通知列表"""
    user = get_current_user()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    is_read = request.args.get('is_read')

    query = Notification.query.filter_by(user_id=user.id)
    if is_read is not None:
        query = query.filter_by(is_read=is_read == 'true')

    pagination = query.order_by(Notification.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'code': 200,
        'data': {
            'items': [n.to_dict() for n in pagination.items],
            'total': pagination.total,
            'page': pagination.page,
            'per_page': pagination.per_page,
            'pages': pagination.pages
        }
    })


@notification_bp.route('/unread', methods=['GET'])
@login_required
def unread_count():
    """获取未读通知数量"""
    user = get_current_user()
    count = Notification.query.filter_by(user_id=user.id, is_read=False).count()
    return jsonify({'code': 200, 'data': {'count': count}})


@notification_bp.route('/<int:id>/read', methods=['PUT'])
@login_required
def mark_read(id):
    """标记单条通知已读"""
    user = get_current_user()
    notification = Notification.query.filter_by(id=id, user_id=user.id).first_or_404()
    notification.is_read = True
    db.session.commit()
    return jsonify({'code': 200, 'msg': '已标记已读'})


@notification_bp.route('/read-all', methods=['PUT'])
@login_required
def mark_all_read():
    """标记所有通知已读"""
    user = get_current_user()
    Notification.query.filter_by(user_id=user.id, is_read=False).update({'is_read': True})
    db.session.commit()
    return jsonify({'code': 200, 'msg': '全部已标记已读'})
