import requests
import pandas as pd
from typing import Optional, List, Dict
from datetime import datetime
import logging
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

class FootballAPIClient:
    """Client pour l'API Football-Data.org"""
    
    def __init__(self, api_key: str, base_url: str = "https://api.football-data.org/v4"):
        self.api_key = api_key
        self.base_url = base_url
        self.headers = {'X-Auth-Token': api_key}
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def get_matches(self, competition: str = 'PL', season: str = '2024', limit: int = 100) -> pd.DataFrame:
        """Récupère les matchs pour une compétition"""
        url = f"{self.base_url}/matches"
        params = {
            'competitions': competition,
            'season': season,
            'limit': limit,
            'status': 'FINISHED'
        }
        
        logger.info(f"Fetching matches for {competition} season {season}")
        response = self.session.get(url, params=params)
        response.raise_for_status()
        
        data = response.json()
        
        if 'matches' not in data:
            logger.warning(f"No matches found for {competition}")
            return pd.DataFrame()
        
        matches = pd.json_normalize(data['matches'])
        
        # Enrichissement
        matches['competition_code'] = competition
        matches['ingestion_timestamp'] = datetime.now().isoformat()
        matches['season'] = season
        
        # Extraire les scores
        if 'score.fullTime.home' in matches.columns:
            matches['home_score'] = matches['score.fullTime.home']
            matches['away_score'] = matches['score.fullTime.away']
        
        return matches
    
    @retry(stop=stop_after_attempt(2))
    def get_team_squad(self, team_id: int) -> List[Dict]:
        """Récupère l'effectif d'une équipe"""
        url = f"{self.base_url}/teams/{team_id}"
        response = self.session.get(url)
        response.raise_for_status()
        
        data = response.json()
        return data.get('squad', [])
    
    def get_competitions(self) -> pd.DataFrame:
        """Liste toutes les compétitions disponibles"""
        url = f"{self.base_url}/competitions"
        response = self.session.get(url)
        response.raise_for_status()
        
        data = response.json()
        return pd.json_normalize(data['competitions'])
    
    def get_scorers(self, competition: str = 'PL', season: str = '2024') -> pd.DataFrame:
        """Récupère les meilleurs buteurs"""
        url = f"{self.base_url}/competitions/{competition}/scorers"
        params = {'season': season}
        
        response = self.session.get(url, params=params)
        response.raise_for_status()
        
        data = response.json()
        return pd.json_normalize(data['scorers'])