#!/bin/bash
# 过期检查定时任务脚本
# 使用方法: 通过 cron 每天执行
# 0 1 * * * /var/www/info-management/deploy/cron_expiry_check.sh

set -e

PROJECT_DIR="/var/www/info-management"
LOG_FILE="/var/log/info-management/cron_expiry.log"

# 确保日志目录存在
mkdir -p "$(dirname "$LOG_FILE")"

echo "[$(date '+%Y-%m-%d %H:%M:%S')] 开始过期检查..." >> "$LOG_FILE"

# 进入项目目录
cd "$PROJECT_DIR/backend"

# 激活虚拟环境（如果使用）
if [ -f "$PROJECT_DIR/backend/venv/bin/activate" ]; then
    source "$PROJECT_DIR/backend/venv/bin/activate"
fi

# 执行过期检查
python3 -c "from app.utils.notifier import run_check; run_check()" >> "$LOG_FILE" 2>&1

echo "[$(date '+%Y-%m-%d %H:%M:%S')] 过期检查完成" >> "$LOG_FILE"
