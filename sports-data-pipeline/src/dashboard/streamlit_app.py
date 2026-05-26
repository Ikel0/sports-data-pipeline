import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models.player_similarity import PlayerSimilarityRecommender
from src.models.content_recommender import ContentRecommender

# Configuration de la page
st.set_page_config(
    page_title="Sports Analytics Dashboard",
    page_icon="🏀⚽",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Style CSS personnalisé
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        padding: 1rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1rem;
        border-radius: 1rem;
        color: white;
    }
    .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        padding: 0.5rem 1rem;
        border-radius: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)

# Sidebar navigation
st.sidebar.image("https://via.placeholder.com/300x100?text=Sports+Analytics", use_column_width=True)
st.sidebar.title("Navigation")
page = st.sidebar.radio(
    "Choose a module",
    ["🏠 Home", "🔍 Player Similarity", "🎯 Content Recommendations", 
     "📊 Team Performance", "📈 Season Trends", "🏆 Player Comparison", "📉 Advanced Stats"]
)

# Charger les données (simulées pour l'exemple)
@st.cache_data
def load_player_data():
    """Charge les données des joueurs"""
    # Données simulées - à remplacer par connexion Snowflake
    np.random.seed(42)
    n_players = 50
    
    data = {
        'player_id': range(1, n_players + 1),
        'player_name': [f"Player {i}" for i in range(1, n_players + 1)],
        'team': np.random.choice(['Lakers', 'Warriors', 'Celtics', 'Bulls', 'Heat'], n_players),
        'position': np.random.choice(['PG', 'SG', 'SF', 'PF', 'C'], n_players),
        'points_per_game': np.random.normal(15, 8, n_players),
        'rebounds_per_game': np.random.normal(6, 3, n_players),
        'assists_per_game': np.random.normal(4, 3, n_players),
        'steals_per_game': np.random.normal(1.2, 0.5, n_players),
        'blocks_per_game': np.random.normal(0.8, 0.6, n_players),
        'field_goal_pct': np.random.normal(0.45, 0.08, n_players),
        'three_point_pct': np.random.normal(0.36, 0.07, n_players),
        'games_played': np.random.randint(40, 82, n_players)
    }
    
    df = pd.DataFrame(data)
    # Ajouter rating d'efficacité
    df['efficiency_rating'] = (df['points_per_game'] + df['rebounds_per_game'] + 
                                 df['assists_per_game'] + df['steals_per_game'] + 
                                 df['blocks_per_game'] - (20 - df['field_goal_pct']*30))
    return df

@st.cache_data
def load_team_data():
    """Charge les données des équipes"""
    teams = ['Lakers', 'Warriors', 'Celtics', 'Bulls', 'Heat', 'Nets', 'Suns', 'Bucks']
    np.random.seed(42)
    
    data = {
        'team': teams,
        'wins': np.random.randint(30, 65, len(teams)),
        'losses': np.random.randint(20, 52, len(teams)),
        'points_scored': np.random.normal(110, 8, len(teams)),
        'points_conceded': np.random.normal(108, 7, len(teams)),
        'offensive_rating': np.random.normal(112, 5, len(teams)),
        'defensive_rating': np.random.normal(109, 4, len(teams))
    }
    
    return pd.DataFrame(data)

# Initialiser les modèles
@st.cache_resource
def init_models():
    player_data = load_player_data()
    player_model = PlayerSimilarityRecommender(n_clusters=5)
    player_model.fit(player_data)
    
    # Content recommender avec données simulées
    content_data = pd.DataFrame({
        'content_id': range(1, 101),
        'title': [f"Article {i}: Best moments of the season" for i in range(1, 101)],
        'description': [f"Description of content {i}" for i in range(1, 101)],
        'sport': ['basketball'] * 50 + ['football'] * 50,
        'team': np.random.choice(['Lakers', 'Warriors', 'Celtics', 'Lions', 'Eagles'], 100),
        'tags': ['sports, highlights, analysis'] * 100
    })
    content_model = ContentRecommender()
    content_model.fit_content(content_data)
    
    return player_model, content_model

