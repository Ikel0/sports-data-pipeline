import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

st.set_page_config(page_title="Team Comparison", layout="wide")

st.title("🏆 Team Performance Comparison")

@st.cache_data
def load_team_data():
    """Charge les données des équipes"""
    np.random.seed(42)
    teams = ['Lakers', 'Warriors', 'Celtics', 'Bulls', 'Heat', 'Nets', 'Suns', 'Bucks', 
             'Nuggets', 'Mavericks', '76ers', 'Clippers', 'Hawks', 'Knicks', 'Raptors']
    
    data = {
        'team': teams,
        'wins': np.random.randint(30, 65, len(teams)),
        'losses': np.random.randint(20, 52, len(teams)),
        'points_scored': np.random.normal(112, 8, len(teams)),
        'points_conceded': np.random.normal(109, 7, len(teams)),
        'offensive_rating': np.random.normal(114, 5, len(teams)),
        'defensive_rating': np.random.normal(110, 4, len(teams)),
        'pace': np.random.normal(98, 3, len(teams)),
        'true_shooting_pct': np.random.normal(0.56, 0.03, len(teams)),
        'rebounds_per_game': np.random.normal(44, 3, len(teams)),
        'assists_per_game': np.random.normal(25, 4, len(teams))
    }
    return pd.DataFrame(data)

df = load_team_data()

# Sidebar filters
st.sidebar.header("Filters")
selected_teams = st.sidebar.multiselect(
    "Select Teams to Compare",
    options=df['team'].tolist(),
    default=df['team'].tolist()[:4]
)

metric = st.sidebar.selectbox(
    "Primary Metric",
    options=['wins', 'points_scored', 'offensive_rating', 'defensive_rating', 'pace', 'true_shooting_pct'],
    format_func=lambda x: x.replace('_', ' ').title()
)

# Main content
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader(f"Team Comparison - {metric.replace('_', ' ').title()}")
    
    filtered_df = df[df['team'].isin(selected_teams)]
    fig = px.bar(filtered_df, x='team', y=metric, 
                 color=metric, color_continuous_scale='Viridis',
                 text=metric,
                 title=f"{metric.replace('_', ' ').title()} by Team")
    fig.update_traces(texttemplate='%{text:.1f}', textposition='outside')
    fig.update_layout(height=500)
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("Radar Chart Comparison")
    
    if len(selected_teams) <= 2:
        categories = ['Offensive Rating', 'Defensive Rating', 'Pace', 'TS%', 'Rebounds', 'Assists']
        
        fig = go.Figure()
        
        for team in selected_teams[:2]:  # Max 2 teams for radar
            team_data = df[df['team'] == team].iloc[0]
            values = [
                team_data['offensive_rating'],
                team_data['defensive_rating'],
                team_data['pace'],
                team_data['true_shooting_pct'] * 100,
                team_data['rebounds_per_game'],
                team_data['assists_per_game']
            ]
            
            fig.add_trace(go.Scatterpolar(
                r=values,
                theta=categories,
                fill='toself',
                name=team
            ))
        
        fig.update_layout(
            polar=dict(
                radialaxis=dict(visible=True, range=[0, max(values) * 1.2])
            ),
            height=450,
            showlegend=True
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Select 1 or 2 teams to see radar chart comparison")

# Detailed stats table
st.subheader("Detailed Team Statistics")
st.dataframe(
    filtered_df[['team', 'wins', 'losses', 'points_scored', 'points_conceded', 
                 'offensive_rating', 'defensive_rating', 'pace', 'true_shooting_pct']]
    .round(2)
    .style.background_gradient(subset=['wins', 'points_scored'], cmap='Greens'),
    use_container_width=True
)

# Correlation heatmap
st.subheader("Team Statistics Correlation")
numeric_cols = ['wins', 'points_scored', 'points_conceded', 'offensive_rating', 
                'defensive_rating', 'pace', 'true_shooting_pct', 'rebounds_per_game']
corr_matrix = df[numeric_cols].corr()

fig = px.imshow(corr_matrix, text_auto=True, aspect='auto',
                title="Correlation Between Team Metrics",
                color_continuous_scale='RdBu_r')
st.plotly_chart(fig, use_container_width=True)

# Top teams by different metrics
st.subheader("🏅 League Leaders")
col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Best Record", f"{df.loc[df['wins'].idxmax(), 'team']}", 
              f"{df['wins'].max()} wins")
with col2:
    st.metric("Best Offense", f"{df.loc[df['points_scored'].idxmax(), 'team']}", 
              f"{df['points_scored'].max():.1f} PPG")
with col3:
    st.metric("Best Defense", f"{df.loc[df['points_conceded'].idxmin(), 'team']}", 
              f"{df['points_conceded'].min():.1f} PPG allowed")