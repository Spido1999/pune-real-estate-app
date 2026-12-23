# Deployment Guide - Pune Real Estate App

## Production Deployment Options

### Option 1: Self-Hosted (AWS EC2 / DigitalOcean)

#### Prerequisites
- Ubuntu 22.04+ server
- Docker & Docker Compose
- Domain name
- SSL certificate (Let's Encrypt)

#### Deployment Steps

```bash
# 1. SSH into your server
ssh root@your-server-ip

# 2. Install dependencies
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh
apt-get install docker-compose

# 3. Clone repository
git clone https://github.com/yourusername/pune-real-estate-app.git
cd pune-real-estate-app

# 4. Setup environment
cp apps/api/.env.example apps/api/.env
cp apps/web/.env.local.example apps/web/.env.local

# Edit env files with production values
nano apps/api/.env
nano apps/web/.env.local

# 5. Start services
docker-compose -f docker-compose.prod.yml up -d

# 6. Run migrations
docker-compose exec api npm run db:migrate

# 7. Setup Nginx reverse proxy
# See nginx.conf below
```

### Option 2: Vercel + Railway (Recommended for MVP)

#### Frontend on Vercel (Free tier)

```bash
# 1. Push to GitHub
git push origin main

# 2. Connect to Vercel
# - Visit https://vercel.com/import
# - Select your repository
# - Root Directory: apps/web
# - Environment Variables:
#   - NEXT_PUBLIC_API_URL: https://your-api-domain.com/api

# 3. Deploy
# - Vercel auto-deploys on push
```

#### Backend on Railway.app (Free tier)

```bash
# 1. Push to GitHub
git push origin main

# 2. Connect to Railway
# - Visit https://railway.app/dashboard
# - New Project → GitHub Repo
# - Select: pune-real-estate-app
# - Service: apps/api
# - Root Directory: apps/api

# 3. Add PostgreSQL
# - Add Service → PostgreSQL
# - Railway auto-generates DATABASE_URL

# 4. Environment Variables
#   - NODE_ENV: production
#   - REALE_IN_BASE_URL: https://reale.in/api/v1

# 5. Deploy
# - Railway auto-deploys on push
```

### Option 3: Docker Swarm Cluster

```bash
# 1. Initialize swarm
docker swarm init

# 2. Create overlay network
docker network create --driver overlay app-network

# 3. Deploy stack
docker stack deploy -c docker-compose.prod.yml punerealty

# 4. Scale services
docker service scale api=3 web=2

# 5. Monitor
docker service ls
docker service ps punerealty_api
```

## Production Docker Compose

```yaml
# docker-compose.prod.yml
version: "3.8"

services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
      POSTGRES_DB: ${DB_NAME}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    deploy:
      restart_policy:
        condition: on-failure
      resources:
        limits:
          cpus: "1"
          memory: 512M

  api:
    build:
      context: ./apps/api
      dockerfile: Dockerfile
    environment:
      NODE_ENV: production
      DATABASE_URL: postgresql://${DB_USER}:${DB_PASSWORD}@postgres:5432/${DB_NAME}
      REALE_IN_BASE_URL: https://reale.in/api/v1
    depends_on:
      - postgres
    deploy:
      replicas: 2
      restart_policy:
        condition: on-failure
        delay: 5s
        max_attempts: 3
      resources:
        limits:
          cpus: "0.5"
          memory: 512M
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:3001/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  web:
    build:
      context: ./apps/web
      dockerfile: Dockerfile
    environment:
      NEXT_PUBLIC_API_URL: https://api.yourdomain.com/api
    depends_on:
      - api
    deploy:
      replicas: 2
      restart_policy:
        condition: on-failure
      resources:
        limits:
          cpus: "0.5"
          memory: 256M

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    depends_on:
      - web
      - api
    deploy:
      restart_policy:
        condition: on-failure

volumes:
  postgres_data:
```

## Nginx Configuration

```nginx
# nginx.conf
upstream api {
    least_conn;
    server api:3001;
}

upstream web {
    least_conn;
    server web:3000;
}

server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com www.yourdomain.com;

    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    # Gzip compression
    gzip on;
    gzip_types text/plain text/css text/javascript application/json;
    gzip_min_length 1000;

    # API proxy
    location /api/ {
        proxy_pass http://api/api/;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Health check
    location /health {
        proxy_pass http://api/health;
    }

    # Frontend
    location / {
        proxy_pass http://web;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
}
```

## GitHub Actions CI/CD

```yaml
# .github/workflows/deploy.yml
name: Deploy

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Build images
        run: docker-compose build

      - name: Push to registry
        env:
          REGISTRY_URL: ${{ secrets.REGISTRY_URL }}
          REGISTRY_USERNAME: ${{ secrets.REGISTRY_USERNAME }}
          REGISTRY_PASSWORD: ${{ secrets.REGISTRY_PASSWORD }}
        run: |
          docker login -u $REGISTRY_USERNAME -p $REGISTRY_PASSWORD $REGISTRY_URL
          docker-compose push

      - name: Deploy to production
        env:
          DEPLOY_HOST: ${{ secrets.DEPLOY_HOST }}
          DEPLOY_USER: ${{ secrets.DEPLOY_USER }}
          DEPLOY_KEY: ${{ secrets.DEPLOY_KEY }}
        run: |
          mkdir -p ~/.ssh
          echo "$DEPLOY_KEY" > ~/.ssh/deploy_key
          chmod 600 ~/.ssh/deploy_key
          ssh -i ~/.ssh/deploy_key $DEPLOY_USER@$DEPLOY_HOST "cd /app && docker pull && docker-compose up -d"
```

## Monitoring & Logging

### PM2 (Alternative to Docker)

```bash
# ecosystem.config.js
module.exports = {
  apps: [
    {
      name: "api",
      script: "./dist/index.js",
      cwd: "./apps/api",
      instances: 2,
      exec_mode: "cluster",
      env: {
        NODE_ENV: "production"
      },
      log_date_format: "YYYY-MM-DD HH:mm:ss",
      error_file: "logs/error.log",
      out_file: "logs/out.log"
    }
  ]
};

# Start
pm2 start ecosystem.config.js

# Monitor
pm2 monit

# Logs
pm2 logs api
```

### Database Backups

```bash
#!/bin/bash
# backup.sh - Run daily with cron

BACKUP_DIR="/backups/db"
DATE=$(date +%Y%m%d_%H%M%S)
DB_NAME="pune_real_estate"

docker-compose exec -T postgres pg_dump \
  -U postgres $DB_NAME | gzip > $BACKUP_DIR/backup_$DATE.sql.gz

# Keep only last 30 days
find $BACKUP_DIR -name "*.gz" -mtime +30 -delete

# Upload to S3 (optional)
aws s3 cp $BACKUP_DIR/backup_$DATE.sql.gz \
  s3://your-bucket/backups/
```

## Performance Optimization

### Frontend
- ✅ Next.js Image Optimization
- ✅ Code splitting with dynamic imports
- ✅ CSS minification
- ✅ JS minification & uglification
- ✅ CDN distribution (Cloudflare)

### Backend
- ✅ Database connection pooling
- ✅ Redis caching
- ✅ API rate limiting
- ✅ Compression (gzip)
- ✅ Load balancing

### Database
- ✅ Proper indexing
- ✅ Query optimization
- ✅ Connection pooling (pgBouncer)
- ✅ Automated backups
- ✅ Replication for HA

## Security Checklist

- [ ] SSL/TLS certificates (Let's Encrypt)
- [ ] HTTPS enforced
- [ ] CORS properly configured
- [ ] SQL injection prevention (Prisma)
- [ ] XSS protection headers
- [ ] CSRF protection
- [ ] Rate limiting enabled
- [ ] API authentication (JWT)
- [ ] Environment secrets managed
- [ ] Regular security updates
- [ ] Firewall rules configured
- [ ] DDoS protection (Cloudflare)
- [ ] Log monitoring enabled
- [ ] Automated backups
- [ ] Disaster recovery plan

## Monitoring & Alerts

```yaml
# monitoring setup (optional)
- Uptime Robot: Monitor endpoints
- New Relic: APM & performance
- Datadog: Infrastructure monitoring
- Sentry: Error tracking
- LogRocket: User session replay
```

## Scaling Strategy

### Horizontal Scaling
1. Load balance across multiple API instances
2. Database read replicas
3. CDN for static assets
4. Separate read/write databases

### Vertical Scaling
1. Increase server resources (CPU, RAM)
2. Upgrade database tier
3. Optimize slow queries
4. Cache frequently accessed data

## Post-Deployment

1. ✅ Verify all endpoints working
2. ✅ Test filters and search
3. ✅ Check database sync
4. ✅ Monitor error logs
5. ✅ Setup daily backups
6. ✅ Configure monitoring alerts
7. ✅ Document deployment process
8. ✅ Create runbook for incidents

## Support & Troubleshooting

### Common Issues

**API not connecting to database**
```bash
# Check connection
docker-compose logs postgres
docker-compose logs api

# Verify DATABASE_URL
docker-compose exec api echo $DATABASE_URL
```

**High CPU/Memory usage**
```bash
# Monitor services
docker stats

# Scale down
docker-compose up -d --scale api=1
```

**Data sync issues**
```bash
# Manually trigger sync
curl -X POST http://localhost:3001/api/projects/sync

# Check sync logs
docker-compose exec postgres psql -U postgres -d pune_real_estate -c "SELECT * FROM \"SyncLog\" ORDER BY startedAt DESC LIMIT 10;"
```

---

**For production support**: contact devops@yourdomain.com
