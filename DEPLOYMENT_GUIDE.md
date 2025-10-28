# SumTube EC2 Deployment Guide

## Prerequisites
- Amazon EC2 instance (Ubuntu 20.04+ recommended)
- Domain name (optional)
- SSH access to EC2 instance

## Step 1: EC2 Instance Setup

### Launch EC2 Instance
1. Launch Ubuntu 20.04 LTS instance
2. Configure security groups:
   - SSH (22) - Your IP
   - HTTP (80) - 0.0.0.0/0
   - HTTPS (443) - 0.0.0.0/0
3. Allocate Elastic IP (recommended)

### Connect and Update System
```bash
ssh -i your-key.pem ubuntu@your-ec2-ip
sudo apt update && sudo apt upgrade -y
```

## Step 2: Install Dependencies

### Install Python, Nginx, and System Packages
```bash
# Install Python 3.9+ and pip
sudo apt install python3.9 python3.9-venv python3-pip nginx git -y

# Install FFmpeg
sudo apt install ffmpeg -y

# Install PostgreSQL (optional, can use SQLite)
sudo apt install postgresql postgresql-contrib -y
```

## Step 3: Deploy Application

### Upload Project Files
```bash
# Create application directory
sudo mkdir -p /var/www/sumtube
sudo chown ubuntu:ubuntu /var/www/sumtube

# Upload your project files to /var/www/sumtube/
# You can use scp, rsync, or git clone
```

### Set Up Virtual Environment
```bash
cd /var/www/sumtube
python3.9 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Configure Django Settings
```bash
# Create production settings
cp SumTube/settings.py SumTube/settings_production.py
```

Edit `SumTube/settings_production.py`:
```python
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = False
ALLOWED_HOSTS = ['your-domain.com', 'your-ec2-ip']

# Database (PostgreSQL)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'sumtube_db',
        'USER': 'sumtube_user',
        'PASSWORD': 'your_secure_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}

# Static files
STATIC_URL = '/static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# Security settings
SECRET_KEY = 'your-production-secret-key'
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
```

### Set Up Database
```bash
# Create PostgreSQL database
sudo -u postgres psql
CREATE DATABASE sumtube_db;
CREATE USER sumtube_user WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE sumtube_db TO sumtube_user;
\q

# Run Django migrations
python manage.py migrate --settings=SumTube.settings_production
python manage.py collectstatic --settings=SumTube.settings_production
python manage.py createsuperuser --settings=SumTube.settings_production
```

## Step 4: Configure Gunicorn

### Install and Configure Gunicorn
```bash
pip install gunicorn

# Create Gunicorn service file
sudo nano /etc/systemd/system/sumtube.service
```

Add to `/etc/systemd/system/sumtube.service`:
```ini
[Unit]
Description=SumTube Django App
After=network.target

[Service]
User=ubuntu
Group=www-data
WorkingDirectory=/var/www/sumtube
Environment="PATH=/var/www/sumtube/venv/bin"
ExecStart=/var/www/sumtube/venv/bin/gunicorn --workers 3 --bind unix:/var/www/sumtube/sumtube.sock SumTube.wsgi:application
ExecReload=/bin/kill -s HUP $MAINPID
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

### Start Gunicorn Service
```bash
sudo systemctl daemon-reload
sudo systemctl start sumtube
sudo systemctl enable sumtube
```

## Step 5: Configure Nginx

### Create Nginx Configuration
```bash
sudo nano /etc/nginx/sites-available/sumtube
```

Add to `/etc/nginx/sites-available/sumtube`:
```nginx
server {
    listen 80;
    server_name your-domain.com your-ec2-ip;

    location = /favicon.ico { access_log off; log_not_found off; }
    
    location /static/ {
        root /var/www/sumtube;
    }
    
    location /media/ {
        root /var/www/sumtube;
    }

    location / {
        include proxy_params;
        proxy_pass http://unix:/var/www/sumtube/sumtube.sock;
    }
}
```

### Enable Site and Restart Nginx
```bash
sudo ln -s /etc/nginx/sites-available/sumtube /etc/nginx/sites-enabled
sudo nginx -t
sudo systemctl restart nginx
```

## Step 6: SSL Certificate (Optional but Recommended)

### Install Certbot
```bash
sudo apt install certbot python3-certbot-nginx -y
```

### Get SSL Certificate
```bash
sudo certbot --nginx -d your-domain.com
```

## Step 7: Environment Variables

### Set Up Environment Variables
```bash
sudo nano /etc/environment
```

Add:
```
OPENAI_API_KEY=your-openai-api-key
DJANGO_SETTINGS_MODULE=SumTube.settings_production
```

## Step 8: Final Steps

### Set Proper Permissions
```bash
sudo chown -R ubuntu:www-data /var/www/sumtube
sudo chmod -R 755 /var/www/sumtube
```

### Test Deployment
```bash
# Check services
sudo systemctl status sumtube
sudo systemctl status nginx

# Check logs
sudo journalctl -u sumtube -f
sudo tail -f /var/log/nginx/error.log
```

## Troubleshooting

### Common Issues
1. **Permission errors**: Check file ownership and permissions
2. **Database connection**: Verify PostgreSQL is running and credentials are correct
3. **Static files**: Run `collectstatic` and check Nginx static file serving
4. **Gunicorn errors**: Check logs with `sudo journalctl -u sumtube -f`

### Useful Commands
```bash
# Restart services
sudo systemctl restart sumtube
sudo systemctl restart nginx

# Check service status
sudo systemctl status sumtube
sudo systemctl status nginx

# View logs
sudo journalctl -u sumtube -f
sudo tail -f /var/log/nginx/error.log
```

## Security Considerations
- Use strong passwords for database and Django secret key
- Keep system updated: `sudo apt update && sudo apt upgrade`
- Configure firewall: `sudo ufw enable`
- Regular backups of database and media files
- Monitor logs for suspicious activity
