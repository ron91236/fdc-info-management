"""数据库迁移脚本 v2 - 添加索票索证、供应商档案、农事记录增强"""
from sqlalchemy import text, inspect
from app import create_app
from app.models import db
from app.models.cert_category import CertCategory
from app.models.cert_type import CertType
from app.models.cert_submission import CertSubmission
from app.models.enterprise_cert import EnterpriseCert
from app.models.supplier_cert_requirement import SupplierCertRequirement


def add_column_if_not_exists(conn, table, column, col_type, default=None):
    """安全添加列（如果不存在）"""
    inspector = inspect(conn.engine)
    columns = [c['name'] for c in inspector.get_columns(table)]
    if column not in columns:
        sql = f"ALTER TABLE {table} ADD COLUMN {column} {col_type}"
        if default is not None:
            sql += f" DEFAULT {default}"
        conn.execute(text(sql))
        print(f'  + 添加列 {table}.{column}')
    else:
        print(f'  - 列已存在 {table}.{column}')


def seed_cert_categories():
    """填充证件类别预设数据"""
    if CertCategory.query.first():
        print('证件类别已存在，跳过种子数据')
        return

    categories = [
        # 食用农产品
        {'parent_code': 'agricultural', 'parent_label': '食用农产品', 'category_code': 'aquatic_vegetable', 'category_label': '水产/果蔬类', 'sort_order': 1},
        {'parent_code': 'agricultural', 'parent_label': '食用农产品', 'category_code': 'livestock', 'category_label': '畜禽肉类', 'sort_order': 2},
        {'parent_code': 'agricultural', 'parent_label': '食用农产品', 'category_code': 'dried', 'category_label': '干调类', 'sort_order': 3},
        # 预包装食品
        {'parent_code': 'prepackaged', 'parent_label': '预包装食品', 'category_code': 'production', 'category_label': '食品生产类', 'sort_order': 4},
        {'parent_code': 'prepackaged', 'parent_label': '预包装食品', 'category_code': 'operation', 'category_label': '食品经营类', 'sort_order': 5},
    ]

    for cat_data in categories:
        cat = CertCategory(**cat_data)
        db.session.add(cat)
    db.session.flush()
    print(f'已创建 {len(categories)} 个证件类别')

    return {cat.category_code: cat.id for cat in CertCategory.query.all()}


