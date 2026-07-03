#!/bin/bash
# 信息管理系统 - 阿里云部署脚本
# 使用方法: bash deploy.sh

set -e

echo "=== 信息管理系统部署 ==="

# 创建日志目录
mkdir -p /var/log/info-management

# 1. 安装后端依赖
echo "[1/5] 安装后端依赖..."
cd /var/www/info-management/backend
pip3 install -r requirements.txt

# 2. 初始化数据库
echo "[2/5] 初始化数据库..."
python3 init_db.py

# 3. 构建前端
echo "[3/5] 构建前端..."
cd /var/www/info-management/frontend
npm install
npm run build

# 4. 启动后端服务（使用 gunicorn）
echo "[4/5] 启动后端服务..."
cd /var/www/info-management/backend

# 停止旧进程
pkill -f "gunicorn.*info_management" 2>/dev/null || true

# 启动 gunicorn
nohup gunicorn -w 4 -b 127.0.0.1:8000 \
    --access-logfile /var/log/info-management/access.log \
    --error-logfile /var/log/info-management/error.log \
    "app:create_app()" &

# 5. 注册定时任务（过期检查）
echo "[5/5] 注册过期检查定时任务..."
cd /var/www/info-management
chmod +x deploy/cron_expiry_check.sh

# 检查是否已存在 cron 任务，避免重复添加
CRON_CMD="/var/www/info-management/deploy/cron_expiry_check.sh"
if ! crontab -l 2>/dev/null | grep -q "$CRON_CMD"; then
    (crontab -l 2>/dev/null; echo "0 1 * * * $CRON_CMD") | crontab -
    echo "已添加过期检查 cron 任务（每天凌晨1点执行）"
else
    echo "过期检查 cron 任务已存在，跳过"
fi

echo ""
echo "部署完成！"
echo "后端: http://127.0.0.1:8000"
echo "前端: 通过 Nginx 访问"
echo ""
echo "=== 环境变量配置（请在运行前设置） ==="
echo "MAIL_SERVER     - SMTP服务器地址（如 smtp.qq.com）"
echo "MAIL_PORT       - SMTP端口（默认465 SSL）"
echo "MAIL_USERNAME   - 发件人账号"
echo "MAIL_PASSWORD   - SMTP授权码"
echo "MAIL_FROM       - 发件人显示名称"
echo "EXPIRY_WARN_DAYS - 过期提醒天数（默认 30,15,7）"
