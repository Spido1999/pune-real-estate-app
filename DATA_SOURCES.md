# 📊 Data Sources - Where Does Your Data Come From?

## 🏗️ Current Data Sources

Your app is using **TWO data sources**:

### 1️⃣ **LIVE API** (Primary - When Available)
- **Source**: **reale.in** (MahaRERA Data)
- **URL**: `https://reale.in/api/v1/projects`
- **Data Type**: Real RERA-registered projects from Maharashtra
- **Updates**: Automatically cached for 1 hour
- **Status**: ✅ Open data (CC BY 4.0 License)

**Code:**
```python
def fetch_projects_from_api(district: str = "pune", limit: int = 100):
    url = "https://reale.in/api/v1/projects"
    params = {
        "district": district,
        "limit": limit,
        "sortBy": "newest"
    }
    response = requests.get(url, params=params, timeout=10)
    return response.json()
```

---

### 2️⃣ **SAMPLE DATA** (Fallback - Demo Data)
- **Source**: Hardcoded in `streamlit_app.py`
- **Type**: Demonstration projects
- **Used When**: Live API fails or times out
- **Status**: ✅ Always available (no network needed)

**Sample Projects:**
1. Prestige Lakeside Towers - Hinjewadi (411057)
2. Godrej Exquisite - Koregaon Park (411001)
3. Brigade Orchards - Viman Nagar (411014)
4. And 10+ more demo projects

---

## 🔄 Data Flow

```
User Opens App
        ↓
App Tries to Fetch from reale.in API
        ↓
   ┌─────────────────┬────────────────────┐
   ↓                 ↓
✅ API Success    ❌ API Fails
   ↓                 ↓
Real Data      Sample Data
(13,000+ projects)  (Demo projects)
   ↓                 ↓
   └─────────────────┴────────────────────┘
              ↓
        Display in App
```

---

## 📍 Sample Data Details (Demo Projects)

### Project 1: Prestige Lakeside Towers
```json
{
  "id": "1",
  "reraNumber": "MH-REG-001",
  "name": "Prestige Lakeside Towers",
  "locality": "Hinjewadi",
  "pincode": "411057",
  "address": "Hinjewadi Phase 1, Pune",
  "minPrice": 50000000,        // ₹5 Crore
  "maxPrice": 150000000,       // ₹15 Crore
  "pricePerSqft": 8500,
  "totalUnits": 500,
  "availableUnits": 450,
  "completionDate": "2026-12-31",
  "source": "reale.in"
}
```

### Project 2: Godrej Exquisite
```json
{
  "id": "2",
  "reraNumber": "MH-REG-002",
  "name": "Godrej Exquisite",
  "locality": "Koregaon Park",
  "pincode": "411001",
  "address": "Koregaon Park, Pune",
  "minPrice": 80000000,        // ₹8 Crore
  "maxPrice": 200000000,       // ₹20 Crore
  "pricePerSqft": 10000,
  "totalUnits": 320,
  "availableUnits": 320
}
```

---

## 🔗 How to Get Real Data

### Option 1: Use reale.in API (Recommended)
✅ **Free** | ✅ **Real Data** | ✅ **13,000+ Projects**

**URL**: https://reale.in/api/v1/projects

**Parameters:**
```
district=pune
limit=100
sortBy=newest
```

**Response:**
```json
{
  "projects": [
    {
      "id": "...",
      "name": "...",
      "locality": "...",
      "minPrice": "...",
      "maxPrice": "..."
    }
  ]
}
```

---

### Option 2: Use MahaRERA Official API
📌 **Official Real Estate Regulatory Authority**

**URL**: https://rera.maharashtra.gov.in/ (requires registration)

**Benefits:**
- Official data
- Real-time updates
- Legal compliance

---

### Option 3: Add Your Own Database
💾 **Store custom project data**

```python
import sqlite3

# Create database
conn = sqlite3.connect("projects.db")
cursor = conn.cursor()

# Create table
cursor.execute("""
CREATE TABLE projects (
    id TEXT PRIMARY KEY,
    name TEXT,
    locality TEXT,
    pincode TEXT,
    minPrice INTEGER,
    maxPrice INTEGER
)
""")

# Add data
cursor.execute("""
INSERT INTO projects VALUES
('1', 'My Project', 'Hinjewadi', '411057', 50000000, 150000000)
""")
```

---

## 📊 Data Fields Explained

| Field | Example | Description |
|-------|---------|-------------|
| `id` | "1" | Unique project ID |
| `reraNumber` | "MH-REG-001" | RERA registration number |
| `name` | "Prestige Lakeside" | Project name |
| `locality` | "Hinjewadi" | Area/neighborhood |
| `pincode` | "411057" | Postal code |
| `minPrice` | 50000000 | Starting price (₹5 Crore) |
| `maxPrice` | 150000000 | Highest price (₹15 Crore) |
| `pricePerSqft` | 8500 | Cost per square foot |
| `totalUnits` | 500 | Total apartments |
| `availableUnits` | 450 | Still available |
| `status` | "registered" | RERA status |
| `category` | "new_launch" | Type (new_launch, under_construction, completed) |
| `type` | "residential" | Property type |
| `lat`, `lng` | 18.5912, 73.7651 | GPS coordinates |
| `completionDate` | "2026-12-31" | Expected completion |

---

## ⚙️ Current Configuration

**In Your App:**
```python
# Automatic selection:
1. Try reale.in API first
2. If API fails → Use sample data
3. Cache results for 1 hour (ttl=3600)
```

**Cache:**
- ✅ Faster loading (no network calls)
- ✅ Saves API quota
- ✅ Works offline (sample data)

---

## 🚀 To Use REAL Data Instead of Sample:

**Currently:** App shows demo data by default

**To switch to live reale.in:**

Option A: Modify the app to call API first:
```python
df = fetch_projects_from_api("pune", 100)  # Try live
if df.empty:
    df = get_sample_data()  # Fallback to sample
```

Option B: Add a toggle in sidebar:
```python
data_source = st.radio("Data Source", ["Live API", "Sample Data"])
if data_source == "Live API":
    df = fetch_projects_from_api()
else:
    df = get_sample_data()
```

---

## 📌 Summary

| Aspect | Details |
|--------|---------|
| **Primary Source** | reale.in API (13,000+ real projects) |
| **Fallback Source** | Sample data in app (demo projects) |
| **Data Type** | RERA-registered residential projects |
| **Location** | Pune, Maharashtra |
| **Update Frequency** | 1-hour cache |
| **Cost** | FREE (open data) |
| **License** | CC BY 4.0 |

---

**Want to add your own data?** Let me know! I can help you:
1. Connect to a real estate database
2. Create a custom admin panel
3. Add project upload feature
4. Connect to MahaRERA official API

