from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from app.models.user import User


def get_current_user():
    """获取当前登录用户"""
    user_id = get_jwt_identity()
    return User.query.get(user_id)


def admin_required(fn):
    """管理员权限装饰器"""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        user = get_current_user()
        if not user:
            return jsonify({'code': 401, 'msg': '用户不存在'}), 401
        if user.role != 'admin':
            return jsonify({'code': 403, 'msg': '需要管理员权限'}), 403
        return fn(*args, **kwargs)
    return wrapper


def supplier_required(fn):
    """供应商权限装饰器"""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        user = get_current_user()
        if not user:
            return jsonify({'code': 401, 'msg': '用户不存在'}), 401
        if user.role != 'supplier':
            return jsonify({'code': 403, 'msg': '需要供应商权限'}), 403
        return fn(*args, **kwargs)
    return wrapper


def login_required(fn):
    """登录认证装饰器（任意角色）"""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        user = get_current_user()
        if not user:
            return jsonify({'code': 401, 'msg': '用户不存在'}), 401
        return fn(*args, **kwargs)
    return wrapper
