# TrendScout AI MVP - File Structure

## Core Architecture Files
- `config.py` - Environment variables and UTS weights configuration
- `math_engine.py` - Aristotle Verified mathematical formulas (UTS, Normalized Reach, Cosine Similarity, Uplift)
- `scraper_service.py` - ApifyManager class for TikTok data ingestion
- `models.py` - SQLAlchemy + Pydantic data models with pgvector support
- `dashboard.py` - Streamlit MVP dashboard with UTS Calculator
- `graph_manager.py` - Neo4j knowledge graph operations

## Project Structure
```
trendscout_ai/
├── config.py
├── math_engine.py
├── scraper_service.py
├── models.py
├── dashboard.py
├── graph_manager.py
├── requirements.txt
└── README.md
```

## Key Components Implemented
1. **Level 1 (Ingestion)**: Apify integration with clockworks/tiktok-scraper
2. **Level 2 (Processing)**: CLIP embedding generation (512-dim vectors)
3. **Level 3 (Knowledge Graph)**: Neo4j nodes and relationships
4. **Level 6 (API)**: FastAPI endpoints integration
5. **Mathematical Core**: UTS formula with verified components
```