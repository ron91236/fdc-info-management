"""过期检查 + 通知 + 邮件发送工具"""
import os
import smtplib
from datetime import datetime, date, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import current_app


def create_notification(user_id, title, content, type='expiry', related_type=None, related_id=None):
    """创建站内通知（避免同日重复通知）"""
    from app.models import db
    from app.models.notification import Notification

    # 避免同一天对同一用户发送相同关联的重复通知
    today_start = datetime.combine(date.today(), datetime.min.time())
    existing = Notification.query.filter(
        Notification.user_id == user_id,
        Notification.related_type == related_type,
        Notification.related_id == related_id,
        Notification.created_at >= today_start
    ).first()
    if existing:
        return

    notification = Notification(
        user_id=user_id,
        title=title,
        content=content,
        type=type,
        related_type=related_type,
        related_id=related_id
    )
    db.session.add(notification)
    db.session.commit()


def send_email(to_email, subject, body):
    """发送邮件通知"""
    mail_server = os.environ.get('MAIL_SERVER', '')
    mail_port = int(os.environ.get('MAIL_PORT', '465'))
    mail_username = os.environ.get('MAIL_USERNAME', '')
    mail_password = os.environ.get('MAIL_PASSWORD', '')
    mail_from = os.environ.get('MAIL_FROM', mail_username)

    if not all([mail_server, mail_username, mail_password]):
        print('[邮件] 邮件服务未配置，跳过发送')
        return False

    try:
        msg = MIMEMultipart()
        msg['From'] = mail_from
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'html', 'utf-8'))

        if mail_port == 465:
            server = smtplib.SMTP_SSL(mail_server, mail_port)
        else:
            server = smtplib.SMTP(mail_server, mail_port)
            server.starttls()

        server.login(mail_username, mail_password)
        server.sendmail(mail_from, [to_email], msg.as_string())
        server.quit()
        print(f'[邮件] 已发送至 {to_email}: {subject}')
        return True
    except Exception as e:
        print(f'[邮件] 发送失败: {e}')
        return False


def check_expiry():
    """检查所有临近过期的信息并生成通知
    
    检查项：
    1. 合格证 expiry_date
    2. 企业自定义字段中标记为 is_expiry_field 的日期字段
    3. 企业证件 expiry_date
    4. 农事记录休药期 withdrawal_end
    """
    from app.models import db
    from app.models.user import User
    from app.models.certificate import Certificate
    from app.models.enterprise import Enterprise
    from app.models.field_template import FieldTemplate
    from app.models.field_value import FieldValue
    from app.models.enterprise_cert import EnterpriseCert
    from app.models.farm import FarmRecord

    warn_days_str = os.environ.get('EXPIRY_WARN_DAYS', '30,15,7')
    warn_days = [int(d.strip()) for d in warn_days_str.split(',')]
    today = date.today()

    # 获取所有管理员用户
    admins = User.query.filter_by(role='admin').all()

    # ===== 1. 检查合格证过期 =====
    for days in warn_days:
        target_date = today + timedelta(days=days)
        certs = Certificate.query.filter(
            Certificate.expiry_date == target_date,
            Certificate.status == 'approved'
        ).all()

        for cert in certs:
            title = f'合格证即将过期（{days}天后）'
            content = f'合格证 [{cert.cert_no}]（产品：{cert.product_name}）将于 {cert.expiry_date.strftime("%Y-%m-%d")} 过期，请及时处理。'

            # 通知管理员
            for admin in admins:
                create_notification(admin.id, title, content, 'expiry', 'certificate', cert.id)

            # 通知供应商
            supplier_users = User.query.filter_by(enterprise_id=cert.enterprise_id, role='supplier').all()
            for supplier in supplier_users:
                create_notification(supplier.id, title, content, 'expiry', 'certificate', cert.id)
                # 发送邮件（如果用户有邮箱信息，这里简化处理）
                # 实际部署时可以在 User 模型中添加 email 字段

    # ===== 2. 检查企业自定义过期字段 =====
    expiry_templates = FieldTemplate.query.filter_by(is_expiry_field=True, field_type='date').all()

    for template in expiry_templates:
        for days in warn_days:
            target_date = today + timedelta(days=days)
            target_str = target_date.strftime('%Y-%m-%d')

            # 查找值等于目标日期的字段值
            field_values = FieldValue.query.filter_by(field_template_id=template.id).all()
            for fv in field_values:
                if fv.value == target_str:
                    enterprise = Enterprise.query.get(fv.enterprise_id)
                    if not enterprise:
                        continue

                    title = f'{template.field_name}即将到期（{days}天后）'
                    content = f'企业 [{enterprise.name}] 的 {template.field_name} 将于 {target_str} 到期，请及时处理。'

                    # 通知管理员
                    for admin in admins:
                        create_notification(admin.id, title, content, 'expiry', 'enterprise', enterprise.id)

                    # 通知供应商
                    supplier_users = User.query.filter_by(enterprise_id=enterprise.id, role='supplier').all()
                    for supplier in supplier_users:
                        create_notification(supplier.id, title, content, 'expiry', 'enterprise', enterprise.id)

    # ===== 3. 检查企业证件过期 =====
    for days in warn_days:
        target_date = today + timedelta(days=days)
        ecerts = EnterpriseCert.query.filter(
            EnterpriseCert.expiry_date == target_date,
            EnterpriseCert.status == 'approved'
        ).all()
        for ec in ecerts:
            enterprise = Enterprise.query.get(ec.enterprise_id)
            cert_type_name = ec.cert_type.type_name if ec.cert_type else '证件'
            title = f'企业证件即将过期（{days}天后）'
            content = f'企业 [{enterprise.name if enterprise else "-"}] 的 {cert_type_name}（{ec.cert_no or ""}）将于 {ec.expiry_date.strftime("%Y-%m-%d")} 过期。'
            for admin in admins:
                create_notification(admin.id, title, content, 'expiry', 'enterprise_cert', ec.id)
            supplier_users = User.query.filter_by(enterprise_id=ec.enterprise_id, role='supplier').all()
            for supplier in supplier_users:
                create_notification(supplier.id, title, content, 'expiry', 'enterprise_cert', ec.id)

    # ===== 4. 检查休药期即将到期 =====
    for days in [7, 3, 1]:
        target_date = today + timedelta(days=days)
        records = FarmRecord.query.filter(
            FarmRecord.withdrawal_end.isnot(None),
            FarmRecord.record_type == 'input'
        ).all()
        for rec in records:
            we = rec.withdrawal_end
            if hasattr(we, 'date'):
                we = we.date()
            if we == target_date:
                farm = rec.farm
                enterprise = farm.enterprise if farm else None
                title = f'休药期即将到期（{days}天后）'
                content = f'基地 [{farm.name if farm else "-"}] 的投入品 [{rec.input_name or rec.title}] 休药期将于 {we.strftime("%Y-%m-%d")} 到期。'
                for admin in admins:
                    create_notification(admin.id, title, content, 'expiry', 'farm_record', rec.id)
                if enterprise:
                    supplier_users = User.query.filter_by(enterprise_id=enterprise.id, role='supplier').all()
                    for supplier in supplier_users:
                        create_notification(supplier.id, title, content, 'expiry', 'farm_record', rec.id)

    print(f'[过期检查] 完成，日期: {today}')


def run_check():
    """独立运行入口（供 cron 调用）"""
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
    from app import create_app

    app = create_app()
    with app.app_context():
        check_expiry()
        print('[过期检查] 任务完成')


if __name__ == '__main__':
    run_check()
