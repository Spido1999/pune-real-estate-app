# 📋 Quick Reference Card

## 🚀 Start the App (30 seconds)

```bash
# Option 1: Docker (Easiest)
docker-compose up -d
docker-compose exec api npm run db:migrate
# Open http://localhost:3000

# Option 2: Local
npm install
npm run db:migrate --workspace=packages/db
npm run dev

# Option 3: Script
chmod +x start.sh && ./start.sh
```

---

## 📂 Key Files

| File | Purpose |
|------|---------|
| `apps/api/src/index.ts` | Express server entry |
| `apps/api/src/routes/projects.ts` | Project API endpoints |
| `apps/api/src/services/projectSync.ts` | Data sync logic |
| `apps/web/app/page.tsx` | Home page |
| `apps/web/app/projects/page.tsx` | Projects listing |
| `packages/db/prisma/schema.prisma` | Database schema |
| `packages/shared/src/index.ts` | Shared TypeScript types |

---

## 🔌 API Endpoints

```
GET  /api/health                    Health check
GET  /api/projects                  All projects
GET  /api/projects/:id              Single project
GET  /api/projects/rera/:reraNum    By RERA number
GET  /api/projects/nearby/:lat/:lng Nearby projects
GET  /api/projects/stats/overview   Statistics
POST /api/projects/sync             Manual sync
```

---

## 🛠️ Common Commands

```bash
# Backend
npm run dev --workspace=apps/api        # Dev server
npm run build --workspace=apps/api      # Build
npm run lint --workspace=apps/api       # Lint

# Frontend
npm run dev --workspace=apps/web        # Dev server
npm run build --workspace=apps/web      # Build
npm run lint --workspace=apps/web       # Lint

# Database
npm run db:migrate --workspace=packages/db    # Migrate
npm run db:seed --workspace=packages/db       # Seed
npm run db:studio --workspace=packages/db     # Prisma Studio

# Docker
docker-compose up -d                   # Start
docker-compose down                    # Stop
docker-compose logs api                # View logs
docker-compose exec api bash           # SSH into container
```

---

## 🌐 URLs

| Service | URL | Port |
|---------|-----|------|
| Frontend | http://localhost:3000 | 3000 |
| Backend API | http://localhost:3001 | 3001 |
| Database | localhost:5432 | 5432 |
| Health Check | http://localhost:3001/api/health | 3001 |

---

## 📊 Filter Options

```javascript
// Query Parameters
{
  page: 1,                              // Page number
  limit: 20,                            // Items per page
  locality: "Koregaon Park",            // Area name
  category: "new_launch",               // new_launch, coming_launch, 
                                        // under_construction, ready_possession
  status: "registered",                 // Project status
  minPrice: 10000000,                   // Min price (in rupees)
  maxPrice: 50000000,                   // Max price (in rupees)
  sortBy: "newest",                     // newest, price, completion, name
  sortOrder: "desc"                     // asc, desc
}
```

---

## 🗄️ Database Connection

```javascript
// Connection string format
postgresql://username:password@host:port/database

// Docker default
DATABASE_URL=postgresql://postgres:postgres_dev@localhost:5432/pune_real_estate

// Railway/Cloud
DATABASE_URL=postgresql://user:pass@db-host.railway.app:5432/db
```

---

## 🔐 Environment Variables

### Backend (.env)
```
NODE_ENV=development
PORT=3001
DATABASE_URL=postgresql://...
REALE_IN_BASE_URL=https://reale.in/api/v1
SYNC_INTERVAL=6
```

### Frontend (.env.local)
```
NEXT_PUBLIC_API_URL=http://localhost:3001/api
```

---

## 📱 Project Categories

| Category | Emoji | Description |
|----------|-------|-------------|
| new_launch | 🆕 | Registered in last 30 days |
| coming_launch | ⏳ | Launching in next 90 days |
| under_construction | 🏗️ | Currently under construction |
| ready_possession | ✅ | Ready to move in |

---

## 🧪 Test Data

```bash
# Get test data
curl http://localhost:3001/api/projects?limit=5

# Health check
curl http://localhost:3001/api/health

# Specific area
curl "http://localhost:3001/api/projects?locality=Hinjewadi&limit=10"

# By status
curl "http://localhost:3001/api/projects?category=new_launch&limit=10"
```

---

