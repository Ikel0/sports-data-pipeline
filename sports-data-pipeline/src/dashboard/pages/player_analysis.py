import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Player Analysis", layout="wide")

st.title("🔍 Player Deep Dive Analysis")

# Simulated data (à remplacer par vraie connexion)
@st.cache_data
def load_player_data():
    import numpy as np
    np.random.seed(42)
    n = 100
    return pd.DataFrame({
        'player_name': [f"Player {i}" for i in range(n)],
        'team': np.random.choice(['Lakers', 'Warriors', 'Celtics', 'Bulls'], n),
        'position': np.random.choice(['PG', 'SG', 'SF', 'PF', 'C'], n),
        'points': np.random.normal(15, 8, n),
        'assists': np.random.normal(4, 3, n),
        'rebounds': np.random.normal(6, 3, n),
        'minutes': np.random.normal(28, 6, n),
        'efficiency': np.random.normal(18, 7, n)
    })

df = load_player_data()

# Filters
col1, col2, col3 = st.columns(3)
with col1:
    selected_team = st.selectbox("Team", ['All'] + sorted(df['team'].unique()))
with col2:
    selected_position = st.selectbox("Position", ['All'] + sorted(df['position'].unique()))
with col3:
    min_minutes = st.slider("Min Minutes", 0, 40, 20)

# Filter data
filtered_df = df.copy()
if selected_team != 'All':
    filtered_df = filtered_df[filtered_df['team'] == selected_team]
if selected_position != 'All':
    filtered_df = filtered_df[filtered_df['position'] == selected_position]
filtered_df = filtered_df[filtered_df['minutes'] >= min_minutes]

# Metrics
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Players", len(filtered_df))
with col2:
    st.metric("Avg Points", f"{filtered_df['points'].mean():.1f}")
with col3:
    st.metric("Avg Assists", f"{filtered_df['assists'].mean():.1f}")
with col4:
    st.metric("Avg Efficiency", f"{filtered_df['efficiency'].mean():.1f}")

# Scatter plot
fig = px.scatter(filtered_df, x='points', y='assists', size='efficiency',
                 color='position', hover_name='player_name',
                 title="Points vs Assists by Position")
st.plotly_chart(fig, use_container_width=True)

# Top players table
st.subheader("Top Performers")
top_col = st.selectbox("Sort by", ['points', 'assists', 'rebounds', 'efficiency'])
top_players = filtered_df.nlargest(10, top_col)[['player_name', 'team', 'position', top_col]]
st.dataframe(top_players, use_container_width=True)