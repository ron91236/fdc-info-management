from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token
from app.models import db
from app.models.user import User
from app.utils.auth import login_required, get_current_user

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['POST'])
def login():
    """用户登录"""
    data = request.get_json()
    if not data:
        return jsonify({'code': 400, 'msg': '请求数据不能为空'}), 400

    username = data.get('username', '').strip()
    password = data.get('password', '')

    if not username or not password:
        return jsonify({'code': 400, 'msg': '用户名和密码不能为空'}), 400

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({'code': 401, 'msg': '用户名或密码错误'}), 401

    token = create_access_token(identity=user.id)
    return jsonify({
        'code': 200,
        'msg': '登录成功',
        'data': {
            'token': token,
            'user': user.to_dict()
        }
    })


@auth_bp.route('/me', methods=['GET'])
@login_required
def get_me():
    """获取当前用户信息"""
    user = get_current_user()
    return jsonify({'code': 200, 'data': user.to_dict()})


@auth_bp.route('/change-password', methods=['POST'])
@login_required
def change_password():
    """修改密码"""
    data = request.get_json()
    old_password = data.get('old_password', '')
    new_password = data.get('new_password', '')

    user = get_current_user()
    if not user.check_password(old_password):
        return jsonify({'code': 400, 'msg': '原密码错误'}), 400

    user.set_password(new_password)
    db.session.commit()
    return jsonify({'code': 200, 'msg': '密码修改成功'})
