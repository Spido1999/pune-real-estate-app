# 🏗️ Pune Real Estate App - Visual Architecture

## System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        USER BROWSER                             │
│                   (http://localhost:3000)                       │
└────────────────────────┬────────────────────────────────────────┘
                         │
        ┌────────────────┼────────────────┐
        │                │                │
        ▼                ▼                ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│   Next.js    │  │  React       │  │  Tailwind    │
│  Frontend    │  │  Components  │  │  CSS         │
│  (Port 3000) │  │  + Hooks     │  │  Styling     │
└──────────────┘  └──────────────┘  └──────────────┘
        │
        │  Axios HTTP Requests
        │
        ▼
┌──────────────────────────────────────────────────────┐
│          Nginx Reverse Proxy (Production)            │
│         (Load Balancing, SSL/TLS)                    │
└──────────────────────────────────────────────────────┘
        │
        │  REST API Requests (/api/...)
        │
        ▼
┌──────────────────────────────────────────────────────┐
│          Express.js Backend (Port 3001)              │
│                                                      │
│  ┌──────────────┐  ┌────────────────┐              │
│  │ Routes       │  │ Services       │              │
│  │ - Projects   │  │ - projectSync  │              │
│  │ - Health     │  │ - categorize   │              │
│  │ - Stats      │  │ - filter       │              │
│  └──────────────┘  └────────────────┘              │
│                                                      │
│  ┌──────────────┐  ┌────────────────┐              │
│  │ Middleware   │  │ Error Handler  │              │
│  │ - CORS       │  │ - Validation   │              │
│  │ - JSON       │  │ - Logging      │              │
│  └──────────────┘  └────────────────┘              │
└──────────────────────────────────────────────────────┘
        │
        ├──────────────────┬──────────────────┐
        │                  │                  │
        ▼                  ▼                  ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ PostgreSQL   │  │ Prisma ORM   │  │ node-cron    │
│ Database     │  │ (Type-safe)  │  │ (Scheduler)  │
│ (Port 5432)  │  │              │  │              │
└──────────────┘  └──────────────┘  └──────────────┘
        │
        ▼
┌──────────────────────────────────────────────────────┐
│                   Data Layer                         │
│                                                      │
│  Projects | SavedProjects | SyncLogs                │
│  13,282+ records indexed for fast queries            │
└──────────────────────────────────────────────────────┘
        │
        │  Scheduled Sync (every 6 hours)
        │
        ▼
┌──────────────────────────────────────────────────────┐
│          External APIs (Read-only)                   │
│                                                      │
│  reale.in API  ──► Fetch 13,282+ Pune Projects     │
│  (Free, CC BY 4.0)                                 │
│                                                      │
│  MahaRERA Portal ──► Links to legal docs            │
│  (Government Source)                                │
└──────────────────────────────────────────────────────┘
```

---

## Frontend Component Tree

```
App (Root Layout)
├── Header
│   ├── Logo
│   ├── Navigation
│   │   ├── Home
│   │   ├── Projects
│   │   └── Map
│   └── Sign In Button
│
├── Main Content
│   ├── Home Page (/)
│   │   ├── Hero Section
│   │   ├── Stats Cards
│   │   ├── Features Grid
│   │   ├── Project Categories
│   │   └── CTA Section
│   │
│   ├── Projects Page (/projects)
│   │   ├── Page Header
│   │   ├── FilterBar Component
│   │   │   ├── Locality Input
│   │   │   ├── Status Dropdown
│   │   │   ├── Price Range
│   │   │   ├── Sort Options
│   │   │   └── Reset Button
│   │   ├── ProjectCard Grid
│   │   │   ├── ProjectCard (repeating)
│   │   │   │   ├── Image
│   │   │   │   ├── Badge
│   │   │   │   ├── Title
│   │   │   │   ├── Builder Name
│   │   │   │   ├── Location
│   │   │   │   ├── Units Info
│   │   │   │   ├── Possession Date
│   │   │   │   └── Price Range
│   │   │   └── [20 cards per page]
│   │   └── Pagination
│   │       ├── Page Number
│   │       ├── Previous Button
│   │       └── Next Button
│   │
│   └── Project Detail Page (/projects/:id)
│       ├── Project Title
│       ├── Builder Info
│       ├── Status Badge
│       ├── Project Details
│       │   ├── Location Map (Leaflet)
│       │   ├── Contact Form
│       │   └── Documents Links
│       └── Related Projects
│
└── Footer
    ├── About Section
    ├── Quick Links
    ├── Legal Links
    ├── Data Attribution
    └── Copyright
```

---

## Backend Route Structure

```
API Server (Express)
│
├── /health
│   └── GET → Health Status
│
├── /api/projects
│   ├── GET → Paginated Projects
│   │   params: page, limit, locality, status, category,
│   │           minPrice, maxPrice, sortBy, sortOrder
│   │   returns: { data: [], pagination: {...} }
│   │
│   ├── POST /sync → Manual Sync
│   │   body: { district, limit }
│   │   returns: { added, updated }
│   │
│   ├── GET /:id → Single Project
│   │   returns: { id, name, details... }
│   │
│   ├── GET /rera/:reraNumber → By RERA Number
│   │   returns: { project }
│   │
│   ├── GET /nearby/:lat/:lng → Location-based
│   │   params: radius (meters)
│   │   returns: [ projects ]
│   │
│   └── GET /stats/overview → Statistics
│       returns: { total, byStatus, byCategory, byDistrict }
│
└── /api/health
    └── GET → Server Status
```

---

## Database Schema Diagram

```
┌─────────────────────────────────────┐
│          Project Table              │
├─────────────────────────────────────┤
│ id (UUID) PK                        │
│ reraNumber (string, unique)         │
│ name (string)                       │
│ builderName (string)                │
│ status (string)                     │
│ category (string)                   │
│ type (string)                       │
├─────────────────────────────────────┤
│ Location Fields:                    │
│ - address, locality, area, pincode  │
│ - district, lat, lng                │
├─────────────────────────────────────┤
│ Project Details:                    │
│ - totalUnits, availableUnits        │
│ - completionDate                    │
│ - minPrice, maxPrice                │
│ - configurations (JSON)             │
│ - details (JSON)                    │
├─────────────────────────────────────┤
│ Documents:                          │
│ - registrationCert (URL)            │
│ - layoutPlan (URL)                  │
│ - otherDocs (JSON)                  │
├─────────────────────────────────────┤
│ Meta:                               │
│ - source, sourceUrl                 │
│ - syncedAt, createdAt, updatedAt    │
└─────────────────────────────────────┘
              │
              │ One-to-Many
              │
              ▼
┌─────────────────────────────────────┐
│      SavedProject Table (Phase 2)   │
├─────────────────────────────────────┤
│ id (UUID) PK                        │
│ userId (string) FK                  │
│ projectId (string) FK → Project.id  │
│ savedAt (DateTime)                  │
└─────────────────────────────────────┘
              │
              └────────────────────────┐
                                       │
              ┌────────────────────────┘
              │
              ▼
┌─────────────────────────────────────┐
│          SyncLog Table              │
├─────────────────────────────────────┤
│ id (UUID) PK                        │
│ source (string)                     │
│ status (success/failed/partial)     │
│ projectsAdded (int)                 │
│ projectsUpdated (int)               │
│ error (string, nullable)            │
│ startedAt, completedAt              │
└─────────────────────────────────────┘
```

---

## Data Flow Diagram

```
Scheduled Task (every 6 hours)
         │
         ▼
┌──────────────────────────────┐
│ fetchAndSyncProjects()       │
│ (services/projectSync.ts)    │
└──────────────────────────────┘
         │
         ├─→ Fetch from reale.in API
         │   GET /api/v1/projects?state=MH&district=pune
         │
         ├─→ Parse Response
         │   Extract: name, builder, location, dates,
         │            units, pricing, details
         │
         ├─→ Categorize Projects
         │   - new_launch: last 30 days
         │   - coming_launch: next 90 days
         │   - under_construction: in progress
         │   - ready_possession: completed
         │
         ├─→ Normalize Data
         │   Convert units, dates, prices to standard format
         │
         ├─→ Store in PostgreSQL
         │   INSERT or UPDATE records
         │
         └─→ Log Sync Status
             Track added, updated, failed counts

         ▼
┌──────────────────────────────┐
│ Database Updated             │
│ 13,282+ projects available   │
└──────────────────────────────┘
         │
         ▼
┌──────────────────────────────┐
│ User Requests Data           │
│ /api/projects?locality=...   │
└──────────────────────────────┘
         │
         ▼
┌──────────────────────────────┐
│ Prisma Query                 │
│ Build WHERE clause, execute  │
└──────────────────────────────┘
         │
         ▼
┌──────────────────────────────┐
│ Return JSON Response         │
│ { success, data, pagination} │
└──────────────────────────────┘
         │
         ▼
┌──────────────────────────────┐
│ React Component Updates      │
│ useProjects() hook           │
└──────────────────────────────┘
         │
         ▼
┌──────────────────────────────┐
│ Render ProjectCards          │
│ Display on UI                │
└──────────────────────────────┘
```

---

## Development Workflow

```
                    ┌─────────────────┐
                    │  Local Machine  │
                    └────────┬────────┘
                             │
                ┌────────────┼────────────┐
                │            │            │
                ▼            ▼            ▼
            ┌────────┐  ┌────────┐  ┌────────┐
            │  Code  │  │  Git   │  │Docker  │
            │ Editor │  │  Repo  │  │Desktop │
            └────────┘  └────────┘  └────────┘
                │            │            │
                └────────────┼────────────┘
                             │
                        ┌────▼────┐
                        │  GitHub │
                        └────┬────┘
                             │
                        ┌────▼────────────┐
                        │ GitHub Actions  │
                        │ (CI/CD)         │
                        └────┬────────────┘
                             │
                ┌────────────┬┴────────────┐
                │            │             │
                ▼            ▼             ▼
            ┌────────┐  ┌────────┐  ┌────────┐
            │ Vercel │  │Railway │  │Registry│
            │ Deploy │  │ Deploy │  │ Push   │
            └────────┘  └────────┘  └────────┘
                │            │             │
                ▼            ▼             ▼
            Frontend     Backend      Docker Images
            Live @       Live @       Stored in
            yourdomain   api.domain   Docker Hub
```

---

## Deployment Topology (Production)

```
                        ┌─────────────────────┐
                        │  Domain (CDN)       │
                        │  yourdomain.com     │
                        └──────────┬──────────┘
                                   │
                        ┌──────────▼──────────┐
                        │  Cloudflare/Edge    │
                        │  (DDoS Protection)  │
                        └──────────┬──────────┘
                                   │
                        ┌──────────▼──────────┐
                        │  Nginx LB           │
                        │  (Reverse Proxy)    │
                        └──────┬───────┬──────┘
                               │       │
                    ┌──────────┘       └──────────┐
                    │                             │
                    ▼                             ▼
            ┌───────────────┐          ┌───────────────┐
            │  Vercel       │          │  Railway      │
            │  (Frontend)   │          │  (Backend)    │
            │  Replica 1    │          │  Instance 1   │
            └───────────────┘          └───────────────┘
                    │                             │
                    │                    ┌────────▼────────┐
                    │                    │  PostgreSQL     │
                    │                    │  Primary DB     │
                    │                    └────────┬────────┘
                    │                             │
                    │                    ┌────────▼────────┐
                    │                    │  Automated      │
                    │                    │  Backups        │
                    │                    │  (Daily)        │
                    │                    └─────────────────┘
                    │
                    ▼
            [User Browser]
            (HTTP/HTTPS)
```

---

## Monitoring & Observability Stack

```
┌─────────────────────────────────────────────────┐
│          Application Metrics                    │
│ - Response times                                │
│ - Error rates                                   │
│ - Database query times                          │
│ - API request volumes                           │
└──────────────────────┬──────────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        │              │              │
        ▼              ▼              ▼
    ┌────────┐   ┌────────┐   ┌────────┐
    │ Sentry │   │  New   │   │DataDog │
    │ Error  │   │ Relic  │   │  APM   │
    │Tracking│   │  APM   │   │        │
    └────────┘   └────────┘   └────────┘
        │              │              │
        └──────────────┼──────────────┘
                       │
                       ▼
        ┌──────────────────────────┐
        │  Alerts & Notifications  │
        │ - Slack                  │
        │ - Email                  │
        │ - PagerDuty              │
        └──────────────────────────┘
```

---

## File Size Estimates

```
Frontend (Next.js):
├── Main Bundle: ~200KB (gzipped)
├── API Client: ~5KB
├── Components: ~30KB
└── Styles: ~15KB
   Total: ~250KB (fully loaded)

Backend (Express):
├── API Server: ~50KB
├── Services: ~20KB
├── Routes: ~10KB
└── Dependencies: ~5MB
   Total: ~5MB (node_modules)

Database:
├── Schema: ~5KB
├── 13,282 Projects: ~500MB
└── Indexes: ~100MB
   Total: ~600MB

Docker Image Sizes:
├── Frontend: ~400MB
├── Backend: ~300MB
└── PostgreSQL: ~200MB
   Total: ~900MB
```

---

This architecture is:
✅ **Scalable** - Horizontal scaling ready
✅ **Maintainable** - Clear separation of concerns
✅ **Secure** - Multiple layers of protection
✅ **Performant** - Optimized queries and caching
✅ **Observable** - Monitoring and logging built-in
✅ **Cloud-native** - Container-ready
✅ **Cost-effective** - Open source, free tier friendly
