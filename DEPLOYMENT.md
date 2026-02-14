# OpenClaw + 禅道集成系统 - 部署文档

本文档详细说明如何将OpenClaw + 禅道集成系统部署到生产服务器。

## 目录

- [1. 部署前准备](#1-部署前准备)
- [2. 禅道服务器部署](#2-禅道服务器部署)
- [3. 应用部署](#3-应用部署)
- [4. Docker部署](#4-docker部署)
- [5. 手动部署](#5-手动部署)
- [6. 生产环境配置](#6-生产环境配置)
- [7. 验证测试](#7-验证测试)
- [8. 故障排除](#8-故障排除)
- [9. 运维监控](#9-运维监控)

---

## 1. 部署前准备

### 1.1 服务器要求

**最低配置（测试环境）**
- CPU: 2核
- 内存: 4GB
- 磁盘: 20GB
- 系统: Ubuntu 20.04+ / CentOS 7+ / Debian 10+

**推荐配置（生产环境）**
- CPU: 4核+
- 内存: 8GB+
- 磁盘: 50GB+ SSD
- 系统: Ubuntu 22.04 LTS / CentOS 8+

### 1.2 软件依赖

| 软件 | 版本要求 | 用途 |
|------|----------|------|
| Docker | 20.10+ | 容器运行时 |
| Docker Compose | 2.0+ | 服务编排 |
| Python | 3.10+ | 应用运行（手动部署） |
| Redis | 7.0+ | 消息队列（可使用Docker） |

### 1.3 网络端口

| 端口 | 服务 | 说明 |
|------|------|------|
| 8000 | FastAPI | 主API服务 |
| 6379 | Redis | Celery消息队列 |
| 443 | HTTPS | 生产环境HTTPS访问 |

### 1.4 检查环境

```bash
# 检查Docker
docker --version
docker-compose --version

# 检查Python（手动部署需要）
python3 --version

# 检查端口占用
sudo netstat -tlnp | grep -E '8000|6379'
```

---

## 2. 禅道服务器部署

### 2.1 禅道版本要求

**重要**: 禅道版本必须 >= 16.5 才支持RESTful API v1

### 2.2 Docker部署禅道（推荐）

```bash
# 拉取禅道镜像
docker pull easysoft/zentao:latest

# 创建数据目录
mkdir -p /data/zentao/{data,mysql}

# 启动禅道容器
docker run -d \
  --name zentao \
  -p 80:80 \
  -p 3306:3306 \
  -v /data/zentao/data:/data \
  -v /data/zentao/mysql:/var/lib/mysql \
  -e MYSQL_ROOT_PASSWORD=your_mysql_password \
  easysoft/zentao:latest

# 等待启动（约2-3分钟）
docker logs -f zentao
```

访问禅道: `http://your-server-ip`

### 2.3 获取禅道API访问权限

1. 登录禅道后台
2. 进入 **后台** → **人员** → **权限**
3. 为用于API访问的账号分配相应权限
4. 确认账号可以访问目标产品/项目

### 2.4 验证禅道API

```bash
# 测试获取Token
curl -X POST "http://your-zentao-server/api.php/v1/tokens" \
  -H "Content-Type: application/json" \
  -d '{"account": "your_account", "password": "your_password"}'

# 预期返回: {"token": "xxxxx..."}
```

---

## 3. 应用部署

### 3.1 获取代码

```bash
# 克隆或复制项目文件到服务器
cd /service
mkdir -p openclaw-zentao
cd openclaw-zentao

# 如果使用git
git clone <your-repo-url> .

# 或者直接复制文件上传
scp -r ./openclaw-zentao user@server:/service/
```

### 3.2 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑配置文件
nano .env
```

编辑 `.env` 文件内容：

```bash
# ===== 禅道服务器配置 =====
ZENTAO_ACCOUNT=your_zentao_account
ZENTAO_PASSWORD=your_zentao_password
ZENTAO_SERVER_URL=http://your-zentao-server.com

# ===== Redis配置 =====
REDIS_URL=redis://localhost:6379/0

# ===== API服务配置 =====
API_HOST=0.0.0.0
API_PORT=8000

# ===== 日志配置 =====
LOG_LEVEL=INFO
```

### 3.3 配置文件说明

编辑 `config/settings.yaml`:

```yaml
# 生产环境建议修改以下配置
zentao:
  server_url: "=http://127.0.0.1:8080/"  # 生产环境使用HTTPS
  timeout: 30
  retry:
    max_attempts: 3
    backoff_factor: 0.5

api:
  host: "0.0.0.0"
  port: 8000
  workers: 4  # 根据CPU核心数调整

celery:
  worker_concurrency: 4  # 并发worker数

logging:
  level: "INFO"  # 生产环境使用INFO或WARNING
```

---

## 4. Docker部署

### 4.1 一键启动（推荐）

```bash
# 进入项目目录
cd /opt/openclaw-zentao

# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f api
docker-compose logs -f worker
```

### 4.2 Docker部署架构

```
┌─────────────────────────────────────────┐
│         Docker Network (zentao-net)      │
├─────────────────────────────────────────┤
│                                          │
│  ┌──────────┐      ┌──────────┐         │
│  │   API    │──────│  Redis   │         │
│  │ :8000    │      │  :6379   │         │
│  └──────────┘      └──────────┘         │
│         │                                   │
│  ┌──────────┐                              │
│  │  Worker  │                              │
│  │  Celery  │                              │
│  └──────────┘                              │
│                                          │
└─────────────────────────────────────────┘
```

### 4.3 构建自定义镜像

```bash
# 修改Dockerfile后重新构建
docker-compose build

# 仅构建特定服务
docker-compose build api
docker-compose build worker
```

### 4.4 服务管理命令

```bash
# 启动服务
docker-compose up -d

# 停止服务
docker-compose stop

# 重启服务
docker-compose restart

# 停止并删除容器
docker-compose down

# 停止并删除容器及数据卷
docker-compose down -v

# 查看资源使用
docker stats
```

---

## 5. 手动部署

### 5.1 安装Python依赖

```bash
# 更新系统包
sudo apt update && sudo apt upgrade -y

# 安装Python 3.10+
sudo apt install -y python3.10 python3.10-venv python3-pip

# 创建虚拟环境
python3.10 -m venv venv
source venv/bin/activate

# 安装依赖
pip install --upgrade pip
pip install -r requirements.txt
```

### 5.2 启动Redis

```bash
# 使用Docker启动Redis
docker run -d \
  --name zentao_redis \
  -p 6379:6379 \
  -v redis_data:/data \
  redis:7-alpine

# 或使用系统Redis
sudo apt install -y redis-server
sudo systemctl start redis
sudo systemctl enable redis
```

### 5.3 启动Celery Worker

```bash
# 激活虚拟环境
source /service/openclaw-zentao/venv/bin/activate

# 启动Celery Worker
celery -A src.tasks.celery_app worker \
  --loglevel=info \
  --concurrency=4 \
  --logfile=logs/worker.log

# 使用systemd管理（生产环境推荐）
sudo nano /etc/systemd/system/zentao-worker.service
```

创建 `zentao-worker.service`:

```ini
[Unit]
Description=Zentao Integration Celery Worker
After=network.target redis.service

[Service]
Type=simple
User=www-data
WorkingDirectory=/service/openclaw-zentao
Environment="PATH=/service/openclaw-zentao/venv/bin"
ExecStart=/service/openclaw-zentao/venv/bin/celery -A src.tasks.celery_app worker --loglevel=info
Restart=always

[Install]
WantedBy=multi-user.target
```

启动服务:

```bash
sudo systemctl daemon-reload
sudo systemctl start zentao-worker
sudo systemctl enable zentao-worker
sudo systemctl status zentao-worker
```

### 5.4 启动API服务

```bash
# 激活虚拟环境
source /service/openclaw-zentao/venv/bin/activate

# 开发模式启动
python src/main.py

# 生产模式启动（使用gunicorn）
pip install gunicorn uvicorn[standard]

gunicorn src.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --access-logfile logs/access.log \
  --error-logfile logs/error.log
```

使用systemd管理API服务:

```bash
sudo nano /etc/systemd/system/zentao-api.service
```

创建 `zentao-api.service`:

```ini
[Unit]
Description=Zentao Integration API
After=network.target redis.service

[Service]
Type=simple
User=www-data
WorkingDirectory=/service/openclaw-zentao
Environment="PATH=/service/openclaw-zentao/venv/bin"
ExecStart=/service/openclaw-zentao/venv/bin/gunicorn src.main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
Restart=always

[Install]
WantedBy=multi-user.target
```

启动服务:

```bash
sudo systemctl daemon-reload
sudo systemctl start zentao-api
sudo systemctl enable zentao-api
sudo systemctl status zentao-api
```

---

## 6. 生产环境配置

### 6.1 Nginx反向代理

安装Nginx:

```bash
sudo apt install -y nginx
```

创建配置文件:

```bash
sudo nano /etc/nginx/sites-available/zentao-integration
```

Nginx配置:

```nginx
upstream zentao_api {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name your-domain.com;

    # 重定向到HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com;

    # SSL证书配置
    ssl_certificate /etc/ssl/certs/your-domain.crt;
    ssl_certificate_key /etc/ssl/private/your-domain.key;

    # SSL优化
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;

    # 日志
    access_log /var/log/nginx/zentao-integration-access.log;
    error_log /var/log/nginx/zentao-integration-error.log;

    # 超时设置
    proxy_connect_timeout 300;
    proxy_send_timeout 300;
    proxy_read_timeout 300;

    location / {
        proxy_pass http://zentao_api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # WebSocket支持（如果需要）
    location /ws {
        proxy_pass http://zentao_api;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

启用配置:

```bash
sudo ln -s /etc/nginx/sites-available/zentao-integration /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 6.2 SSL证书配置（Let's Encrypt）

```bash
# 安装certbot
sudo apt install -y certbot python3-certbot-nginx

# 自动配置SSL
sudo certbot --nginx -d your-domain.com

# 自动续期
sudo certbot renew --dry-run
```

### 6.3 防火墙配置

```bash
# Ubuntu UFW
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS
sudo ufw enable

# CentOS firewalld
sudo firewall-cmd --permanent --add-service=ssh
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --reload
```

### 6.4 日志管理

配置日志轮转:

```bash
sudo nano /etc/logrotate.d/zentao-integration
```

```
/opt/openclaw-zentao/logs/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 0640 www-data www-data
    sharedscripts
    postrotate
        docker-compose restart api > /dev/null 2>&1 || true
    endscript
}
```

### 6.5 监控配置

创建健康检查脚本:

```bash
nano /opt/healthcheck.sh
```

```bash
#!/bin/bash
# 健康检查脚本

API_URL="http://localhost:8000/health"
RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" $API_URL)

if [ $RESPONSE -eq 200 ]; then
    echo "OK - API is healthy"
    exit 0
else
    echo "CRITICAL - API is not responding (HTTP $RESPONSE)"
    # 可选：发送告警通知
    # curl -X POST "your-alert-webhook" -d "API is down!"
    exit 2
fi
```

设置定时任务:

```bash
crontab -e
```

```
# 每5分钟检查一次健康状态
*/5 * * * * /opt/healthcheck.sh >> /var/log/healthcheck.log 2>&1
```

---

## 7. 验证测试

### 7.1 健康检查

```bash
# API健康检查
curl http://localhost:8000/health

# 预期返回
# {
#   "status": "healthy",
#   "version": "1.0.0",
#   "agents_count": 6,
#   "zentao_connected": true
# }
```

### 7.2 API功能测试

```bash
# 1. 获取所有Agent
curl http://localhost:8000/api/v1/agents

# 2. 获取指定Agent信息
curl http://localhost:8000/api/v1/agents/product_manager

# 3. 测试Agent执行
curl -X POST http://localhost:8000/api/v1/agents/product_manager/execute \
  -H "Content-Type: application/json" \
  -d '{
    "action": "get_products",
    "params": {"page": 1, "limit": 10}
  }'
```

### 7.3 Celery Worker测试

```bash
# 检查Celery Worker状态
celery -A src.tasks.celery_app inspect active

# 测试异步任务
curl -X POST http://localhost:8000/api/v1/agents/execute-parallel \
  -H "Content-Type: application/json" \
  -d '{
    "tasks": [
      {
        "agents": ["product_manager"],
        "action": "get_products",
        "params": {"page": 1}
      }
    ]
  }'
```

### 7.4 性能测试

使用Apache Bench进行压力测试:

```bash
# 安装ab
sudo apt install -y apache2-utils

# 并发测试
ab -n 1000 -c 10 http://localhost:8000/health

# 结果分析
# - Requests per second: > 100 为正常
# - Failed requests: 0
```

---

## 8. 故障排除

### 8.1 常见问题

#### 问题1: 无法连接禅道服务器

**症状**: API返回禅道连接错误

**排查步骤**:
```bash
# 1. 检查网络连通性
ping your-zentao-server.com

# 2. 测试禅道API
curl -X POST "http://your-zentao-server/api.php/v1/tokens" \
  -H "Content-Type: application/json" \
  -d '{"account": "test", "password": "test"}'

# 3. 检查禅道版本（需要>=16.5）
curl http://your-zentao-server/api.php/v1/tokens
```

**解决方案**:
- 确认禅道版本 >= 16.5
- 检查账号密码是否正确
- 确认账号有API访问权限

#### 问题2: Celery Worker不处理任务

**症状**: 异步任务一直pending

**排查步骤**:
```bash
# 1. 检查Redis连接
redis-cli ping

# 2. 查看Worker日志
docker-compose logs worker

# 3. 检查队列
redis-cli
> keys celery*
```

**解决方案**:
```bash
# 重启Worker
docker-compose restart worker

# 清空积压任务
redis-cli
> FLUSHDB
```

#### 问题3: API服务响应慢

**症状**: API请求超时或响应时间长

**排查步骤**:
```bash
# 1. 检查服务器资源
htop

# 2. 检查API日志
docker-compose logs api --tail 100

# 3. 检查网络延迟
ping your-zentao-server.com
```

**解决方案**:
- 增加API workers数量
- 优化禅道服务器响应速度
- 检查网络带宽

### 8.2 日志查看

```bash
# Docker部署
docker-compose logs api --tail 100 -f
docker-compose logs worker --tail 100 -f

# 手动部署
tail -f logs/app.log
tail -f logs/worker.log

# 系统日志
journalctl -u zentao-api -f
journalctl -u zentao-worker -f
```

### 8.3 重启服务

```bash
# Docker部署
docker-compose restart api
docker-compose restart worker
docker-compose restart

# 手动部署
sudo systemctl restart zentao-api
sudo systemctl restart zentao-worker
```

---

## 9. 运维监控

### 9.1 监控指标

| 指标 | 正常值 | 告警阈值 |
|------|--------|----------|
| API响应时间 | < 500ms | > 2000ms |
| CPU使用率 | < 70% | > 90% |
| 内存使用率 | < 70% | > 85% |
| 磁盘使用率 | < 80% | > 90% |
| Celery队列长度 | < 100 | > 1000 |

### 9.2 监控脚本

创建监控脚本:

```bash
nano /opt/monitor.sh
```

```bash
#!/bin/bash
# 监控脚本

LOG_FILE="/var/log/monitor.log"
DATE=$(date '+%Y-%m-%d %H:%M:%S')

# CPU使用率
CPU=$(top -bn1 | grep "Cpu(s)" | awk '{print $2}' | cut -d'%' -f1)
if (( $(echo "$CPU > 90" | bc -l) )); then
    echo "[$DATE] WARNING: CPU usage is $CPU%" >> $LOG_FILE
fi

# 内存使用率
MEM=$(free | grep Mem | awk '{printf("%.2f", $3/$2 * 100.0)}')
if (( $(echo "$MEM > 85" | bc -l) )); then
    echo "[$DATE] WARNING: Memory usage is $MEM%" >> $LOG_FILE
fi

# 磁盘使用率
DISK=$(df -h / | awk 'NR==2 {print $5}' | cut -d'%' -f1)
if [ $DISK -gt 90 ]; then
    echo "[$DATE] WARNING: Disk usage is $DISK%" >> $LOG_FILE
fi

# API健康检查
curl -s http://localhost:8000/health > /dev/null
if [ $? -ne 0 ]; then
    echo "[$DATE] CRITICAL: API is not responding" >> $LOG_FILE
fi
```

设置定时监控:

```bash
chmod +x /opt/monitor.sh
crontab -e
*/10 * * * * /opt/monitor.sh
```

### 9.3 备份策略

```bash
# 备份脚本
nano /opt/backup.sh
```

```bash
#!/bin/bash
# 备份脚本

BACKUP_DIR="/backup/zentao-integration"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR

# 备份配置文件
tar -czf $BACKUP_DIR/config_$DATE.tar.gz config/ .env

# 备份日志（最近7天）
find logs/ -name "*.log" -mtime -7 -exec cp {} $BACKUP_DIR/ \;

# 删除30天前的备份
find $BACKUP_DIR/ -name "*.tar.gz" -mtime +30 -delete

echo "Backup completed: $DATE"
```

### 9.4 更新部署

```bash
# 1. 备份当前版本
sudo systemctl stop zentao-api zentao-worker
cp -r /opt/openclaw-zentao /opt/openclaw-zentao.backup

# 2. 更新代码
cd /opt/openclaw-zentao
git pull origin main

# 3. 更新依赖
source venv/bin/activate
pip install -r requirements.txt

# 4. 重启服务
sudo systemctl start zentao-api zentao-worker

# 5. 验证更新
curl http://localhost:8000/health
```

---

## 附录

### A. 端口映射表

| 内部端口 | 外部端口 | 服务 |
|----------|----------|------|
| 8000 | 8000 | FastAPI |
| 6379 | 6379 | Redis |

### B. 目录结构

```
/opt/openclaw-zentao/
├── config/           # 配置文件
├── src/              # 源代码
├── logs/             # 日志文件
├── venv/             # Python虚拟环境
├── .env              # 环境变量
└── docker-compose.yml
```

### C. 联系支持

如遇到部署问题，请检查：
1. 本文档的故障排除章节
2. 应用日志: `logs/app.log`
3. Docker日志: `docker-compose logs`
4. 系统日志: `journalctl`

---

**文档版本**: 1.0
**最后更新**: 2026-02-11