player_model, content_model = init_models()

# Page Home
if page == "🏠 Home":
    st.markdown('<div class="main-header">🏀⚽ Sports Analytics Dashboard</div>', unsafe_allow_html=True)
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Players", len(load_player_data()), delta="+12 this season")
    with col2:
        st.metric("Teams Analyzed", len(load_team_data()), delta="+2")
    with col3:
        st.metric("ML Models Active", 2, delta="Player Similarity + Content Rec")
    with col4:
        st.metric("Data Sources", 3, delta="APIs + S3 + Snowflake")
    
    st.markdown("---")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 Quick Stats")
        player_df = load_player_data()
        top_scorers = player_df.nlargest(5, 'points_per_game')[['player_name', 'team', 'points_per_game']]
        st.dataframe(top_scorers, use_container_width=True)
    
    with col2:
        st.subheader("🏆 Top Teams by Wins")
        team_df = load_team_data()
        fig = px.bar(team_df.nlargest(5, 'wins'), x='team', y='wins', title="Best Teams")
        st.plotly_chart(fig, use_container_width=True)

# Page Player Similarity
elif page == "🔍 Player Similarity":
    st.header("🔍 Find Similar Players")
    st.markdown("Discover players with similar playing styles based on advanced statistics")
    
    player_df = load_player_data()
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        selected_player = st.selectbox(
            "Select a player",
            options=player_df['player_name'].tolist(),
            help="Choose a player to find similar ones"
        )
        
        top_n = st.slider("Number of recommendations", min_value=3, max_value=15, value=5)
        
        if st.button("🔍 Find Similar Players", type="primary"):
            with st.spinner("Finding similar players..."):
                recommendations = player_model.recommend_by_name(selected_player, top_n=top_n)
                
                if not recommendations.empty:
                    st.success(f"Found {len(recommendations)} similar players!")
                    
                    for _, row in recommendations.iterrows():
                        with st.container():
                            col_a, col_b, col_c = st.columns([3, 1, 1])
                            with col_a:
                                st.write(f"**{row['player_name']}**")
                            with col_b:
                                st.write(f"Team: {row['team']}")
                            with col_c:
                                st.write(f"Similarity: {row['similarity_score']:.1%}")
                            st.progress(row['similarity_score'])
                            st.markdown("---")
    
    with col2:
        st.subheader("Player Statistics")
        player_stats = player_df[player_df['player_name'] == selected_player].iloc[0]
        
        metrics = ['points_per_game', 'assists_per_game', 'rebounds_per_game', 
                   'steals_per_game', 'blocks_per_game', 'field_goal_pct']
        metric_labels = ['Points', 'Assists', 'Rebounds', 'Steals', 'Blocks', 'FG%']
        
        fig = go.Figure(data=[
            go.Bar(x=metric_labels, y=[player_stats[m] for m in metrics],
                   marker_color='lightslategray',
                   text=[f'{player_stats[m]:.1f}' for m in metrics],
                   textposition='auto')
        ])
        fig.update_layout(title=f"{selected_player} - Key Statistics", height=400)
        st.plotly_chart(fig, use_container_width=True)

