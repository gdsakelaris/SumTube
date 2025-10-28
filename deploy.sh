#!/bin/bash

# SumTube EC2 Deployment Script
# Run this script on your EC2 instance after uploading the project files

set -e

echo "Starting SumTube deployment..."

# Update system
echo "Updating system packages..."
sudo apt update && sudo apt upgrade -y

# Install dependencies
echo "Installing dependencies..."
sudo apt install python3.9 python3.9-venv python3-pip nginx git postgresql postgresql-contrib ffmpeg -y

# Set up project directory
echo "Setting up project directory..."
sudo mkdir -p /var/www/sumtube
sudo chown ubuntu:ubuntu /var/www/sumtube

# Copy project files (assuming they're in the current directory)
echo "Copying project files..."
cp -r ST394_2023/* /var/www/sumtube/

# Set up virtual environment
echo "Setting up virtual environment..."
cd /var/www/sumtube
python3.9 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install gunicorn

# Set up PostgreSQL database
echo "Setting up database..."
sudo -u postgres psql << EOF
CREATE DATABASE sumtube_db;
CREATE USER sumtube_user WITH PASSWORD 'sumtube_secure_password_2024';
GRANT ALL PRIVILEGES ON DATABASE sumtube_db TO sumtube_user;
\q
EOF

# Set up environment variables
echo "Setting up environment variables..."
sudo tee -a /etc/environment << EOF
DJANGO_SECRET_KEY=your-production-secret-key-change-this
OPENAI_API_KEY=your-openai-api-key-here
DB_NAME=sumtube_db
DB_USER=sumtube_user
DB_PASSWORD=sumtube_secure_password_2024
DB_HOST=localhost
DB_PORT=5432
DJANGO_SETTINGS_MODULE=SumTube.settings_production
EOF

# Run Django setup
echo "Running Django setup..."
python manage.py migrate --settings=SumTube.settings_production
python manage.py collectstatic --settings=SumTube.settings_production --noinput

# Set up Gunicorn service
echo "Setting up Gunicorn service..."
sudo cp sumtube.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl start sumtube
sudo systemctl enable sumtube

# Set up Nginx
echo "Setting up Nginx..."
sudo cp nginx.conf /etc/nginx/sites-available/sumtube
sudo ln -sf /etc/nginx/sites-available/sumtube /etc/nginx/sites-enabled
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl restart nginx

# Set proper permissions
echo "Setting permissions..."
sudo chown -R ubuntu:www-data /var/www/sumtube
sudo chmod -R 755 /var/www/sumtube

# Create log directory
sudo mkdir -p /var/log/sumtube
sudo chown ubuntu:ubuntu /var/log/sumtube

echo "Deployment complete!"
echo "Next steps:"
echo "1. Update environment variables in /etc/environment with your actual values"
echo "2. Create a superuser: python manage.py createsuperuser --settings=SumTube.settings_production"
echo "3. Test the application at http://your-ec2-ip"
echo "4. Set up SSL certificate with: sudo certbot --nginx -d your-domain.com"
