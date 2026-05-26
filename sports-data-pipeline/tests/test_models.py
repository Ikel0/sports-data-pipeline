import pytest
import pandas as pd
import numpy as np
from src.models.player_similarity import PlayerSimilarityRecommender
from src.models.content_recommender import ContentRecommender

class TestPlayerSimilarity:
    
    @pytest.fixture
    def sample_data(self):
        """Génère des données de test"""
        np.random.seed(42)
        n = 20
        return pd.DataFrame({
            'player_id': range(1, n+1),
            'player_name': [f'Player_{i}' for i in range(1, n+1)],
            'team': np.random.choice(['Lakers', 'Warriors', 'Celtics'], n),
            'points_per_game': np.random.normal(15, 5, n),
            'assists_per_game': np.random.normal(4, 2, n),
            'rebounds_per_game': np.random.normal(6, 2, n),
            'efficiency_rating': np.random.normal(18, 4, n)
        })
    
    def test_model_fit(self, sample_data):
        """Test l'entraînement du modèle"""
        model = PlayerSimilarityRecommender(n_clusters=3)
        model.fit(sample_data)
        
        assert model.similarity_matrix is not None
        assert model.similarity_matrix.shape == (len(sample_data), len(sample_data))
        assert len(model.player_ids) == len(sample_data)
    
    def test_recommendation(self, sample_data):
        """Test la génération de recommandations"""
        model = PlayerSimilarityRecommender()
        model.fit(sample_data)
        
        recommendations = model.recommend_similar_players(player_id=1, top_n=3)
        
        assert len(recommendations) == 3
        assert 'similarity_score' in recommendations.columns
        assert all(recommendations['similarity_score'] >= 0)
    
    def test_recommend_by_name(self, sample_data):
        """Test la recommandation par nom"""
        model = PlayerSimilarityRecommender()
        model.fit(sample_data)
        
        recommendations = model.recommend_by_name('Player_1', top_n=3)
        
        assert len(recommendations) == 3
        assert 'player_name' in recommendations.columns

class TestContentRecommender:
    
    @pytest.fixture
    def sample_content(self):
        """Génère du contenu de test"""
        return pd.DataFrame({
            'content_id': range(1, 21),
            'title': [f'Article {i}' for i in range(1, 21)],
            'description': [f'Description of content {i}' for i in range(1, 21)],
            'sport': ['basketball'] * 10 + ['football'] * 10,
            'team': ['Lakers', 'Warriors', 'Celtics'] * 7,
            'tags': ['sports, highlights'] * 20
        })
    
    def test_fit_content(self, sample_content):
        """Test l'entraînement du content recommender"""
        model = ContentRecommender()
        model.fit_content(sample_content)
        
        assert model.content_similarity is not None
        assert model.content_similarity.shape == (len(sample_content), len(sample_content))
    
    def test_update_user_profile(self, sample_content):
        """Test la mise à jour du profil utilisateur"""
        model = ContentRecommender()
        model.fit_content(sample_content)
        
        model.update_user_profile('test_user', content_id=1, interaction_type='view')
        model.update_user_profile('test_user', content_id=2, interaction_type='like')
        
        insights = model.get_user_insights('test_user')
        assert insights['has_data'] is True
        assert insights['total_views'] == 2
    
    def test_recommendations(self, sample_content):
        """Test la génération de recommandations"""
        model = ContentRecommender()
        model.fit_content(sample_content)
        
        # Ajouter quelques interactions
        model.update_user_profile('test_user', content_id=1, interaction_type='view')
        model.update_user_profile('test_user', content_id=2, interaction_type='like')
        
        recommendations = model.recommend('test_user', n_recommendations=5)
        
        assert len(recommendations) <= 5
        assert 'content_id' in recommendations.columns

if __name__ == '__main__':
    pytest.main([__file__, '-v'])