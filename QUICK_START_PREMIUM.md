# 🚀 Quick Start - Premium Edition

## ⚡ 5 Minute Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the App
```bash
streamlit run streamlit_app.py
```

The app will open at `http://localhost:8501`

---

## 🎯 Key Features at a Glance

### Left Sidebar
- **Search by Location**: Browse by city/locality
- **Search by Pincode**: Direct pincode search
- **Filters**: Status, Price, Property Type
- **Sort Options**: Newest, Price, Availability
- **Display Options**: Choose projects per page

### Main Area
- **Top Metrics**: Quick stats overview
- **Project Cards**: Beautiful project display with:
  - Project image
  - Builder info
  - Price range
  - Availability
  - Completion timeline
- **Floor Plans**: Interactive floor plan grid
  - View floor layouts
  - Generate AI images
- **Detailed Info**: Expandable RERA details

### Tabs
- 🏘️ **Projects**: Browse all projects
- 📊 **Statistics**: Market statistics
- 🗺️ **Map**: Location map view
- ℹ️ **About**: App information

---

## 🔍 How to Search

### Method 1: By Locality
1. Click "By Location" tab in sidebar
2. Select locality from dropdown
3. Projects filter automatically

### Method 2: By Pincode
1. Click "By Pincode" tab in sidebar
2. Enter pincode (e.g., 411057)
3. See reference pincodes if unsure
4. Projects filter to that pincode

### Method 3: Combined Filters
1. Select locality
2. Set price range (0-50 Crores)
3. Choose project status
4. Pick property type
5. All filters work together

---

## 💎 Premium Features

### Floor Plans
- Each project shows available floor plans (1BHK to 4BHK)
- Click "🎨 Generate AI Image" to create floor plan visualization
- Hover over cards for smooth animations

### AI Image Generation (Coming Soon)
When configured:
- Automatically creates floor plan images
- Professional architectural rendering
- Customized to each project

### Luxury Design
- Premium color scheme (Gold & Dark Navy)
- Smooth animations
- Professional typography
- Responsive on all devices

---

## ⚙️ Configuration

### Enable AI Images (Optional)
1. Get API key from [OpenAI](https://platform.openai.com)
2. Create `.streamlit/secrets.toml`:
```toml
[openai]
api_key = "sk-your-key-here"
```
3. Restart app - AI buttons now work!

### Customize Filters
Edit sidebar section (~line 515):
```python
# Add new locality
localities = ["All Localities", "Your City", ...]

# Add new price ranges
st.sidebar.slider("Price", min_value=0, max_value=100)
```

### Add More Projects
Edit `get_sample_data()` function (~line 390):
```python
{
    "id": "new_id",
    "name": "Your Project",
    "locality": "Your Locality",
    "pincode": "411XXX",
    # ... other fields
}
```

---

## 📊 Sample Data Included

The app comes with 5 premium projects:
1. **Prestige Lakeside Towers** - Hinjewadi, New Launch
2. **Godrej Exquisite** - Koregaon Park, Coming Soon
3. **Brigade Orchards** - Viman Nagar, Under Construction
4. **SP Joyville** - Bavdhan, Ready Possession
5. **Lodha Meridian** - Camp, New Launch

Each includes:
- Full project details
- Multiple floor plans
- Price information
- Completion timeline
- Availability status

---

## 🎨 Customization

### Change Colors
Edit CSS (~line 50-150):
```css
/* Gold color */
#d4af37 → Your color

/* Dark navy */
#1a1a2e → Your color
```

### Change Project Per Page
Sidebar slider (default 12):
```python
results_per_page = st.sidebar.slider("Projects per page", 5, 50, 12)
```

### Change Floor Plans
Edit `get_ai_floor_plans()` (~line 330):
```python
"5bhk": {
    "name": "5+ BHK",
    "sqft": "2500-3500",
    "rooms": "5+ Beds, 4+ Baths, ...",
}
```

---

## 🐛 Troubleshooting

### App Won't Start
```bash
# Check Python version (3.8+)
python --version

# Reinstall dependencies
pip install --upgrade -r requirements.txt

# Run with debug
streamlit run streamlit_app.py --logger.level=debug
```

### Filters Not Working
1. Check data format in `get_sample_data()`
2. Verify pincode values match filter input
3. Check browser console for errors

### AI Images Not Generating
1. Verify `.streamlit/secrets.toml` exists
2. Check API key is correct
3. Verify OpenAI account has credits
4. Check API rate limits

---

## 📱 Mobile Experience

✅ Fully responsive design
✅ Touch-friendly buttons
✅ Optimized for all screen sizes
✅ Fast loading on mobile data

---

## 🔄 Deployment

### Deploy to Streamlit Cloud (Free)
1. Push code to GitHub
2. Visit [share.streamlit.io](https://share.streamlit.io)
3. Connect GitHub repo
4. Add secrets in deployment settings
5. Done! App is live

### Deploy to Docker
```bash
# Build image
docker build -t pune-real-estate .

# Run container
docker run -p 8501:8501 pune-real-estate
```

---

## 📚 Learn More

- 📖 [PREMIUM_FEATURES.md](./PREMIUM_FEATURES.md) - Detailed feature guide
- 🤖 [AI_INTEGRATION_GUIDE.md](./AI_INTEGRATION_GUIDE.md) - AI setup guide
- 🏗️ [ARCHITECTURE.md](./ARCHITECTURE.md) - Technical architecture
- 📝 [README.md](./README.md) - Full documentation

---

## 🎓 Next Steps

1. ✅ Run the app locally
2. ✅ Explore all features
3. ✅ Try different filters
4. ✅ Check out AI integration
5. ✅ Customize for your needs
6. ✅ Deploy to production

---

## 💬 Support

- 📧 Email: support@punerealestate.in
- 🐛 Issues: GitHub Issues
- 💡 Suggestions: GitHub Discussions

---

**Version**: 2.0 Premium Edition
**Last Updated**: 2026-12-23
**Status**: ✅ Ready for Production
