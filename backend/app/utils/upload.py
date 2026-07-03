import os
import uuid
from flask import current_app, jsonify
from werkzeug.utils import secure_filename


def allowed_file(filename):
    """检查文件扩展名是否允许"""
    allowed = current_app.config.get('ALLOWED_IMAGE_EXTENSIONS', {'png', 'jpg', 'jpeg', 'gif', 'webp'})
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed


def save_upload(file, subfolder='general'):
    """保存上传文件，返回相对路径"""
    if not file or file.filename == '':
        return None

    if not allowed_file(file.filename):
        return None

    upload_folder = os.path.join(current_app.config['UPLOAD_FOLDER'], subfolder)
    os.makedirs(upload_folder, exist_ok=True)

    ext = file.filename.rsplit('.', 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(upload_folder, filename)
    file.save(filepath)

    # 返回相对路径（用于 URL 访问）
    return f"/uploads/{subfolder}/{filename}"


def handle_upload_error(error):
    """处理文件上传错误"""
    if 'content_length' in str(error).lower():
        return jsonify({'code': 413, 'msg': '文件大小超过限制（最大16MB）'}), 413
    return jsonify({'code': 400, 'msg': str(error)}), 400