def seed_cert_types(category_id_map):
    """填充证件类型预设数据"""
    if CertType.query.first():
        print('证件类型已存在，跳过种子数据')
        return

    types = [
        # 水产/果蔬类
        {
            'category_code': 'aquatic_vegetable', 'type_code': 'pesticide_report', 'type_name': '农残/药残快速检测报告',
            'core_fields': [
                {"key": "name", "label": "名称", "type": "text", "required": True},
                {"key": "time", "label": "时间", "type": "date", "required": True},
                {"key": "result", "label": "结果", "type": "text", "required": True}
            ]
        },
        {
            'category_code': 'aquatic_vegetable', 'type_code': 'quality_commitment', 'type_name': '农产品质量达标承诺合格证',
            'core_fields': [
                {"key": "product_name", "label": "产品名称", "type": "text", "required": True},
                {"key": "weight", "label": "重量", "type": "text", "required": True},
                {"key": "issue_date", "label": "开具日期", "type": "date", "required": True}
            ]
        },
        # 畜禽肉类
        {
            'category_code': 'livestock', 'type_code': 'quarantine_cert', 'type_name': '动物检疫合格证',
            'core_fields': [
                {"key": "owner", "label": "货主", "type": "text", "required": True},
                {"key": "product_name", "label": "产品名称", "type": "text", "required": True},
                {"key": "quantity", "label": "数量", "type": "text", "required": True},
                {"key": "issue_time", "label": "开具时间", "type": "date", "required": True},
                {"key": "valid_until", "label": "有效期", "type": "date", "required": False}
            ]
        },
        {
            'category_code': 'livestock', 'type_code': 'meat_quality_cert', 'type_name': '肉品品质合格证',
            'core_fields': [
                {"key": "producer", "label": "生产单位", "type": "text", "required": True},
                {"key": "product_name", "label": "产品名称", "type": "text", "required": True},
                {"key": "weight", "label": "重量", "type": "text", "required": True},
                {"key": "production_date", "label": "生产日期", "type": "date", "required": True}
            ]
        },
        # 食品生产类
        {
            'category_code': 'production', 'type_code': 'factory_inspection', 'type_name': '出厂检验报告',
            'core_fields': [
                {"key": "enterprise_name", "label": "企业名称", "type": "text", "required": True},
                {"key": "sample_name", "label": "样品名称", "type": "text", "required": True},
                {"key": "inspection_org", "label": "检验机构", "type": "text", "required": True},
                {"key": "report_date", "label": "报告日期", "type": "date", "required": True}
            ]
        },
        # 企业档案类证件类型
        {
            'category_code': 'aquatic_vegetable', 'type_code': 'business_license', 'type_name': '营业执照',
            'core_fields': [
                {"key": "company_name", "label": "企业名称", "type": "text", "required": True},
                {"key": "address", "label": "地址", "type": "text", "required": True},
                {"key": "establish_date", "label": "成立时间", "type": "date", "required": True},
                {"key": "valid_until", "label": "营业期限", "type": "date", "required": False},
                {"key": "credit_code", "label": "统一社会信用代码", "type": "text", "required": True}
            ]
        },
        {
            'category_code': 'livestock', 'type_code': 'animal_epidemic_cert', 'type_name': '动物防疫条件合格证',
            'core_fields': [
                {"key": "company_name", "label": "企业名称", "type": "text", "required": True},
                {"key": "address", "label": "单位地址", "type": "text", "required": True},
                {"key": "site_type", "label": "场所类型", "type": "text", "required": True},
                {"key": "business_scope", "label": "经营范围", "type": "text", "required": True},
                {"key": "cert_code", "label": "代码编号", "type": "text", "required": True}
            ]
        },
        {
            'category_code': 'livestock', 'type_code': 'slaughter_cert', 'type_name': '生猪定点屠宰证',
            'core_fields': [
                {"key": "company_name", "label": "企业名称", "type": "text", "required": True},
                {"key": "address", "label": "地址", "type": "text", "required": True},
                {"key": "slaughter_code", "label": "定点屠宰代码", "type": "text", "required": True}
            ]
        },
        {
            'category_code': 'livestock', 'type_code': 'supplier_id_card', 'type_name': '供货人身份证',
            'core_fields': [
                {"key": "name", "label": "姓名", "type": "text", "required": True},
                {"key": "address", "label": "住址", "type": "text", "required": True},
                {"key": "valid_from", "label": "身份证有效期起", "type": "date", "required": True},
                {"key": "valid_until", "label": "身份证有效期止", "type": "date", "required": False}
            ]
        },
        {
            'category_code': 'production', 'type_code': 'food_production_license', 'type_name': '食品生产许可证',
            'core_fields': [
                {"key": "company_name", "label": "企业名称", "type": "text", "required": True},
                {"key": "address", "label": "地址", "type": "text", "required": True},
                {"key": "license_no", "label": "生产许可证号", "type": "text", "required": True},
                {"key": "food_category", "label": "食品类别", "type": "text", "required": True},
                {"key": "valid_until", "label": "有效期", "type": "date", "required": True}
            ]
        },
        {
            'category_code': 'production', 'type_code': 'third_party_inspection', 'type_name': '第三方型式检验报告',
            'core_fields': [
                {"key": "company_name", "label": "企业名称", "type": "text", "required": True},
                {"key": "sample_name", "label": "样品名称", "type": "text", "required": True},
                {"key": "inspection_org", "label": "检验机构", "type": "text", "required": True},
                {"key": "report_date", "label": "报告日期", "type": "date", "required": True}
            ]
        },
        {
            'category_code': 'operation', 'type_code': 'food_operation_license', 'type_name': '食品经营许可证',
            'core_fields': [
                {"key": "company_name", "label": "企业名称", "type": "text", "required": True},
                {"key": "business_place", "label": "经营场所", "type": "text", "required": True},
                {"key": "business_items", "label": "经营项目", "type": "text", "required": True},
                {"key": "valid_until", "label": "有效期", "type": "date", "required": True}
            ]
        },
        {
            'category_code': 'operation', 'type_code': 'prepackaged_filing', 'type_name': '仅销售预包装食品经营者备案表',
            'core_fields': [
                {"key": "company_name", "label": "企业名称", "type": "text", "required": True},
                {"key": "business_place", "label": "经营场所", "type": "text", "required": True},
                {"key": "business_types", "label": "经营种类", "type": "text", "required": True}
            ]
        },
    ]

    if not category_id_map:
        category_id_map = {cat.category_code: cat.id for cat in CertCategory.query.all()}

    for t_data in types:
        cat_id = category_id_map.get(t_data['category_code'])
        if not cat_id:
            print(f'  警告: 未找到类别 {t_data["category_code"]}，跳过 {t_data["type_name"]}')
            continue
        cert_type = CertType(
            category_id=cat_id,
            type_code=t_data['type_code'],
            type_name=t_data['type_name'],
            is_system_preset=True,
            sort_order=0
        )
        cert_type.set_core_fields(t_data['core_fields'])
        db.session.add(cert_type)

    db.session.flush()
    print(f'已创建 {len(types)} 个证件类型')


