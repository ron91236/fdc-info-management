"""数据库初始化脚本 - 创建表结构并初始化管理员账号"""
from app import create_app
from app.models import db
from app.models.user import User
from app.models.enterprise import Enterprise


def init_database():
    app = create_app()
    with app.app_context():
        # 创建所有表
        db.create_all()
        print('数据库表已创建')

        # 检查是否已有管理员账号
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(
                username='admin',
                role='admin'
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            print('管理员账号已创建: admin / admin123')
        else:
            print('管理员账号已存在')

        print('数据库初始化完成！')


if __name__ == '__main__':
    init_database()
