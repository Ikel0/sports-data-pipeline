"""
Clustering des équipes basé sur leurs performances et style de jeu
"""

import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.decomposition import PCA
import plotly.express as px
import plotly.graph_objects as go
import logging
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

class TeamClustering:
    """
    Regroupe les équipes par style de jeu similaire
    """
    
    def __init__(self, n_clusters: int = 4):
        self.n_clusters = n_clusters
        self.scaler = StandardScaler()
        self.kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        self.agglomerative = AgglomerativeClustering(n_clusters=n_clusters)
        self.pca = PCA(n_components=2)
        
        # Features pour le clustering
        self.features = [
            'offensive_rating', 'defensive_rating', 'pace',
            'true_shooting_pct', 'rebounds_per_game', 'assists_per_game',
            'turnovers_per_game', 'steals_per_game', 'blocks_per_game'
        ]
        
        self.cluster_labels = None
        self.team_names = None
        self.cluster_centers = None
    
    def fit(self, team_stats_df: pd.DataFrame) -> 'TeamClustering':
        """
        Entraîne le clustering sur les stats des équipes
        
        Args:
            team_stats_df: DataFrame avec les stats des équipes
        """
        # Vérifier les colonnes disponibles
        available_features = [f for f in self.features if f in team_stats_df.columns]
        
        if not available_features:
            raise ValueError("No matching feature columns found")
        
        X = team_stats_df[available_features].fillna(0)
        
        # Standardisation
        X_scaled = self.scaler.fit_transform(X)
        
        # KMeans clustering
        self.cluster_labels = self.kmeans.fit_predict(X_scaled)
        self.cluster_centers = self.kmeans.cluster_centers_
        
        # Stocker les noms des équipes
        self.team_names = team_stats_df['team'].tolist() if 'team' in team_stats_df.columns else list(range(len(team_stats_df)))
        
        # PCA pour visualisation
        self.pca_result = self.pca.fit_transform(X_scaled)
        
        logger.info(f"✅ Clustering completed: {len(team_stats_df)} teams into {self.n_clusters} clusters")
        
        return self
    
    def get_cluster_info(self) -> pd.DataFrame:
        """Retourne les informations sur les clusters"""
        if self.cluster_labels is None:
            raise ValueError("Model not fitted yet")
        
        cluster_info = []
        for i in range(self.n_clusters):
            cluster_indices = [idx for idx, label in enumerate(self.cluster_labels) if label == i]
            cluster_teams = [self.team_names[idx] for idx in cluster_indices]
            
            cluster_info.append({
                'cluster_id': i,
                'size': len(cluster_indices),
                'teams': cluster_teams,
                'percentage': len(cluster_indices) / len(self.team_names) * 100
            })
        
        return pd.DataFrame(cluster_info)
    
    def get_team_cluster(self, team_name: str) -> int:
        """Retourne le cluster d'une équipe"""
        if team_name not in self.team_names:
            return -1
        
        idx = self.team_names.index(team_name)
        return int(self.cluster_labels[idx])
    
    def get_similar_teams(self, team_name: str, top_n: int = 5) -> List[str]:
        """Trouve les équipes les plus similaires dans le même cluster"""
        cluster_id = self.get_team_cluster(team_name)
        
        if cluster_id == -1:
            return []
        
        # Trouver toutes les équipes dans le même cluster
        same_cluster_teams = [
            self.team_names[idx] 
            for idx, label in enumerate(self.cluster_labels) 
            if label == cluster_id and self.team_names[idx] != team_name
        ]
        
        return same_cluster_teams[:top_n]
    
    def get_cluster_characteristics(self, cluster_id: int) -> Dict:
        """Analyse les caractéristiques d'un cluster"""
        if self.cluster_centers is None:
            raise ValueError("Model not fitted yet")
        
        center = self.cluster_centers[cluster_id]
        
        # Dénormaliser les centres pour les rendre interprétables
        center_original = self.scaler.inverse_transform([center])[0]
        
        return {
            'cluster_id': cluster_id,
            'size': sum(1 for label in self.cluster_labels if label == cluster_id),
            'characteristics': dict(zip(self.features[:len(center_original)], center_original))
        }
    
    def visualize_clusters(self) -> go.Figure:
        """Crée une visualisation interactive des clusters"""
        if self.pca_result is None:
            raise ValueError("Model not fitted yet")
        
        fig = go.Figure()
        
        # Ajouter les points par cluster
        for i in range(self.n_clusters):
            cluster_mask = self.cluster_labels == i
            cluster_points = self.pca_result[cluster_mask]
            cluster_teams = [self.team_names[idx] for idx, m in enumerate(cluster_mask) if m]
            
            fig.add_trace(go.Scatter(
                x=cluster_points[:, 0],
                y=cluster_points[:, 1],
                mode='markers+text',
                name=f'Cluster {i}',
                text=cluster_teams,
                textposition='top center',
                marker=dict(size=10, opacity=0.7),
                hovertemplate='<b>%{text}</b><br>PC1: %{x:.2f}<br>PC2: %{y:.2f}<extra></extra>'
            ))
        
        fig.update_layout(
            title=f"Team Clustering (PCA Projection) - {self.n_clusters} Clusters",
            xaxis_title="Principal Component 1",
            yaxis_title="Principal Component 2",
            height=600,
            hovermode='closest'
        )
        
        return fig
    
    def get_cluster_summary_stats(self, original_df: pd.DataFrame) -> pd.DataFrame:
        """Calcule les stats moyennes par cluster"""
        if self.cluster_labels is None:
            raise ValueError("Model not fitted yet")
        
        df_copy = original_df.copy()
        df_copy['cluster'] = self.cluster_labels
        
        # Calculer les moyennes par cluster
        summary = df_copy.groupby('cluster').agg({
            col: 'mean' for col in self.features if col in df_copy.columns
        }).round(2)
        
        # Ajouter le nombre d'équipes
        summary['n_teams'] = df_copy.groupby('cluster').size()
        
        return summary
    
    def recommend_teams_by_style(self, preferred_style: str, top_n: int = 5) -> List[str]:
        """
        Recommande des équipes basé sur un style de jeu préféré
        
        Args:
            preferred_style: 'fast_pace', 'defensive', 'offensive', 'balanced', 'three_point'
        """
        if self.cluster_centers is None:
            raise ValueError("Model not fitted yet")
        
        # Définir les profils de style
        style_profiles = {
            'fast_pace': {'pace': 1.5, 'offensive_rating': 0.5},
            'defensive': {'defensive_rating': -1.5, 'steals_per_game': 1.0, 'blocks_per_game': 1.0},
            'offensive': {'offensive_rating': 1.5, 'points_per_game': 1.5},
            'balanced': {'offensive_rating': 0.5, 'defensive_rating': -0.5, 'pace': 0},
            'three_point': {'three_point_attempts': 1.5, 'three_point_pct': 1.0}
        }
        
        if preferred_style not in style_profiles:
            raise ValueError(f"Unknown style: {preferred_style}")
        
        # Trouver le cluster le plus proche du profil
        profile = style_profiles[preferred_style]
        
        # Scores de similarité avec chaque cluster
        cluster_scores = []
        for i, center in enumerate(self.cluster_centers):
            score = 0
            for feature, target in profile.items():
                if feature in self.features and feature_idx in range(len(center)):
                    # À implémenter: distance au profil cible
                    pass
            cluster_scores.append(score)
        
        best_cluster = np.argmax(cluster_scores) if cluster_scores else 0
        
        # Retourner les équipes du meilleur cluster
        cluster_teams = [
            self.team_names[idx] 
            for idx, label in enumerate(self.cluster_labels) 
            if label == best_cluster
        ]
        
        return cluster_teams[:top_n]


