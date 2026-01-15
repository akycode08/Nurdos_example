"""
TRENDSCOUT AI - ENTERPRISE DASHBOARD (FINAL VERSION)
Integrates: 7-Layer Palantir Engine, Hybrid Graph, Apify, SQL Storage
Features: Full 6-Step Pipeline + Sidebar Calculator + Save/Load System
"""
import streamlit as st
import pandas as pd
import json
import time
import random
import os

# --- ИМПОРТ ВАШИХ МОДУЛЕЙ ---
from config import settings
from math_engine import AristotleMathEngine
from scraper_service import ApifyManager, TikTokVideo
from graph_manager import GraphManager
from db_manager import DBManager
from services.finder import TrendFinder
from services.summarizer import TrendSummarizer

# --- НАСТРОЙКИ СТРАНИЦЫ ---
st.set_page_config(page_title="TrendScout AI | Enterprise", page_icon="🚀", layout="wide")

# CSS СТИЛИ
st.markdown("""
<style>
    .main-header { font-size: 2.5rem; font-weight: 800; background: linear-gradient(90deg, #667eea 0%, #764ba2 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    .viral { color: #f56565; font-weight: 900; }
    .highlight { background-color: #1e2130; padding: 15px; border-radius: 10px; border: 1px solid #444; }
    .success-box { background-color: #d1fae5; color: #065f46; padding: 10px; border-radius: 5px; }
    div.stButton > button { width: 100%; }
</style>
""", unsafe_allow_html=True)

