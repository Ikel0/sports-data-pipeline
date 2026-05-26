import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import numpy as np

st.set_page_config(page_title="Season Trends", layout="wide")

st.title("📈 Season Performance Trends")

@st.cache_data
def load_season_data():
    """Génère des données de tendances saisonnières"""
    dates = pd.date_range(start='2024-10-01', end='2025-04-01', freq='D')
    teams = ['Lakers', 'Warriors', 'Celtics', 'Bulls', 'Heat', 'Nuggets']
    
    data = []
    np.random.seed(42)
    
    for team in teams:
        base_performance = np.random.normal(0, 5)
        for date in dates:
            # Performance avec tendance saisonnière
            week = (date - dates[0]).days / 7
            trend = np.sin(week / 10) * 3 + base_performance
            noise = np.random.normal(0, 8)
            
            points = 110 + trend + noise
            win_probability = 1 / (1 + np.exp(-(points - 109) / 5))
            is_win = np.random.random() < win_probability
            
            data.append({
                'date': date,
                'team': team,
                'points': max(80, min(140, points)),
                'result': 'Win' if is_win else 'Loss',
                'is_win': is_win
            })
    
    return pd.DataFrame(data)

df = load_season_data()

# Filters
col1, col2 = st.columns(2)
with col1:
    selected_teams = st.multiselect(
        "Select Teams",
        options=df['team'].unique(),
        default=df['team'].unique()[:3]
    )
with col2:
    date_range = st.date_input(
        "Date Range",
        value=[df['date'].min().date(), df['date'].max().date()],
        min_value=df['date'].min().date(),
        max_value=df['date'].max().date()
    )

# Filter data
filtered_df = df[
    (df['team'].isin(selected_teams)) &
    (df['date'].dt.date >= date_range[0]) &
    (df['date'].dt.date <= date_range[1])
]

# Points trend
st.subheader("Points per Game Trend")
fig = px.line(filtered_df, x='date', y='points', color='team',
              title="Points Scored Over Time",
              labels={'points': 'Points', 'date': 'Date'},
              line_shape='spline')
fig.update_layout(hovermode='x unified', height=500)
st.plotly_chart(fig, use_container_width=True)

# Moving average
st.subheader("7-Game Rolling Average")
ma_window = st.slider("Rolling Window (games)", 3, 15, 7)

fig = go.Figure()
for team in selected_teams:
    team_data = filtered_df[filtered_df['team'] == team].copy()
    team_data = team_data.sort_values('date')
    team_data['rolling_avg'] = team_data['points'].rolling(window=ma_window).mean()
    
    fig.add_trace(go.Scatter(
        x=team_data['date'],
        y=team_data['rolling_avg'],
        name=f"{team} ({ma_window}-game avg)",
        mode='lines',
        line=dict(width=2)
    ))

fig.update_layout(title=f"{ma_window}-Game Rolling Average of Points Scored",
                  xaxis_title="Date",
                  yaxis_title="Average Points",
                  height=450,
                  hovermode='x unified')
st.plotly_chart(fig, use_container_width=True)

# Win/Loss visualization
st.subheader("Win/Loss Pattern")
win_rate_df = filtered_df.groupby(['team', filtered_df['date'].dt.strftime('%Y-%m')]).agg({
    'is_win': ['count', 'sum']
}).reset_index()
win_rate_df.columns = ['team', 'month', 'total_games', 'wins']
win_rate_df['win_rate'] = win_rate_df['wins'] / win_rate_df['total_games'] * 100

fig = px.bar(win_rate_df, x='month', y='win_rate', color='team',
             title="Monthly Win Rate (%)",
             barmode='group',
             labels={'win_rate': 'Win Rate (%)', 'month': 'Month'})
st.plotly_chart(fig, use_container_width=True)

# Performance metrics
st.subheader("Season Performance Summary")
summary = filtered_df.groupby('team').agg({
    'points': ['mean', 'std', 'max', 'min'],
    'is_win': ['sum', 'mean']
}).round(2)

summary.columns = ['Avg Points', 'Std Points', 'Max Points', 'Min Points', 'Total Wins', 'Win Rate']
summary['Win Rate'] = summary['Win Rate'] * 100

# Color formatting
styled_summary = summary.style.background_gradient(subset=['Win Rate'], cmap='RdYlGn', vmin=30, vmax=70)
styled_summary = styled_summary.format({
    'Avg Points': '{:.1f}',
    'Std Points': '{:.1f}',
    'Max Points': '{:.0f}',
    'Min Points': '{:.0f}',
    'Total Wins': '{:.0f}',
    'Win Rate': '{:.1f}%'
})

st.dataframe(styled_summary, use_container_width=True)

# Trend prediction (simple linear regression)
st.subheader("📊 Performance Prediction")
from sklearn.linear_model import LinearRegression

selected_team_pred = st.selectbox("Select team for prediction", selected_teams)

if selected_team_pred:
    team_data = filtered_df[filtered_df['team'] == selected_team_pred].copy()
    team_data = team_data.sort_values('date')
    team_data['game_number'] = range(len(team_data))
    
    # Linear regression
    X = team_data[['game_number']].values
    y = team_data['points'].values
    
    model = LinearRegression()
    model.fit(X, y)
    
    # Predict next 10 games
    future_games = np.arange(len(team_data), len(team_data) + 10).reshape(-1, 1)
    predictions = model.predict(future_games)
    
    # Plot
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=team_data['game_number'], y=team_data['points'],
                             mode='lines+markers', name='Actual'))
    fig.add_trace(go.Scatter(x=future_games.flatten(), y=predictions,
                             mode='lines', name='Prediction',
                             line=dict(dash='dash', color='red')))
    fig.update_layout(title=f"{selected_team_pred} - Next 10 Games Prediction",
                      xaxis_title="Game Number",
                      yaxis_title="Predicted Points",
                      height=450)
    st.plotly_chart(fig, use_container_width=True)
    
    st.info(f"📈 Projected trend: {model.coef_[0]:+.2f} points per game over the season")