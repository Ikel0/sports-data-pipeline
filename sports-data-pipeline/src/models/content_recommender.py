import pandas as pd
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
from datetime import datetime
from collections import defaultdict
import pickle
import logging
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

class ContentRecommender:
    """
    Système de recommandation de contenu (Content-Based + Collaborative Filtering)
    """
    
    def __init__(self):
        self.tfidf = TfidfVectorizer(stop_words='english', max_features=5000, min_df=2)
        self.content_similarity = None
        self.user_profiles = defaultdict(lambda: {
            'viewed_contents': [],
            'liked_contents': [],
            'preferred_sports': defaultdict(int),
            'preferred_teams': defaultdict(int),
            'content_weights': defaultdict(float),
            'last_interaction': datetime.now(),
            'total_views': 0
        })
        self.content_metadata = None
        self.item_ids = None
    
    def fit_content(self, content_df: pd.DataFrame):
        """
        Entraîne le modèle sur le contenu disponible
        
        Args:
            content_df: DataFrame avec colonnes 'content_id', 'title', 'description', 'sport', 'team', 'tags'
        """
        # Créer un texte combiné pour TF-IDF
        content_df = content_df.copy()
        content_df['text'] = (
            content_df.get('title', '').fillna('') + ' ' +
            content_df.get('description', '').fillna('') + ' ' +
            content_df.get('tags', '').fillna('')
        )
        
        # Matrice TF-IDF
        tfidf_matrix = self.tfidf.fit_transform(content_df['text'])
        
        # Similarité cosinus
        self.content_similarity = cosine_similarity(tfidf_matrix)
        self.content_metadata = content_df
        self.item_ids = content_df['content_id'].tolist()
        
        logger.info(f"✅ Content model fitted on {len(content_df)} items with {self.tfidf.get_feature_names_out().size} features")
        return self
    
    def update_user_profile(self, user_id: str, content_id: int, interaction_type: str = 'view', value: float = None):
        """
        Met à jour le profil utilisateur
        
        Args:
            user_id: ID utilisateur
            content_id: ID du contenu
            interaction_type: 'view', 'like', 'share', 'time_spent'
            value: Valeur supplémentaire (ex: temps passé)
        """
        profile = self.user_profiles[user_id]
        
        # Poids selon type d'interaction
        interaction_weights = {
            'view': 1.0,
            'like': 3.0,
            'share': 5.0,
            'time_spent': lambda t: min(t / 60, 2.0)  # Normalisation sur 2 minutes
        }
        
        weight = interaction_weights.get(interaction_type, 1.0)
        if callable(weight) and value is not None:
            weight = weight(value)
        
        # Récupérer les métadonnées du contenu
        content_row = self.content_metadata[self.content_metadata['content_id'] == content_id]
        if content_row.empty:
            logger.warning(f"Content {content_id} not found in metadata")
            return
        
        content = content_row.iloc[0]
        
        # Mettre à jour les préférences
        profile['preferred_sports'][content.get('sport', 'unknown')] += weight
        profile['preferred_teams'][content.get('team', 'unknown')] += weight
        profile['content_weights'][content_id] += weight
        profile['total_views'] += 1
        
        if interaction_type == 'like' and content_id not in profile['liked_contents']:
            profile['liked_contents'].append(content_id)
        
        if content_id not in profile['viewed_contents']:
            profile['viewed_contents'].append(content_id)
        
        profile['last_interaction'] = datetime.now()
        
        logger.debug(f"Updated profile for user {user_id} (total views: {profile['total_views']})")
    
    def recommend(self, user_id: str, n_recommendations: int = 10, exclude_viewed: bool = True) -> pd.DataFrame:
        """Génère des recommandations personnalisées"""
        if user_id not in self.user_profiles or self.user_profiles[user_id]['total_views'] == 0:
            return self.popular_recommendations(n_recommendations)
        
        profile = self.user_profiles[user_id]
        
        # Calculer le profil utilisateur vectorisé
        user_vector = np.zeros(len(self.content_metadata))
        
        for viewed_content_id, weight in profile['content_weights'].items():
            if viewed_content_id in self.item_ids:
                content_idx = self.content_metadata[self.content_metadata['content_id'] == viewed_content_id].index[0]
                if content_idx < len(self.content_similarity):
                    similarity_scores = self.content_similarity[content_idx]
                    user_vector += similarity_scores * weight
        
        # Normalisation
        if user_vector.sum() > 0:
            user_vector = user_vector / user_vector.sum()
        
        # Filtrer le contenu déjà vu
        if exclude_viewed:
            for viewed_id in profile['viewed_contents']:
                if viewed_id in self.item_ids:
                    viewed_indices = self.content_metadata[self.content_metadata['content_id'] == viewed_id].index
                    if len(viewed_indices) > 0:
                        user_vector[viewed_indices[0]] = -1
        
        # Top N recommandations
        top_indices = np.argsort(user_vector)[::-1][:n_recommendations * 2]
        top_indices = [idx for idx in top_indices if user_vector[idx] >= 0][:n_recommendations]
        
        recommendations = self.content_metadata.iloc[top_indices].copy()
        recommendations['score'] = user_vector[top_indices]
        
        # Bonus pour les préférences sport/équipe (personalisation additionnelle)
        if profile['preferred_sports']:
            top_sport = max(profile['preferred_sports'], key=profile['preferred_sports'].get)
            recommendations['score'] *= (1 + 0.2 * (recommendations.get('sport', '') == top_sport))
        
        if profile['preferred_teams']:
            top_team = max(profile['preferred_teams'], key=profile['preferred_teams'].get)
            recommendations['score'] *= (1 + 0.15 * (recommendations.get('team', '') == top_team))
        
        recommendations = recommendations.sort_values('score', ascending=False)
        
        # Sélectionner les colonnes à retourner
        cols = ['content_id', 'score']
        if 'title' in recommendations.columns:
            cols.insert(1, 'title')
        if 'sport' in recommendations.columns:
            cols.append('sport')
        if 'team' in recommendations.columns:
            cols.append('team')
        
        return recommendations[cols].head(n_recommendations)
    
    def popular_recommendations(self, n_recommendations: int = 10) -> pd.DataFrame:
        """Fallback: recommandations basées sur la popularité"""
        if 'popularity_score' not in self.content_metadata.columns:
            # Simuler la popularité si non disponible
            self.content_metadata['popularity_score'] = np.random.rand(len(self.content_metadata))
        
        popular = self.content_metadata.nlargest(n_recommendations, 'popularity_score')
        
        cols = ['content_id']
        if 'title' in popular.columns:
            cols.append('title')
        if 'sport' in popular.columns:
            cols.append('sport')
        
        return popular[cols]
    
    def get_user_insights(self, user_id: str) -> dict:
        """Retourne des insights sur les préférences utilisateur"""
        if user_id not in self.user_profiles:
            return {'error': 'User not found', 'has_data': False}
        
        profile = self.user_profiles[user_id]
        
        return {
            'has_data': True,
            'total_views': profile['total_views'],
            'unique_contents_viewed': len(profile['viewed_contents']),
            'total_likes': len(profile.get('liked_contents', [])),
            'top_sports': dict(sorted(profile['preferred_sports'].items(), key=lambda x: x[1], reverse=True)[:3]),
            'top_teams': dict(sorted(profile['preferred_teams'].items(), key=lambda x: x[1], reverse=True)[:3]),
            'last_interaction': profile['last_interaction'].isoformat(),
            'engagement_score': sum(profile['content_weights'].values()) / max(profile['total_views'], 1)
        }
    
    def save_model(self, path: str):
        """Sauvegarde le modèle"""
        with open(path, 'wb') as f:
            pickle.dump({
                'tfidf': self.tfidf,
                'content_similarity': self.content_similarity,
                'content_metadata': self.content_metadata,
                'item_ids': self.item_ids,
                'user_profiles': dict(self.user_profiles)
            }, f)
        logger.info(f"💾 Content recommender saved to {path}")
    
    def load_model(self, path: str):
        """Charge un modèle sauvegardé"""
        with open(path, 'rb') as f:
            data = pickle.load(f)
            self.tfidf = data['tfidf']
            self.content_similarity = data['content_similarity']
            self.content_metadata = data['content_metadata']
            self.item_ids = data['item_ids']
            # Reconvertir les profils utilisateur
            self.user_profiles = defaultdict(lambda: {
                'viewed_contents': [], 'liked_contents': [], 'preferred_sports': defaultdict(int),
                'preferred_teams': defaultdict(int), 'content_weights': defaultdict(float),
                'last_interaction': datetime.now(), 'total_views': 0
            })
            for uid, profile in data['user_profiles'].items():
                self.user_profiles[uid] = profile
        logger.info(f"📂 Content recommender loaded from {path}")