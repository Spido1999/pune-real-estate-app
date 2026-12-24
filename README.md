# Pune Real Estate Project Aggregator

🏠 A full-stack web application to browse, filter, and discover RERA-registered real estate projects in Pune. Built with modern open-source technologies.

## 🌟 Features

- **13,282+ Projects**: Browse all RERA-registered projects across Pune
- **Advanced Filtering**: Filter by locality, project status, price range, BHK configuration
- **Interactive Map**: Visualize projects on an interactive Leaflet map
- **Real-time Data**: Data sourced from reale.in API, updated weekly
- **Multiple Categories**:
  - 🆕 New Launch (last 30 days)
  - ⏳ Coming Soon (next 90 days)
  - 🏗️ Under Construction
  - ✅ Ready Possession
- **Official Documents**: Links to MahaRERA registration details and legal documents
- **Mobile Responsive**: Fully optimized for all devices
- **100% Open Source**: MIT Licensed, no vendor lock-in

### 🆕 Per-project tabs (Streamlit app)

Each project card in `streamlit_app.py` now has four tabs:

- **💰 Pricing**: price range (₹ Cr/L), ₹/sqft, a unit mix table, total vs available units and an EMI calculator. Prices the project publishes are used first. Otherwise the app shows an estimate from a locality benchmark, labelled "(est.)".
- **📐 Floor Plans**: one plan per BHK, built from the project's carpet area or from typical carpet areas for that BHK. Each plan has a downloadable schematic. If an OpenAI key is set, it can also generate an AI floor plan image (DALL-E 3, falling back to gpt-image-1, cached for 24h).
- **📄 Documents**: the MahaRERA registration and extension certificates, approved layout, proforma agreement and brochure. You can also scan the builder website for PDF links (the scan only follows public http(s) links).
  - MahaRERA document downloads require a CAPTCHA login. These links therefore open the official project page.
- **🤖 Is This Best for Me?**: an Excellent/Good/Average/Avoid rating out of 5. It scores location, price, builder track record, legal status, timeline and budget fit, using the buyer profile from the sidebar. When an OpenAI key is configured, an LLM writes the explanation; the rating itself always comes from the rules.

The app checks each listed project against the MahaRERA public API for status, completion date, extensions and unit counts. Responses are cached in SQLite (`data/app_cache.db`). To enable the AI features, add `[openai] api_key` to `.streamlit/secrets.toml` (see `.streamlit/secrets.toml.example`).

Modules: `project_details.py` (enrichment), `floor_plans.py`, `ai_advisor.py`, `kv_cache.py`. Run the tests with `py -m pytest -q tests`.

## 🏗️ Tech Stack

### Frontend
- **Next.js 14** - React framework with App Router
- **TypeScript** - Type-safe code
- **Tailwind CSS** - Utility-first CSS
- **React Query** - Data fetching & caching
- **Leaflet + Maplibre** - Interactive maps
- **Zustand** - Lightweight state management

### Backend
- **Node.js** - JavaScript runtime
- **Express.js** - Web framework
- **TypeScript** - Type-safe backend
- **PostgreSQL** - Relational database
- **Prisma** - Type-safe ORM
- **Axios** - HTTP client for API integration

### DevOps
- **Docker** - Containerization
- **Docker Compose** - Local development
- **GitHub Actions** - CI/CD (optional)

### Data Sources
- **reale.in API** - Live RERA data (Free, CC BY 4.0)
- **MahaRERA** - Official government registry
- **Leaflet + OpenStreetMap** - Maps (Free)

## 📦 Project Structure

```
pune-real-estate-app/
├── apps/
│   ├── api/              # Express backend
│   │   ├── src/
│   │   │   ├── routes/   # API endpoints
│   │   │   ├── services/ # Business logic
│   │   │   └── utils/    # Utilities
│   │   ├── Dockerfile
│   │   └── package.json
│   └── web/              # Next.js frontend
│       ├── app/          # App Router pages
│       ├── components/   # React components
│       ├── lib/          # Utilities & API client
│       ├── hooks/        # Custom React hooks
│       ├── Dockerfile
│       └── package.json
├── packages/
│   ├── shared/           # Shared types
│   │   └── src/
│   │       └── index.ts  # TypeScript interfaces
│   └── db/              # Database migrations
│       └── prisma/      # Prisma schema
├── docker-compose.yml
├── package.json
└── README.md
```

## 🚀 Getting Started

### Prerequisites
- Node.js 18+ or Docker
- npm/yarn package manager
- PostgreSQL 14+ (or Docker)

### Local Development (Without Docker)

1. **Clone & Install**
```bash
cd pune-real-estate-app
npm install
```

2. **Setup Database**
```bash
# Create .env file for database
echo "DATABASE_URL=postgresql://user:password@localhost:5432/pune_real_estate" > packages/db/.env

# Run migrations
npm run db:migrate --workspace=packages/db
```

3. **Configure APIs**
```bash
# Backend (.env)
cp apps/api/.env.example apps/api/.env
# Update with your settings

# Frontend (.env.local)
cp apps/web/.env.local.example apps/web/.env.local
```

