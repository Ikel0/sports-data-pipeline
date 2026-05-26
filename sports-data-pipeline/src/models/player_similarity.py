import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import KMeans
import pickle
import logging
from typing import List, Dict, Optional, Tuple

logger = logging.getLogger(__name__)

class PlayerSimilarityRecommender:
    """
    Recommande des joueurs similaires basé sur leurs statistiques de performance
    """
    
    def __init__(self, n_clusters: int = 10):
        self.scaler = StandardScaler()
        self.n_clusters = n_clusters
        self.kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        self.similarity_matrix = None
        self.player_features = None
        self.player_ids = None
        self.player_names = None
        self.player_teams = None
        self.player_clusters = None
        
        # Features à utiliser pour la similarité
        self.feature_columns = [
            'points_per_game', 'rebounds_per_game', 'assists_per_game',
            'steals_per_game', 'blocks_per_game', 'turnovers_per_game',
            'minutes_per_game', 'field_goal_pct', 'three_point_pct',
            'free_throw_pct', 'games_played', 'efficiency_rating'
        ]
        
        # Poids pour chaque feature
        self.feature_weights = {
            'points_per_game': 1.5,
            'assists_per_game': 1.2,
            'rebounds_per_game': 1.0,
            'steals_per_game': 1.0,
            'blocks_per_game': 1.0,
            'field_goal_pct': 0.8,
            'three_point_pct': 0.8,
            'efficiency_rating': 1.3
        }
    
    def fit(self, player_stats_df: pd.DataFrame):
        """Entraîne le modèle sur les stats des joueurs"""
        # Vérifier les colonnes disponibles
        available_features = [col for col in self.feature_columns if col in player_stats_df.columns]
        
        if not available_features:
            raise ValueError("No matching feature columns found")
        
        # Remplacer les NaN par 0
        X = player_stats_df[available_features].fillna(0)
        
        # Appliquer les poids
        for feat in available_features:
            if feat in self.feature_weights:
                X[feat] = X[feat] * self.feature_weights.get(feat, 1.0)
        
        # Standardisation
        X_scaled = self.scaler.fit_transform(X)
        
        # Matrice de similarité
        self.similarity_matrix = cosine_similarity(X_scaled)
        
        # Stockage des métadonnées
        self.player_ids = player_stats_df['player_id'].tolist() if 'player_id' in player_stats_df.columns else list(range(len(player_stats_df)))
        self.player_names = player_stats_df['player_name'].tolist() if 'player_name' in player_stats_df.columns else player_stats_df.index.astype(str).tolist()
        self.player_teams = player_stats_df['team'].tolist() if 'team' in player_stats_df.columns else ['Unknown'] * len(player_stats_df)
        self.player_features = X
        
        # Clustering
        self.player_clusters = self.kmeans.fit_predict(X_scaled)
        
        logger.info(f"✅ Model trained on {len(player_stats_df)} players with {len(available_features)} features")
        
        return self
    
    def recommend_similar_players(self, player_id: int, top_n: int = 5) -> pd.DataFrame:
        """Recommande des joueurs similaires"""
        if player_id not in self.player_ids:
            # Chercher par nom si l'ID n'existe pas
            return self.recommend_by_name(str(player_id), top_n)
        
        idx = self.player_ids.index(player_id)
        similarities = self.similarity_matrix[idx]
        
        # Trier par similarité
        similar_indices = np.argsort(similarities)[::-1][1:top_n+1]
        
        recommendations = []
        for sim_idx in similar_indices:
            recommendations.append({
                'player_id': self.player_ids[sim_idx],
                'player_name': self.player_names[sim_idx],
                'team': self.player_teams[sim_idx],
                'similarity_score': round(float(similarities[sim_idx]), 4),
                'cluster': int(self.player_clusters[sim_idx])
            })
        
        return pd.DataFrame(recommendations)
    
    def recommend_by_name(self, player_name: str, top_n: int = 5) -> pd.DataFrame:
        """Recommande par nom de joueur"""
        if player_name not in self.player_names:
            # Recherche approximative
            matches = [name for name in self.player_names if player_name.lower() in name.lower()]
            if not matches:
                raise ValueError(f"Player '{player_name}' not found")
            player_name = matches[0]
        
        idx = self.player_names.index(player_name)
        similarities = self.similarity_matrix[idx]
        
        similar_indices = np.argsort(similarities)[::-1][1:top_n+1]
        
        recommendations = []
        for sim_idx in similar_indices:
            recommendations.append({
                'player_name': self.player_names[sim_idx],
                'team': self.player_teams[sim_idx],
                'similarity_score': round(float(similarities[sim_idx]), 4)
            })
        
        return pd.DataFrame(recommendations)
    
    def get_cluster_insights(self, cluster_id: int) -> Dict:
        """Analyse un cluster de joueurs"""
        cluster_indices = [i for i, c in enumerate(self.player_clusters) if c == cluster_id]
        
        if not cluster_indices:
            return {'error': f'Cluster {cluster_id} not found'}
        
        cluster_players = self.player_features.iloc[cluster_indices]
        
        return {
            'cluster_id': cluster_id,
            'size': len(cluster_indices),
            'sample_players': [self.player_names[i] for i in cluster_indices[:5]],
            'avg_stats': cluster_players.mean().to_dict(),
            'std_stats': cluster_players.std().to_dict()
        }
    
    def save_model(self, path: str):
        """Sauvegarde le modèle"""
        with open(path, 'wb') as f:
            pickle.dump({
                'scaler': self.scaler,
                'kmeans': self.kmeans,
                'similarity_matrix': self.similarity_matrix,
                'player_ids': self.player_ids,
                'player_names': self.player_names,
                'player_teams': self.player_teams,
                'player_clusters': self.player_clusters,
                'feature_columns': self.feature_columns,
                'feature_weights': self.feature_weights
            }, f)
        logger.info(f"💾 Model saved to {path}")
    
    def load_model(self, path: str):
        """Charge un modèle sauvegardé"""
        with open(path, 'rb') as f:
            data = pickle.load(f)
            self.scaler = data['scaler']
            self.kmeans = data['kmeans']
            self.similarity_matrix = data['similarity_matrix']
            self.player_ids = data['player_ids']
            self.player_names = data['player_names']
            self.player_teams = data['player_teams']
            self.player_clusters = data['player_clusters']
            self.feature_columns = data['feature_columns']
            self.feature_weights = data['feature_weights']
        logger.info(f"📂 Model loaded from {path}")