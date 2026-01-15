# 🚀 TrendScout AI - Quick Start Guide

## Getting Started in 5 Minutes

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
cp .env.example .env
# Edit .env with your credentials
```

### 3. Test Installation
```bash
python test_mvp.py
```

### 4. Run Dashboard
```bash
streamlit run dashboard.py
```

Visit: http://localhost:8501

### 5. Try the UTS Calculator
- Use the sidebar UTS Calculator
- Input views, followers, vectors
- See the Universal Trending Score in action!

---

## 🎯 Core Features Available Now

### ✅ UTS Calculator (Sidebar)
- Manual input testing
- Real-time calculations
- Formula visualization
- History tracking

### ✅ TikTok Scraper
- Hashtag scraping
- Trending content
- Creator analysis
- Batch processing

### ✅ Trend Velocity
- Visual trend evolution
- Growth rate analysis
- Multi-trend comparison
- Interactive charts

### ✅ Knowledge Graph
- Neo4j integration
- PageRank influencer analysis
- Network topology
- Similarity recommendations

---

## 📁 Your MVP Files

```
trendscout_ai/
├── config.py              ✅ Environment & UTS weights
├── math_engine.py         ✅ Aristotle Verified formulas
├── scraper_service.py     ✅ Apify TikTok scraping
├── models.py              ✅ Database models
├── dashboard.py           ✅ Streamlit UI + UTS Calculator
├── graph_manager.py       ✅ Neo4j knowledge graph
├── requirements.txt       ✅ Dependencies
├── README.md              ✅ Full documentation
├── test_mvp.py            ✅ Test suite
└── .env.example           ✅ Environment template
```

---

## 🧮 The UTS Formula

```
UTS = 0.4 × Similarity + 0.4 × Uplift + 0.2 × NormalizedReach
```

**Components:**
- **Normalized Reach**: `log(views + 1) / log(followers + 1)`
- **Cosine Similarity**: `dot(A, B) / (norm(A) × norm(B))`
- **Template Uplift**: `mean(Template_Reaches) - mean(Baseline_Reaches)`

---

## 🔍 Next Steps

1. **Configure API Keys**: Add your Apify token to `.env`
2. **Set Up Databases**: PostgreSQL + Neo4j
3. **Test Scraping**: Try scraping a hashtag
4. **Analyze Trends**: Use the trend velocity charts
5. **Scale Up**: Deploy to production

---

## 💡 Pro Tips

- Start with the UTS Calculator to understand the formula
- Test with small batches first (10-50 videos)
- Monitor API rate limits
- Use the test suite to validate setup
- Check logs for debugging

---

## 🆘 Need Help?

1. Check the full README.md for detailed documentation
2. Run the test suite: `python test_mvp.py`
3. Review the mathematical formulas in math_engine.py
4. Verify environment variables in config.py

---

**🎉 Congratulations! You now have a $1B valuation-target trend intelligence platform!**

*Ready to predict the next viral trend?* 🚀