# Page Content Recommendations
elif page == "🎯 Content Recommendations":
    st.header("🎯 Personalized Content Feed")
    st.markdown("Get personalized content recommendations based on your interests")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        user_id = st.text_input("User ID", value="user_123", help="Enter your user ID")
        
        st.subheader("Your Preferences")
        
        # Simuler des interactions utilisateur
        if st.button("👍 Like Basketball Content"):
            content_model.update_user_profile(user_id, content_id=1, interaction_type='like')
            st.success("Preference updated!")
        
        if st.button("⚽ Like Football Content"):
            content_model.update_user_profile(user_id, content_id=51, interaction_type='like')
            st.success("Preference updated!")
        
        n_recs = st.slider("Number of recommendations", 5, 20, 10)
        
        # Afficher les insights utilisateur
        insights = content_model.get_user_insights(user_id)
        if insights.get('has_data'):
            st.subheader("📊 Your Profile")
            st.write(f"Total views: {insights['total_views']}")
            st.write(f"Engagement score: {insights['engagement_score']:.2f}")
            if insights['top_sports']:
                st.write("Top sports:", ", ".join(insights['top_sports'].keys()))
    
    with col2:
        if st.button("Get Recommendations", type="primary", use_container_width=True):
            with st.spinner("Generating personalized recommendations..."):
                recommendations = content_model.recommend(user_id, n_recommendations=n_recs)
                
                if not recommendations.empty:
                    for _, row in recommendations.iterrows():
                        with st.container():
                            st.markdown(f"### 📝 {row['title']}")
                            st.write(f"Sport: {row.get('sport', 'N/A')} | Team: {row.get('team', 'N/A')}")
                            if 'score' in row:
                                st.write(f"Relevance score: {row['score']:.1%}")
                            st.button(f"Read more →", key=f"btn_{row['content_id']}")
                            st.markdown("---")
                else:
                    st.info("No recommendations yet. Interact with content to get personalized suggestions!")