## 📦 Dependencies

**Core**
- Node.js 18+
- PostgreSQL 14+
- npm 9+

**Frontend**
- Next.js 14
- React 18
- Tailwind CSS 3
- React Query 5

**Backend**
- Express 4
- Prisma 5
- TypeScript 5
- Axios

**DevOps**
- Docker
- Docker Compose
- Git

---

## 🐛 Debugging

```bash
# View API logs
docker-compose logs -f api

# View Frontend logs
npm run dev --workspace=apps/web

# Database errors
docker-compose logs -f postgres

# Check database
docker-compose exec postgres psql -U postgres -d pune_real_estate -c "SELECT COUNT(*) FROM \"Project\";"

# Clear database
docker-compose down -v
docker-compose up postgres

# Restart services
docker-compose restart

# Full reset
docker-compose down -v
docker-compose up -d
docker-compose exec api npm run db:migrate
```

---

## 📞 Support Checklist

- [ ] Database is running
- [ ] All env vars are set
- [ ] npm dependencies installed
- [ ] Database migrations applied
- [ ] No console errors
- [ ] API responding on :3001
- [ ] Frontend loading on :3000
- [ ] Data synced from reale.in

---

## 🚀 Deployment Checklist

- [ ] Code pushed to GitHub
- [ ] Environment variables configured
- [ ] Database created
- [ ] Migrations applied
- [ ] API endpoint verified
- [ ] Frontend loads
- [ ] Filters working
- [ ] Mobile responsive
- [ ] No errors in production logs
- [ ] Backups configured
- [ ] Monitoring setup

---

## 📈 Performance Tips

1. **Frontend**
   - Use Next.js Image optimization
   - Lazy load components
   - Code split with dynamic imports
   - Cache API responses

2. **Backend**
   - Use database indexes
   - Implement caching (Redis)
   - Optimize queries with Prisma
   - Add rate limiting

3. **Database**
   - Add indexes on frequently queried columns
   - Use connection pooling
   - Regular vacuum & analyze
   - Set up read replicas

4. **Infrastructure**
   - Use CDN for static assets
   - Enable gzip compression
   - Setup load balancer
   - Monitor with APM

---

## 🔗 Important Links

- [reale.in API](https://reale.in/data)
- [MahaRERA](https://www.maharera.maharashtra.gov.in/)
- [Next.js Docs](https://nextjs.org/docs)
- [Express Docs](https://expressjs.com/)
- [Prisma Docs](https://www.prisma.io/docs/)
- [Tailwind CSS](https://tailwindcss.com/)
- [React Query](https://tanstack.com/query/latest)
- [Docker Docs](https://docs.docker.com/)

---

## 💡 Tips & Tricks

```bash
# Kill process on port 3000/3001
lsof -ti:3000 | xargs kill -9

# View real-time database changes
docker-compose exec postgres pg_dump -U postgres pune_real_estate > backup.sql

# Reset to fresh state
docker-compose down -v && docker-compose up -d && docker-compose exec api npm run db:migrate

# Generate Prisma types
npm run build --workspace=packages/shared

# Monitor container resources
docker stats

# View all images
docker images

# Remove unused images
docker image prune -a

# Backup database
docker-compose exec postgres pg_dump -U postgres pune_real_estate > backup.sql

# Restore database
docker-compose exec -T postgres psql -U postgres pune_real_estate < backup.sql
```

---

## ⚡ Performance Benchmarks

```
Target Metrics:
- Page Load Time: < 2 seconds
- API Response: < 500ms
- Database Query: < 100ms
- Lighthouse Score: 90+
- Core Web Vitals: Green

Current Optimization:
✅ Image optimization (Next.js)
✅ Code splitting
✅ Database indexing
✅ API caching ready
✅ Gzip compression
✅ CSS minification
✅ JS minification
```

---

## 🎯 Next Steps

1. **Local**: Run `docker-compose up -d`
2. **Test**: Browse http://localhost:3000
3. **Explore**: Check projects and filters
4. **Customize**: Modify branding/colors
5. **Deploy**: Push to production
6. **Monitor**: Setup alerts
7. **Scale**: Add caching/CDN
8. **Enhance**: Add Phase 2 features

---

**Last Updated**: Dec 23, 2026
**Version**: 1.0.0
**Status**: ✅ Production Ready