def seed_supplier_cert_requirements():
    """填充供应商证件需求配置"""
    if SupplierCertRequirement.query.first():
        print('供应商证件需求已存在，跳过种子数据')
        return

    cert_type_map = {ct.type_code: ct.id for ct in CertType.query.all()}

    requirements = [
        # 食用农产品 - 畜禽肉类
        {'supplier_category': 'agricultural', 'supplier_subcategory': 'livestock', 'cert_type_code': 'business_license'},
        {'supplier_category': 'agricultural', 'supplier_subcategory': 'livestock', 'cert_type_code': 'animal_epidemic_cert'},
        {'supplier_category': 'agricultural', 'supplier_subcategory': 'livestock', 'cert_type_code': 'slaughter_cert'},
        # 食用农产品 - 水产/果蔬类
        {'supplier_category': 'agricultural', 'supplier_subcategory': 'aquatic_vegetable', 'cert_type_code': 'business_license'},
        # 食用农产品 - 干调类
        {'supplier_category': 'agricultural', 'supplier_subcategory': 'dried', 'cert_type_code': 'business_license'},
        # 预包装食品 - 食品生产类
        {'supplier_category': 'prepackaged', 'supplier_subcategory': 'production', 'cert_type_code': 'business_license'},
        {'supplier_category': 'prepackaged', 'supplier_subcategory': 'production', 'cert_type_code': 'food_production_license'},
        {'supplier_category': 'prepackaged', 'supplier_subcategory': 'production', 'cert_type_code': 'third_party_inspection'},
        # 预包装食品 - 食品经营类
        {'supplier_category': 'prepackaged', 'supplier_subcategory': 'operation', 'cert_type_code': 'business_license'},
        {'supplier_category': 'prepackaged', 'supplier_subcategory': 'operation', 'cert_type_code': 'food_operation_license'},
        {'supplier_category': 'prepackaged', 'supplier_subcategory': 'operation', 'cert_type_code': 'third_party_inspection'},
    ]

    for r_data in requirements:
        cert_type_id = cert_type_map.get(r_data['cert_type_code'])
        if not cert_type_id:
            print(f'  警告: 未找到证件类型 {r_data["cert_type_code"]}，跳过')
            continue
        req = SupplierCertRequirement(
            supplier_category=r_data['supplier_category'],
            supplier_subcategory=r_data['supplier_subcategory'],
            cert_type_id=cert_type_id,
            is_required=True
        )
        db.session.add(req)

    db.session.flush()
    print(f'已创建 {len(requirements)} 条供应商证件需求配置')


def migrate_v2():
    app = create_app()
    with app.app_context():
        print('=== 开始数据库迁移 v2 ===\n')

        # Step 1: 创建新表
        print('Step 1: 创建新表...')
        db.create_all()
        print('新表创建完成\n')

        # Step 2: ALTER TABLE 添加新列到现有表
        print('Step 2: 添加新列到现有表...')
        with db.engine.connect() as conn:
            # enterprises 表
            add_column_if_not_exists(conn, 'enterprises', 'type', "VARCHAR(30) DEFAULT 'planting'")
            add_column_if_not_exists(conn, 'enterprises', 'supplier_category', 'VARCHAR(50)')
            add_column_if_not_exists(conn, 'enterprises', 'supplier_subcategory', 'VARCHAR(50)')
            add_column_if_not_exists(conn, 'enterprises', 'archive_status', "VARCHAR(20) DEFAULT 'incomplete'")

            # certificates 表
            add_column_if_not_exists(conn, 'certificates', 'cert_type_id', 'INTEGER')
            add_column_if_not_exists(conn, 'certificates', 'submission_id', 'INTEGER')
            add_column_if_not_exists(conn, 'certificates', 'core_field_values', 'TEXT')
            add_column_if_not_exists(conn, 'certificates', 'cert_image', 'VARCHAR(500)')

            # farm_records 表
            add_column_if_not_exists(conn, 'farm_records', 'record_type', "VARCHAR(30) DEFAULT 'general'")
            add_column_if_not_exists(conn, 'farm_records', 'input_name', 'VARCHAR(200)')
            add_column_if_not_exists(conn, 'farm_records', 'input_type', 'VARCHAR(30)')
            add_column_if_not_exists(conn, 'farm_records', 'usage_amount', 'VARCHAR(100)')
            add_column_if_not_exists(conn, 'farm_records', 'usage_time', 'DATETIME')
            add_column_if_not_exists(conn, 'farm_records', 'withdrawal_days', 'INTEGER')
            add_column_if_not_exists(conn, 'farm_records', 'withdrawal_end', 'DATE')
            add_column_if_not_exists(conn, 'farm_records', 'label_images', 'TEXT')

            conn.commit()
        print('列添加完成\n')

        # Step 3: 填充预设数据
        print('Step 3: 填充预设数据...')
        category_id_map = seed_cert_categories()
        seed_cert_types(category_id_map)
        seed_supplier_cert_requirements()
        db.session.commit()
        print('预设数据填充完成\n')

        print('=== 数据库迁移 v2 完成！ ===')


if __name__ == '__main__':
    migrate_v2()
