import os
from flask import Flask, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from app.models import db
from app.config import Config


def create_app(config_class=Config):
    app = Flask(__name__, static_folder=None)
    app.config.from_object(config_class)

    # 初始化扩展
    db.init_app(app)
    CORS(app, supports_credentials=True)
    JWTManager(app)

    # 确保上传目录存在
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # 注册路由蓝图
    from app.routes.auth import auth_bp
    from app.routes.enterprise import enterprise_bp
    from app.routes.certificate import certificate_bp
    from app.routes.farm import farm_bp
    from app.routes.field_template import field_template_bp
    from app.routes.notification import notification_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.cert_category import cert_category_bp
    from app.routes.cert_submission import cert_submission_bp
    from app.routes.enterprise_cert import enterprise_cert_bp

    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(enterprise_bp, url_prefix='/api/enterprises')
    app.register_blueprint(certificate_bp, url_prefix='/api/certificates')
    app.register_blueprint(farm_bp, url_prefix='/api/farms')
    app.register_blueprint(field_template_bp, url_prefix='/api/field-templates')
    app.register_blueprint(notification_bp, url_prefix='/api/notifications')
    app.register_blueprint(dashboard_bp, url_prefix='/api/dashboard')
    app.register_blueprint(cert_category_bp, url_prefix='/api/cert-categories')
    app.register_blueprint(cert_submission_bp, url_prefix='/api/cert-submissions')
    app.register_blueprint(enterprise_cert_bp, url_prefix='/api')

    # 静态文件服务（上传的图片）
    @app.route('/uploads/<path:filename>')
    def serve_upload(filename):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

    # 数据库初始化
    with app.app_context():
        db.create_all()

    return app
