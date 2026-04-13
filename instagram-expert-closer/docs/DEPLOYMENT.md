# Deployment Guide

## Production Deployment

### 1. Server Setup
```bash
# Ubuntu 22.04
apt update && apt upgrade -y
apt install docker.io docker-compose nginx certbot python3-certbot-nginx -y