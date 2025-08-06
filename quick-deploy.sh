#!/bin/bash

# A股量化策略回测平台 - 一键部署脚本
# 适用于 Ubuntu 20.04+

set -e

echo "🚀 开始部署A股量化策略回测平台..."

# 检查系统
if [[ "$EUID" -ne 0 ]]; then
    echo "❌ 请使用root权限运行此脚本"
    exit 1
fi

# 更新系统
echo "📦 更新系统包..."
apt update -y
apt upgrade -y

# 安装依赖
echo "🔧 安装系统依赖..."
apt install -y python3 python3-pip nginx git curl ufw

# 配置防火墙
echo "🔒 配置防火墙..."
ufw allow 22
ufw allow 80
ufw allow 443
ufw --force enable

# 创建工作目录
cd /opt
if [ -d "StockTracker" ]; then
    echo "📁 更新现有项目..."
    cd StockTracker
    git pull
else
    echo "📁 克隆项目..."
    git clone https://github.com/your-username/StockTracker.git
    cd StockTracker
fi

# 安装Python依赖
echo "🐍 安装Python依赖..."
pip3 install -r requirements.txt
pip3 install gunicorn

# 创建systemd服务
echo "⚙️ 配置系统服务..."
cat > /etc/systemd/system/stocktracker.service << EOF
[Unit]
Description=Stock Tracker Flask App
After=network.target

[Service]
Type=notify
User=root
WorkingDirectory=/opt/StockTracker
Environment=PATH=/usr/local/bin:/usr/bin:/bin
Environment=FLASK_ENV=production
ExecStart=/usr/local/bin/gunicorn --workers 4 --bind 0.0.0.0:8000 --timeout 120 app:app
ExecReload=/bin/kill -s HUP \$MAINPID
KillMode=mixed
TimeoutStopSec=5
PrivateTmp=true
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# 启动服务
echo "🔄 启动应用服务..."
systemctl daemon-reload
systemctl enable stocktracker
systemctl start stocktracker

# 配置Nginx
echo "🌐 配置Nginx..."
cat > /etc/nginx/sites-available/stocktracker << EOF
server {
    listen 80 default_server;
    listen [::]:80 default_server;
    server_name _;

    # 安全配置
    server_tokens off;
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";

    # 静态文件缓存
    location /static {
        alias /opt/StockTracker/static;
        expires 30d;
        add_header Cache-Control "public, immutable";
        gzip on;
        gzip_types text/css application/javascript text/javascript;
    }

    # 应用代理
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        
        # 超时配置
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
        
        # 缓冲区配置
        proxy_buffering on;
        proxy_buffer_size 4k;
        proxy_buffers 8 4k;
    }

    # Gzip压缩
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_types text/plain text/css application/json application/javascript text/xml application/xml;
}
EOF

# 移除默认站点
rm -f /etc/nginx/sites-enabled/default

# 启用站点
ln -sf /etc/nginx/sites-available/stocktracker /etc/nginx/sites-enabled/

# 测试Nginx配置
nginx -t

# 启动Nginx
systemctl enable nginx
systemctl restart nginx

# 检查服务状态
echo "🔍 检查服务状态..."
sleep 5

if systemctl is-active --quiet stocktracker; then
    echo "✅ Flask应用运行正常"
else
    echo "❌ Flask应用启动失败"
    systemctl status stocktracker
fi

if systemctl is-active --quiet nginx; then
    echo "✅ Nginx运行正常"
else
    echo "❌ Nginx启动失败"
    systemctl status nginx
fi

# 获取服务器IP
SERVER_IP=$(curl -s ifconfig.me 2>/dev/null || curl -s ipinfo.io/ip 2>/dev/null || echo "无法获取IP")

echo ""
echo "🎉 部署完成！"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📍 访问地址: http://$SERVER_IP"
echo "🔧 管理命令:"
echo "   查看应用状态: systemctl status stocktracker"
echo "   查看应用日志: journalctl -u stocktracker -f"
echo "   重启应用: systemctl restart stocktracker"
echo "   查看Nginx状态: systemctl status nginx"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# 可选：安装SSL证书
read -p "是否安装SSL证书？需要域名 (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    read -p "请输入您的域名: " domain
    if [ ! -z "$domain" ]; then
        echo "🔐 安装SSL证书..."
        apt install -y certbot python3-certbot-nginx
        certbot --nginx -d $domain --non-interactive --agree-tos --email admin@$domain
        
        # 添加自动续期
        (crontab -l 2>/dev/null; echo "0 12 * * * /usr/bin/certbot renew --quiet") | crontab -
        
        echo "✅ SSL证书安装完成！"
        echo "🔗 HTTPS访问: https://$domain"
    fi
fi

echo ""
echo "🌟 恭喜！您的A股量化策略回测平台已成功部署！"
echo "💡 如需技术支持，请查看 DEPLOYMENT.md 文件"