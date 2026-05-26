"""
Tests pour les clients API
"""

import pytest
import pandas as pd
from unittest.mock import Mock, patch
import requests

# Mock des modules avant import
import sys
sys.modules['src.ingestion.football_api'] = Mock()
sys.modules['src.ingestion.basketball_api'] = Mock()
sys.modules['src.ingestion.s3_uploader'] = Mock()

from src.ingestion.football_api import FootballAPIClient
from src.ingestion.basketball_api import BasketballAPIClient

class TestFootballAPI:
    """Tests pour FootballAPIClient"""
    
    @pytest.fixture
    def client(self):
        """Crée une instance du client avec mock key"""
        return FootballAPIClient(api_key="test_key_12345")
    
    @patch('src.ingestion.football_api.requests.Session.get')
    def test_get_matches_success(self, mock_get, client):
        """Test récupération des matchs avec succès"""
        # Mock response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'matches': [
                {
                    'id': 1,
                    'homeTeam': {'name': 'Team A'},
                    'awayTeam': {'name': 'Team B'},
                    'score': {'fullTime': {'home': 2, 'away': 1}}
                }
            ]
        }
        mock_get.return_value = mock_response
        
        # Exécution
        result = client.get_matches(competition='PL', season='2024')
        
        # Vérifications
        assert isinstance(result, pd.DataFrame)
        assert len(result) == 1
        mock_get.assert_called_once()
    
    @patch('src.ingestion.football_api.requests.Session.get')
    def test_get_matches_empty_response(self, mock_get, client):
        """Test réponse vide"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {}
        mock_get.return_value = mock_response
        
        result = client.get_matches()
        
        assert isinstance(result, pd.DataFrame)
        assert result.empty
    
    @patch('src.ingestion.football_api.requests.Session.get')
    def test_get_matches_api_error(self, mock_get, client):
        """Test erreur API"""
        mock_get.side_effect = requests.exceptions.RequestException("API Error")
        
        with pytest.raises(requests.exceptions.RequestException):
            client.get_matches()
    
    @patch('src.ingestion.football_api.requests.Session.get')
    def test_get_team_squad(self, mock_get, client):
        """Test récupération effectif équipe"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'squad': [
                {'name': 'Player 1', 'position': 'Forward'},
                {'name': 'Player 2', 'position': 'Midfielder'}
            ]
        }
        mock_get.return_value = mock_response
        
        result = client.get_team_squad(team_id=123)
        
        assert isinstance(result, list)
        assert len(result) == 2
    
    def test_client_initialization(self, client):
        """Test initialisation du client"""
        assert client.api_key == "test_key_12345"
        assert client.base_url == "https://api.football-data.org/v4"
        assert 'X-Auth-Token' in client.headers

class TestBasketballAPI:
    """Tests pour BasketballAPIClient"""
    
    @pytest.fixture
    def client(self):
        """Crée une instance du client"""
        return BasketballAPIClient(api_key="test_key")
    
    @patch('src.ingestion.basketball_api.requests.Session.get')
    def test_get_players_success(self, mock_get, client):
        """Test récupération des joueurs"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'data': [
                {'id': 1, 'first_name': 'LeBron', 'last_name': 'James'},
                {'id': 2, 'first_name': 'Stephen', 'last_name': 'Curry'}
            ],
            'meta': {'total_count': 2}
        }
        mock_get.return_value = mock_response
        
        result = client.get_players(per_page=2)
        
        assert isinstance(result, pd.DataFrame)
        assert len(result) == 2
        assert 'first_name' in result.columns
    
    @patch('src.ingestion.basketball_api.requests.Session.get')
    def test_get_players_with_search(self, mock_get, client):
        """Test recherche de joueurs"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'data': [{'id': 1, 'first_name': 'LeBron', 'last_name': 'James'}],
            'meta': {'total_count': 1}
        }
        mock_get.return_value = mock_response
        
        result = client.get_players(search='LeBron')
        
        # Vérifier que le paramètre search est passé
        call_args = mock_get.call_args
        assert 'search' in call_args[1]['params']
    
    @patch('src.ingestion.basketball_api.requests.Session.get')
    def test_get_games(self, mock_get, client):
        """Test récupération des matchs"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'data': [
                {'id': 1, 'home_team': {'name': 'Lakers'}, 'visitor_team': {'name': 'Warriors'}}
            ]
        }
        mock_get.return_value = mock_response
        
        result = client.get_games(season='2024')
        
        assert isinstance(result, pd.DataFrame)
    
    @patch('src.ingestion.basketball_api.requests.Session.get')
    def test_pagination(self, mock_get, client):
        """Test de la pagination"""
        # Premier appel
        mock_response1 = Mock()
        mock_response1.status_code = 200
        mock_response1.json.return_value = {
            'data': [{'id': 1}, {'id': 2}],
            'meta': {'total_count': 4}
        }
        
        # Deuxième appel
        mock_response2 = Mock()
        mock_response2.status_code = 200
        mock_response2.json.return_value = {
            'data': [{'id': 3}, {'id': 4}],
            'meta': {'total_count': 4}
        }
        
        mock_get.side_effect = [mock_response1, mock_response2]
        
        result = client.get_players(per_page=2)
        
        assert len(result) == 4
        assert mock_get.call_count == 2

class TestAPIErrorHandling:
    """Tests de gestion d'erreurs"""
    
    @patch('src.ingestion.football_api.requests.Session.get')
    def test_rate_limiting(self, mock_get, client):
        """Test rate limiting"""
        mock_response = Mock()
        mock_response.status_code = 429  # Too Many Requests
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError("Rate limited")
        mock_get.return_value = mock_response
        
        client = FootballAPIClient(api_key="test")
        
        with pytest.raises(requests.exceptions.HTTPError):
            client.get_matches()
    
    @patch('src.ingestion.basketball_api.requests.Session.get')
    def test_invalid_api_key(self, mock_get, client):
        """Test clé API invalide"""
        mock_response = Mock()
        mock_response.status_code = 401
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError("Unauthorized")
        mock_get.return_value = mock_response
        
        client = BasketballAPIClient(api_key="invalid_key")
        
        with pytest.raises(requests.exceptions.HTTPError):
            client.get_players()

# Helper pour créer un client dans les tests
@pytest.fixture
def client():
    return FootballAPIClient(api_key="test_key")