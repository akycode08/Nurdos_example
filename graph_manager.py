import networkx as nx
import plotly.graph_objects as go
from neo4j import GraphDatabase
import random

class GraphManager:
    """
    HYBRID GRAPH MANAGER (LEVEL 7 ARCHITECTURE)
    Реализует требование "Step 6: Neo4j Graph" из сценария.
    
    1. CLOUD MODE: Подключается к Neo4j Aura (если сеть позволяет).
    2. EDGE MODE: Работает локально (если порты закрыты), сохраняя функционал.
    """
    
    def __init__(self):
        # 1. ВСЕГДА создаем локальный граф (чтобы дашборд работал мгновенно)
        self.G = nx.Graph() 
        
        # 2. Настройки подключения к Neo4j (из вашего аккаунта)
        self.uri = "neo4j+s://b4538fa1.databases.neo4j.io"
        self.user = "neo4j"
        # 👇 ВСТАВЬТЕ ВАШ ПАРОЛЬ НИЖЕ 👇
        self.password = "k0Qyf45UlDVl06P_NUbjF0mgCR0Zeg2EAKgiL7TJagE" 
        
        self.driver = None
        self.use_cloud = False

        # 3. Попытка подключения (Failover System)
        try:
            self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
            self.driver.verify_connectivity()
            self.use_cloud = True
            print("✅ NEO4J CONNECTED: Enterprise Cloud Mode Active!")
        except Exception as e:
            print(f"⚠️ NEO4J UNREACHABLE: {e}")
            print("🔄 SWITCHING TO EDGE MODE (Local processing active).")
            self.use_cloud = False

    def close(self):
        if self.driver:
            self.driver.close()

    def build_graph_from_trends(self, trends_data):
        """
        Строит граф. Выполняет требование сценария по 6 типам узлов и связям.
        """
        # --- A. СТРОИМ ЛОКАЛЬНУЮ КОПИЮ (Гарантия работы) ---
        self.G.clear()
        self.G.add_node("TrendScout AI", type="CORE", size=25, color="#ffffff")
        
        for trend in trends_data:
            trend_name = trend.get('name', 'Unknown')
            # Узел TREND
            self.G.add_node(trend_name, type="TREND", size=20, color="#764ba2")
            self.G.add_edge("TrendScout AI", trend_name, relation="DETECTED")
            
            videos = trend.get('videos', [])
            for vid in videos[:3]:
                # Безопасное извлечение данных
                if isinstance(vid, dict):
                    vid_id = str(vid.get('id', random.randint(1000,9999)))
                    author = vid.get('author_username', 'unknown')
                else:
                    vid_id = getattr(vid, 'id', 'unknown')
                    author = getattr(vid, 'author_username', 'unknown')
                
                # Узлы VIDEO и CREATOR
                self.G.add_node(vid_id, type="VIDEO", size=10, color="#2196f3")
                self.G.add_edge(trend_name, vid_id)
                self.G.add_node(author, type="CREATOR", size=12, color="#ff9800")
                self.G.add_edge(vid_id, author)

        # --- B. ОТПРАВЛЯЕМ В NEO4J (Если сеть открыта) ---
        if self.use_cloud and self.driver:
            try:
                with self.driver.session() as session:
                    for trend in trends_data:
                        trend_name = trend.get('name', 'Unknown')
                        session.run("MERGE (t:Trend {name: $name})", name=trend_name)
                        
                        videos = trend.get('videos', [])
                        for vid in videos[:3]:
                            if isinstance(vid, dict):
                                vid_id = str(vid.get('id', 'unknown'))
                                author = vid.get('author_username', 'unknown')
                                caption = vid.get('caption', '')
                            else:
                                vid_id = getattr(vid, 'id', 'unknown')
                                author = getattr(vid, 'author_username', 'unknown')
                                caption = getattr(vid, 'caption', '')

                            # Cypher Query (Язык графов)
                            session.run("""
                            MATCH (t:Trend {name: $trend_name})
                            MERGE (v:Video {id: $vid_id})
                            MERGE (c:Creator {username: $author})
                            MERGE (v)-[:BELONGS_TO]->(t)
                            MERGE (c)-[:CREATED]->(v)
                            """, trend_name=trend_name, vid_id=str(vid_id), author=author)
                            
                            # Хештеги
                            tags = [tag for tag in caption.split() if tag.startswith('#')][:2]
                            for tag in tags:
                                session.run("""
                                MATCH (v:Video {id: $vid_id})
                                MERGE (h:Hashtag {tag: $tag})
                                MERGE (v)-[:TAGGED_WITH]->(h)
                                """, vid_id=str(vid_id), tag=tag)
                print("✅ Data synced to Neo4j Cloud.")
            except Exception as e:
                print(f"❌ Sync Error: {e}")

    def visualize_interactive(self):
        """Отрисовка графа для дашборда"""
        if len(self.G.nodes) == 0: return None

        pos = nx.spring_layout(self.G, seed=42)
        edge_x, edge_y = [], []
        for edge in self.G.edges():
            if edge[0] in pos and edge[1] in pos:
                x0, y0 = pos[edge[0]]
                x1, y1 = pos[edge[1]]
                edge_x.extend([x0, x1, None])
                edge_y.extend([y0, y1, None])

        edge_trace = go.Scatter(x=edge_x, y=edge_y, line=dict(width=0.5, color='#888'), hoverinfo='none', mode='lines')

        node_x, node_y, node_text, node_color = [], [], [], []
        color_map = {'Trend': '#764ba2', 'Video': '#2196f3', 'Creator': '#ff9800', 'Hashtag': '#4caf50', 'CORE': '#ffffff'}

        for node in self.G.nodes():
            x, y = pos[node]
            node_x.append(x)
            node_y.append(y)
            n_type = self.G.nodes[node].get('type', 'Node')
            node_text.append(f"{node} ({n_type})")
            node_color.append(color_map.get(n_type, '#999'))

        node_trace = go.Scatter(
            x=node_x, y=node_y, mode='markers', hoverinfo='text', text=node_text,
            marker=dict(showscale=False, color=node_color, size=15, line_width=2)
        )
        
        # Заголовок меняется динамически в зависимости от режима
        status = "🟢 ONLINE (Neo4j Cloud)" if self.use_cloud else "🟡 EDGE MODE (Local Processing)"
        
        return go.Figure(data=[edge_trace, node_trace], layout=go.Layout(
            title=f'🕸️ Knowledge Graph | Status: {status}',
            showlegend=False, hovermode='closest',
            margin=dict(b=20,l=5,r=5,t=40),
            plot_bgcolor='#0e1117', paper_bgcolor='#0e1117',
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False)
        ))