4. **Start Development Servers**
```bash
# Terminal 1: Backend (port 3001)
npm run dev --workspace=apps/api

# Terminal 2: Frontend (port 3000)
npm run dev --workspace=apps/web
```

5. **Access Application**
- Frontend: http://localhost:3000
- API: http://localhost:3001/api
- API Docs: http://localhost:3001/api/health

### Docker Development

```bash
# Start all services
docker-compose up -d

# Initial setup
docker-compose exec api npm run db:migrate

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

Access at http://localhost:3000

## 📡 API Endpoints

### Projects

```bash
# Get all projects with pagination
GET /api/projects?page=1&limit=20&locality=Pune&category=new_launch

# Get single project
GET /api/projects/:id

# Get project by RERA number
GET /api/projects/rera/:reraNumber

# Get nearby projects
GET /api/projects/nearby/:lat/:lng?radius=5000

# Get statistics
GET /api/projects/stats/overview

# Trigger sync (admin only)
POST /api/projects/sync
{
  "district": "pune",
  "limit": 100
}
```

## 🔄 Data Sync

Projects are automatically synced from reale.in API. Schedule periodic syncs:

```typescript
// Backend: src/services/projectSync.ts
import cron from 'node-cron';

// Run every 6 hours
cron.schedule('0 */6 * * *', async () => {
  await fetchAndSyncProjects('pune');
});
```

## 🎨 UI Components

### Pages
- **Home** (`/`) - Landing page with features
- **Projects** (`/projects`) - Project listings with filters
- **Project Detail** (`/projects/:id`) - Single project details
- **Map View** (`/map`) - Interactive map visualization

### Components
- `Header.tsx` - Navigation header
- `Footer.tsx` - Footer with links
- `ProjectCard.tsx` - Project card component
- `FilterBar.tsx` - Advanced filtering UI
- `ProjectMap.tsx` - Interactive map

## 🛠️ Configuration

### Environment Variables

**Backend** (`apps/api/.env`)
```
NODE_ENV=development
PORT=3001
DATABASE_URL=postgresql://user:password@localhost:5432/pune_real_estate
REALE_IN_BASE_URL=https://reale.in/api/v1
SYNC_INTERVAL=6
LOG_LEVEL=info
```

**Frontend** (`apps/web/.env.local`)
```
NEXT_PUBLIC_API_URL=http://localhost:3001/api
NEXT_PUBLIC_MAPBOX_TOKEN=  # Optional for Mapbox
```

## 📊 Database Schema

### Project Table
```
- id (UUID)
- reraNumber (unique string)
- name, builderName, status, category, type
- location (address, lat, lng, locality, pincode, district)
- possession (completionDate, extendedCompletionDate)
- units (total, available, configurations)
- pricing (minPrice, maxPrice, pricePerSqft)
- documents (registrationCert, layoutPlan, otherDocs)
- source, sourceUrl, details (JSON)
- timestamps (syncedAt, createdAt, updatedAt)
```

### SavedProject Table (Phase 2)
```
- id (UUID)
- userId, projectId
- savedAt
```

## 🔒 Security

- ✅ SQL injection prevention (Prisma ORM)
- ✅ CORS properly configured
- ✅ Environment variables for secrets
- ✅ Input validation & sanitization
- ✅ Rate limiting ready
- ✅ No personal data storage (Phase 1)

## ⚖️ Legal & Attribution

- **Data Source**: reale.in (CC BY 4.0 License)
- **Attribution Required**: "Data: reale.in"
- **Official Source**: MahaRERA (Maharashtra Real Estate Regulatory Authority)
- **Disclaimer**: This is an aggregator. Always verify with official MahaRERA website.

## 📈 Roadmap

### Phase 2
- [ ] User accounts & authentication
- [ ] Save favorite projects
- [ ] Property comparison tool
- [ ] Price trend analysis
- [ ] Possession delay alerts
- [ ] Builder reputation scoring

### Phase 3
- [ ] Mobile apps (React Native/Flutter)
- [ ] Advanced search (NLP)
- [ ] AI-powered recommendations
- [ ] Virtual tours
- [ ] Payment integration
- [ ] Lead management CRM

## 🤝 Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

MIT License - See LICENSE file for details

## 🆘 Support

- **Issues**: GitHub Issues
- **Email**: contact@punerealty.com
- **Website**: https://punerealty.com (when deployed)

## 🙏 Acknowledgments

- **reale.in** - For the excellent open RERA data API
- **MahaRERA** - Official Maharashtra Real Estate Regulatory Authority
- **Open Source Community** - Next.js, Prisma, Leaflet, and all dependencies

## 📞 Contact

For questions, suggestions, or collaborations:
- 📧 Email: hello@punerealty.com
- 🐦 Twitter: @punerealty
- 💬 Discord: [Community Server]

---

**Made with ❤️ for Pune's Real Estate Community**

*Last Updated: December 23, 2026*