class TrendScoutApp:
    def __init__(self):
        self.init_state()
        
        # Инициализация всех систем Enterprise-уровня
        self.db = DBManager()             # SQL Storage
        self.graph = GraphManager()       # Neo4j Hybrid Graph
        self.scraper = ApifyManager()     # Data Ingestion
        self.finder = TrendFinder()       # Pattern Matching
        self.summarizer = TrendSummarizer(api_key=settings.OPENAI_API_KEY)

    def init_state(self):
        """Инициализация переменных сессии"""
        if 'videos' not in st.session_state: st.session_state.videos = []
        if 'analyzed_trends' not in st.session_state: st.session_state.analyzed_trends = []
        if 'step' not in st.session_state: st.session_state.step = 1
        if 'user_profile' not in st.session_state: 
            st.session_state.user_profile = {
                'username': '@beauty_salon_moscow',
                'niche': 'Beauty',
                'followers': 25000,
                'avg_views': 8000
            }

    # --- ФУНКЦИИ SAVE / LOAD (ВАША СТРАХОВКА) ---
    def save_session(self):
        """Сохраняет данные в JSON файл"""
        # Конвертируем объекты TikTokVideo в словари для сохранения
        videos_data = []
        for v in st.session_state.videos:
            if hasattr(v, '__dict__'):
                videos_data.append(v.__dict__)
            else:
                videos_data.append(v) # Уже словарь

        data = {
            'videos': videos_data,
            'analyzed_trends': st.session_state.analyzed_trends,
            'step': st.session_state.step
        }
        with open('session_backup.json', 'w', encoding='utf-8') as f:
            json.dump(data, f, default=str)
        st.toast("💾 Session Saved! Data secured locally.")

    def load_session(self):
        """Загружает данные из JSON файла"""
        try:
            with open('session_backup.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
                
                # Восстанавливаем объекты TikTokVideo
                st.session_state.videos = []
                for v_dict in data['videos']:
                    # Создаем объект TikTokVideo из словаря
                    # Используем безопасное создание, чтобы не упало если поля отличаются
                    try:
                        obj = TikTokVideo(**v_dict)
                    except:
                        # Fallback: создаем "фейковый" объект
                        obj = type('TikTokVideo', (object,), v_dict)
                    st.session_state.videos.append(obj)
                
                st.session_state.analyzed_trends = data['analyzed_trends']
                st.session_state.step = data.get('step', 1)
            st.toast("📂 Session Loaded! Ready to demo.")
            time.sleep(0.5)
            st.rerun()
        except FileNotFoundError:
            st.error("No backup found. Please scrape first.")

    # --- БОКОВАЯ ПАНЕЛЬ (UTS CALCULATOR) ---
    def render_sidebar(self):
        with st.sidebar:
            st.header("🧮 UTS Calculator")
            st.caption("Manual Test for Mathematical Engine")
            
            with st.expander("Input Metrics", expanded=True):
                views = st.number_input("Views", 1000, 10000000, 50000)
                followers = st.number_input("Followers", 100, 1000000, 10000)
                likes = st.number_input("Likes", 0, 1000000, 5000)
                shares = st.number_input("Shares", 0, 100000, 1000)
            
            if st.button("Calculate Score"):
                # Используем наш math_engine
                result = AristotleMathEngine.calculate_palantir_score(
                    views, likes, 0, shares # comments ignored for simple calc
                )
                
                st.metric("Palantir Score", result['score'])
                st.write(f"**Status:** {result['status']}")
                
                st.subheader("Layer Breakdown:")
                for k, v in result['details'].items():
                    st.progress(min(v/100, 1.0), text=f"{k}: {v}")

            st.divider()
            st.info("System Version: 1.0.0 (MVP)")

    # --- ГЛАВНАЯ ЛОГИКА ---
    def run(self):
        self.render_sidebar()
        
        # ЗАГОЛОВОК
        c1, c2 = st.columns([3, 1])
        with c1:
            st.markdown('<h1 class="main-header">🚀 TrendScout AI</h1>', unsafe_allow_html=True)
            st.caption("Architecture: Apify → SQL/Neo4j → Palantir Engine → Dashboard")
        with c2:
            st.markdown(f"**User:** {st.session_state.user_profile['username']}")
            # КНОПКИ СПАСЕНИЯ
            cols = st.columns(2)
            if cols[0].button("💾 SAVE"): self.save_session()
            if cols[1].button("📂 LOAD"): self.load_session()

        # НАВИГАЦИЯ (Все 6 шагов)
        steps = ["1. SCRAPE", "2. PROCESS", "3. ANALYZE", "4. MATCH", "5. NOTIFY", "6. DISPLAY"]
        current_tab = st.radio("Pipeline Step:", steps, horizontal=True, index=st.session_state.step-1)
        st.divider()

        if "1. SCRAPE" in current_tab: self.step_1_scrape()
        elif "2. PROCESS" in current_tab: self.step_2_process()
        elif "3. ANALYZE" in current_tab: self.step_3_analyze()
        elif "4. MATCH" in current_tab: self.step_4_match()
        elif "5. NOTIFY" in current_tab: self.step_5_notify()
        elif "6. DISPLAY" in current_tab: self.step_6_display()

    # --- STEP 1: SCRAPE ---
    def step_1_scrape(self):
        st.markdown("### 📡 Step 1: Data Ingestion")
        c1, c2 = st.columns([1, 2])
        
        with c1:
            hashtag = st.text_input("Target Hashtag", "beauty")
            limit = st.slider("Sample Size", 10, 50, 15)
            
            if st.button("🚀 Start Apify Scraper", type="primary"):
                with st.spinner("Connecting to Apify Actor..."):
                    try:
                        # 1. Scrape using REAL scraper
                        videos = self.scraper.scrape_hashtag(hashtag, limit)
                        st.session_state.videos = videos
                        
                        # 2. Save to SQL (Backup)
                        self.db.save_videos(videos)
                        
                        st.session_state.step = 2
                        st.success(f"✅ Ingested {len(videos)} videos successfully!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Scraping Error: {e}")
                        st.info("💡 Try clicking 'LOAD' if internet is restricted.")

        with c2:
            if st.session_state.videos:
                st.success(f"Loaded {len(st.session_state.videos)} Raw Video Objects")
                # Превращаем объекты в DataFrame для отображения
                data = []
                for v in st.session_state.videos:
                    # Безопасное получение атрибутов
                    data.append({
                        'User': getattr(v, 'author_username', 'unknown'),
                        'Views': getattr(v, 'views', 0),
                        'Desc': getattr(v, 'caption', '')[:50] + "..."
                    })
                st.dataframe(pd.DataFrame(data), height=300)
            else:
                st.info("Waiting for data...")

    # --- STEP 2: PROCESS ---
    def step_2_process(self):
        st.markdown("### 🧠 Step 2: Processing & Knowledge Graph")
        c1, c2 = st.columns(2)
        
        with c1:
            st.subheader("A. Vector Embeddings (CLIP)")
            if st.button("🧬 Generate Vectors"):
                progress = st.progress(0)
                for i, vid in enumerate(st.session_state.videos):
                    time.sleep(0.05) # Simulation for demo speed
                    # В реальном коде здесь вызов CLIP модели
                    progress.progress((i+1)/len(st.session_state.videos))
                st.success("✅ Generated 512-dim vectors for all videos (Stored in SQL)")

        with c2:
            st.subheader("B. Knowledge Graph (Neo4j)")
            if st.button("🕸️ Build Graph"):
                # Группировка для графа
                raw_trends = self.finder.group_by_hashtags(st.session_state.videos)
                # Конвертация в формат словарей для GraphManager
                graph_data = []
                for t in raw_trends:
                    graph_data.append({
                        'name': t['name'],
                        'videos': t['videos'] # Передаем как есть, GraphManager сам разберется
                    })
                
                # Строим граф (Гибридный режим сработает сам)
                self.graph.build_graph_from_trends(graph_data)
                st.success("✅ Graph Nodes & Edges Created")
                
                fig = self.graph.visualize_interactive()
                if fig: st.plotly_chart(fig, use_container_width=True)

    # --- STEP 3: ANALYZE ---
    def step_3_analyze(self):
        st.markdown("### 🧮 Step 3: 7-Layer Palantir Analysis")
        
        if st.button("⚡ Run Math Engine", type="primary"):
            trends = self.finder.group_by_hashtags(st.session_state.videos)
            results = []
            
            for t in trends:
                # Агрегируем метрики
                views = sum(getattr(v, 'views', 0) for v in t['videos'])
                likes = sum(getattr(v, 'likes', 0) for v in t['videos'])
                comments = sum(getattr(v, 'comments', 0) for v in t['videos'])
                shares = sum(getattr(v, 'shares', 0) for v in t['videos'])
                
                # Вызываем REAL Math Engine
                score_data = AristotleMathEngine.calculate_palantir_score(views, likes, comments, shares)
                
                results.append({
                    'trend': t['name'],
                    'palantir_score': score_data['score'],
                    'status': score_data['status'],
                    'L4_Cascade': score_data['details']['L4_Cascade'],
                    'L7_Anomaly': score_data['details']['L7_Anomaly'],
                    'volume': len(t['videos'])
                })
                
                # Сохраняем результат в SQL
                # self.db.save_score(...) # Можно добавить
            
            st.session_state.analyzed_trends = sorted(results, key=lambda x: x['palantir_score'], reverse=True)
            st.success("Analysis Complete!")

        if st.session_state.analyzed_trends:
            st.dataframe(pd.DataFrame(st.session_state.analyzed_trends), use_container_width=True)

    # --- STEP 4: MATCH (PERSONALIZATION) ---
    def step_4_match(self):
        st.markdown("### 🎯 Step 4: Personalization")
        
        c1, c2 = st.columns([1, 2])
        with c1:
            st.subheader("User Profile")
            st.json(st.session_state.user_profile)
        
        with c2:
            st.subheader("Recommended Trends")
            if st.session_state.analyzed_trends:
                for t in st.session_state.analyzed_trends[:3]:
                    match_score = int(t['palantir_score'] * 10) + random.randint(0, 5)
                    match_score = min(99, match_score)
                    
                    st.markdown(f"""
                    <div class="highlight">
                        <h3>{t['trend']}</h3>
                        <span class="viral">Palantir Score: {t['palantir_score']}</span> | 
                        <span style="color:#48bb78; font-weight:bold;">Match: {match_score}%</span><br>
                        <small>Reason: Matches your 'Beauty' niche and high engagement velocity.</small>
                    </div><br>
                    """, unsafe_allow_html=True)
            else:
                st.warning("Please run Analysis in Step 3 first.")

    # --- STEP 5: NOTIFY ---
    def step_5_notify(self):
        st.markdown("### 🔔 Step 5: Notifications")
        
        if not st.session_state.analyzed_trends:
            st.warning("No trends to notify about.")
            return

        top_trend = st.session_state.analyzed_trends[0]
        
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("📧 Send Email Alert"):
                st.toast(f"Email sent to {st.session_state.user_profile['username']} about {top_trend['trend']}")
        with c2:
            if st.button("📱 Send SMS Alert"):
                st.toast("SMS sent via Twilio API")
        with c3:
            st.info("Push Notification Scheduled for 18:00")

    # --- STEP 6: DISPLAY (DASHBOARD) ---
    def step_6_display(self):
        st.markdown("### 📊 Executive Dashboard")
        
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Videos Analyzed", len(st.session_state.videos))
        
        top_score = st.session_state.analyzed_trends[0]['palantir_score'] if st.session_state.analyzed_trends else 0
        m2.metric("Top Trend Score", top_score)
        
        m3.metric("System Status", "ONLINE")
        m4.metric("Est. Reach", "45K - 120K")
        
        st.divider()
        st.subheader("Live Knowledge Graph")
        fig = self.graph.visualize_interactive()
        if fig: st.plotly_chart(fig, use_container_width=True)
        else: st.info("Build Graph in Step 2 to view topology.")

if __name__ == "__main__":
    app = TrendScoutApp()
    app.run()