# Page Team Performance
elif page == "📊 Team Performance":
    st.header("📊 Team Performance Dashboard")
    
    team_df = load_team_data()
    
    col1, col2 = st.columns(2)
    
    with col1:
        selected_team = st.selectbox("Select Team", team_df['team'].tolist())
    
    with col2:
        metric = st.selectbox("Metric", ['wins', 'points_scored', 'offensive_rating', 'defensive_rating'])
    
    # Team comparison chart
    fig = px.bar(team_df, x='team', y=metric, title=f"Team Comparison - {metric.replace('_', ' ').title()}",
                 color=metric, color_continuous_scale='Viridis')
    st.plotly_chart(fig, use_container_width=True)
    
    # Team details
    team_stats = team_df[team_df['team'] == selected_team].iloc[0]
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Wins", team_stats['wins'])
    with col2:
        st.metric("Losses", team_stats['losses'])
    with col3:
        st.metric("Win Rate", f"{team_stats['wins']/(team_stats['wins']+team_stats['losses']):.1%}")
    with col4:
        st.metric("Points/Game", f"{team_stats['points_scored']:.1f}")
    
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Offensive vs Defensive Rating")
        fig = go.Figure(data=[
            go.Bar(name='Offensive', x=[selected_team], y=[team_stats['offensive_rating']]),
            go.Bar(name='Defensive', x=[selected_team], y=[team_stats['defensive_rating']])
        ])
        fig.update_layout(barmode='group', height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Team Strengths")
        strengths = {
            'Scoring': team_stats['points_scored'] > team_df['points_scored'].median(),
            'Defense': team_stats['points_conceded'] < team_df['points_conceded'].median(),
            'Offensive Rating': team_stats['offensive_rating'] > team_df['offensive_rating'].median(),
        }
        for strength, is_true in strengths.items():
            st.write(f"{'✅' if is_true else '❌'} {strength}")

# Page Season Trends
elif page == "📈 Season Trends":
    st.header("📈 Season Performance Trends")
    
    # Simuler des données de tendances
    dates = pd.date_range(start='2024-10-01', end='2025-04-01', freq='W')
    teams = ['Lakers', 'Warriors', 'Celtics', 'Bulls']
    
    trend_data = []
    for team in teams:
        base_score = np.random.normal(105, 10)
        trend = np.random.normal(0, 2, len(dates)).cumsum()
        scores = base_score + trend
        for date, score in zip(dates, scores):
            trend_data.append({'date': date, 'team': team, 'points': score})
    
    trend_df = pd.DataFrame(trend_data)
    
    selected_teams = st.multiselect("Select teams to compare", teams, default=teams[:2])
    
    fig = px.line(trend_df[trend_df['team'].isin(selected_teams)], 
                  x='date', y='points', color='team',
                  title="Points per Game Trend Over Season")
    fig.update_layout(xaxis_title="Date", yaxis_title="Points per Game", height=500)
    st.plotly_chart(fig, use_container_width=True)
    
    # Moving average
    st.subheader("7-Game Moving Average")
    for team in selected_teams:
        team_data = trend_df[trend_df['team'] == team].copy()
        team_data['MA7'] = team_data['points'].rolling(window=7).mean()
        fig = px.line(team_data, x='date', y=['points', 'MA7'], title=f"{team} - Trend with Moving Average")
        st.plotly_chart(fig, use_container_width=True)

# Page Player Comparison
elif page == "🏆 Player Comparison":
    st.header("🏆 Player Comparison")
    
    player_df = load_player_data()
    
    col1, col2 = st.columns(2)
    
    with col1:
        player1 = st.selectbox("Select Player 1", player_df['player_name'].tolist(), key='p1')
    with col2:
        player2 = st.selectbox("Select Player 2", player_df['player_name'].tolist(), key='p2')
    
    if player1 and player2:
        stats1 = player_df[player_df['player_name'] == player1].iloc[0]
        stats2 = player_df[player_df['player_name'] == player2].iloc[0]
        
        metrics = ['points_per_game', 'assists_per_game', 'rebounds_per_game', 
                   'steals_per_game', 'blocks_per_game', 'field_goal_pct', 'three_point_pct']
        metric_labels = ['Points', 'Assists', 'Rebounds', 'Steals', 'Blocks', 'FG%', '3P%']
        
        fig = go.Figure()
        fig.add_trace(go.Bar(name=player1, x=metric_labels, y=[stats1[m] for m in metrics]))
        fig.add_trace(go.Bar(name=player2, x=metric_labels, y=[stats2[m] for m in metrics]))
        fig.update_layout(barmode='group', title=f"{player1} vs {player2}", height=500)
        st.plotly_chart(fig, use_container_width=True)
        
        # Difference card
        diff_points = stats1['points_per_game'] - stats2['points_per_game']
        st.metric("Points Difference", f"{diff_points:+.1f}", 
                  delta_color="normal" if diff_points > 0 else "inverse")

# Page Advanced Stats
elif page == "📉 Advanced Stats":
    st.header("📉 Advanced Analytics")
    
    player_df = load_player_data()
    
    # Correlation matrix
    st.subheader("Feature Correlation Matrix")
    numeric_cols = ['points_per_game', 'assists_per_game', 'rebounds_per_game', 
                    'steals_per_game', 'blocks_per_game', 'field_goal_pct', 'efficiency_rating']
    
    corr_matrix = player_df[numeric_cols].corr()
    
    fig = px.imshow(corr_matrix, text_auto=True, aspect="auto",
                    title="Correlation Between Statistics")
    st.plotly_chart(fig, use_container_width=True)
    
    # Player clustering visualization
    st.subheader("Player Clusters")
    from sklearn.decomposition import PCA
    
    pca = PCA(n_components=2)
    X_scaled = (player_df[numeric_cols] - player_df[numeric_cols].mean()) / player_df[numeric_cols].std()
    pca_result = pca.fit_transform(X_scaled)
    
    fig = px.scatter(x=pca_result[:, 0], y=pca_result[:, 1],
                     text=player_df['player_name'],
                     title="Player Similarity Map (PCA Projection)",
                     labels={'x': 'PC1', 'y': 'PC2'})
    fig.update_traces(textposition='top center')
    st.plotly_chart(fig, use_container_width=True)
    
    # Efficiency rating distribution
    st.subheader("Efficiency Rating Distribution")
    fig = px.histogram(player_df, x='efficiency_rating', nbins=30,
                       title="Distribution of Player Efficiency Ratings",
                       color_discrete_sequence=['indianred'])
    fig.add_vline(x=player_df['efficiency_rating'].mean(), line_dash="dash", line_color="green",
                  annotation_text=f"Mean: {player_df['efficiency_rating'].mean():.1f}")
    st.plotly_chart(fig, use_container_width=True)

st.markdown("---")
st.markdown("Built with ❤️ using Streamlit | Data Pipeline: Airflow → S3 → Snowflake")