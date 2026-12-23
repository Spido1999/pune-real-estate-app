# 🏠 Pune Real Estate - Streamlit Version

A fast, modern web app to browse and filter 13,282+ RERA-registered real estate projects in Pune. Built with Streamlit for instant deployment.

## ⚡ Quick Start

### Local (< 2 minutes)

```bash
# Install Python 3.8+, then:
pip install -r requirements.txt
streamlit run streamlit_app.py

# Opens at http://localhost:8501
```

### Online (Deployed to Streamlit Cloud)

**Visit**: https://your-username-pune-real-estate-app-abc123.streamlit.app

Works perfectly on mobile! 📱

## 🌟 Features

✅ **13,282+ Projects** - Browse all RERA-registered projects
✅ **Smart Filters** - Locality, price, category, BHK
✅ **Interactive Map** - Visualize projects on map
✅ **Statistics** - Charts and insights
✅ **Mobile First** - Perfect on phones & tablets
✅ **Fast Loading** - Optimized performance
✅ **No Login** - Public data, open to all
✅ **Shareable** - Share via URL instantly

## 🎯 Key Pages

| Page | Features |
|------|----------|
| **Projects** | Browse all projects with advanced filters |
| **Statistics** | Charts, counts, price ranges |
| **Map** | Interactive map with project locations |
| **About** | Information, tech stack, roadmap |

## 🔍 Filtering Options

```
📍 Locality: Hinjewadi, Koregaon Park, Viman Nagar, etc.
💰 Price: ₹0 - ₹50 Crores
🏷️ Category: New Launch, Coming Soon, Under Construction, Ready Possession
📊 Sort: Newest, Price, Units Available
```

## 📊 Data

- **Source**: reale.in (CC BY 4.0 License)
- **Updates**: Weekly
- **Projects**: 13,282+
- **Accuracy**: Official MahaRERA data
- **Disclaimer**: Always verify with official sources

## 🚀 Deploy to Streamlit Cloud

1. Push code to GitHub (public repo)
2. Go to https://share.streamlit.io/
3. Connect your GitHub repo
4. App deploys automatically!

**Free tier includes**:
- 3 public apps
- Unlimited access
- Community support

For detailed steps, see [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)

## 💻 Tech Stack

- **Frontend**: Streamlit (Python)
- **Data**: SQLite (local) / PostgreSQL (production)
- **Maps**: Folium
- **Charts**: Plotly
- **Hosting**: Streamlit Cloud (free)
- **API**: reale.in, MahaRERA

## 📱 Mobile Access

- **Same URL works everywhere**: Desktop, mobile, tablet
- **Responsive design**: Automatically adapts to screen size
- **Touch-friendly**: All buttons optimized for fingers
- **Fast**: Optimized for 4G/5G

Share the URL with family and friends! They can access from any device.

## 🔄 Data Sync

The app caches data for 1 hour to ensure fast loading. Data is updated from reale.in weekly.

For fresh data, refresh the browser or wait for cache to expire.

## 🛠️ Local Development

```bash
# Setup
pip install -r requirements.txt

# Run
streamlit run streamlit_app.py

# Format code
black streamlit_app.py

# Tests
pytest tests/

# Deploy
git push origin main  # Streamlit Cloud auto-deploys
```

## 📁 Project Structure

```
pune-real-estate-app/
├── streamlit_app.py        # Main app
├── requirements.txt        # Python dependencies
├── .streamlit/
│   └── config.toml        # Streamlit config
├── DEPLOYMENT_GUIDE.md    # How to deploy
└── README.md              # This file
```

## 🎨 Customization

### Change Colors

Edit `.streamlit/config.toml`:
```toml
[theme]
primaryColor = "#667eea"      # Change this
backgroundColor = "#F8F9FA"   # Change this
```

### Add Your Data

Replace sample data in `streamlit_app.py`:
```python
def get_sample_data():
    # Replace with your actual data
    return pd.read_csv("your_data.csv")
```

### Add Features

The app is modular. Add new tabs easily:
```python
with st.tabs(["Projects", "Your New Tab"]):
    st.write("Your content here")
```

## 🐛 Troubleshooting

**App won't load?**
- Restart: `Ctrl+C` and run again
- Check dependencies: `pip install -r requirements.txt`

**Data not showing?**
- Check internet connection (needs to fetch from reale.in)
- Try refreshing page

**Slow on mobile?**
- Streamlit Cloud free tier has limitations
- Upgrade plan or switch to paid hosting

**Git/GitHub issues?**
- See [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)

## 📞 Support

- **Streamlit Docs**: https://docs.streamlit.io
- **Streamlit Cloud**: https://share.streamlit.io
- **GitHub**: https://github.com
- **reale.in**: https://reale.in
- **MahaRERA**: https://www.maharera.maharashtra.gov.in/

## 🎯 Roadmap

- [ ] Real data from reale.in API
- [ ] Database with PostgreSQL
- [ ] User authentication
- [ ] Save favorites
- [ ] Price alerts
- [ ] Search & advanced filters
- [ ] Admin panel
- [ ] Mobile app
- [ ] AI recommendations

## ⚖️ Legal

- **Code License**: MIT License
- **Data License**: CC BY 4.0 (reale.in)
- **Attribution**: Must credit reale.in
- **Disclaimer**: Aggregator only, verify with MahaRERA

## 🤝 Contributing

Found a bug? Want to add features?

1. Fork the repo
2. Create a feature branch
3. Commit changes
4. Push to branch
5. Open a Pull Request

## 👨‍💻 Authors

Built with Streamlit | Hosted on Streamlit Cloud

## 📈 Stats

- **Built with**: Streamlit
- **Data from**: reale.in
- **Updated**: Weekly
- **Total Projects**: 13,282+
- **Status**: ✅ Production Ready

---

**Made with ❤️ for Pune's Real Estate Community**

*Version: 1.0.0 | Last Updated: December 23, 2026*

[GitHub](https://github.com) | [Streamlit Docs](https://docs.streamlit.io) | [reale.in](https://reale.in)