class TeamStyleAnalyzer:
    """Analyse le style de jeu des équipes"""
    
    def __init__(self):
        self.styles = {}
    
    def analyze_team_style(self, team_stats: pd.Series) -> Dict:
        """
        Analyse le style d'une équipe basé sur ses stats
        
        Returns:
            Dictionnaire avec les scores de style
        """
        styles = {
            'pace': 'fast' if team_stats.get('pace', 0) > 100 else 'slow',
            'offensive_focus': 'high' if team_stats.get('offensive_rating', 0) > 112 else 'low',
            'defensive_focus': 'strong' if team_stats.get('defensive_rating', 0) < 108 else 'weak',
            'three_point_reliant': 'yes' if team_stats.get('three_point_attempts', 0) > 35 else 'no',
            'ball_movement': 'good' if team_stats.get('assists_per_game', 0) > 25 else 'poor',
            'rebounding': 'strong' if team_stats.get('rebounds_per_game', 0) > 45 else 'weak'
        }
        
        return styles
    
    def get_style_description(self, styles: Dict) -> str:
        """Génère une description textuelle du style"""
        descriptions = []
        
        if styles['pace'] == 'fast':
            descriptions.append("🏃‍♂️ Fast-paced")
        else:
            descriptions.append("🐢 Slow-paced")
        
        if styles['offensive_focus'] == 'high':
            descriptions.append("🎯 Offensive-minded")
        
        if styles['defensive_focus'] == 'strong':
            descriptions.append("🛡️ Defensive-minded")
        
        if styles['three_point_reliant'] == 'yes':
            descriptions.append("🎪 3-point reliant")
        
        return " | ".join(descriptions)

if __name__ == "__main__":
    # Test
    sample_data = pd.DataFrame({
        'team': ['Team A', 'Team B', 'Team C', 'Team D'],
        'offensive_rating': [115, 108, 112, 105],
        'defensive_rating': [108, 105, 110, 112],
        'pace': [102, 98, 100, 95],
        'assists_per_game': [27, 24, 26, 22]
    })
    
    clusterer = TeamClustering(n_clusters=2)
    clusterer.fit(sample_data)
    print(clusterer.get_cluster_info())