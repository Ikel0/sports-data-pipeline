import requests
import pandas as pd
from typing import Optional, List
from datetime import datetime
import logging
from time import sleep

logger = logging.getLogger(__name__)

class BasketballAPIClient:
    """Client pour l'API BallDontLie.io (NBA)"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.base_url = "https://balldontlie.io/api/v1"
        self.api_key = api_key
        self.headers = {'Authorization': f'Bearer {api_key}'} if api_key else {}
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def get_players(self, search: Optional[str] = None, per_page: int = 100, page: int = 1) -> pd.DataFrame:
        """Récupère la liste des joueurs avec pagination"""
        all_players = []
        current_page = page
        
        while True:
            url = f"{self.base_url}/players"
            params = {
                'per_page': per_page,
                'page': current_page
            }
            if search:
                params['search'] = search
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            players = data.get('data', [])
            
            if not players:
                break
                
            all_players.extend(players)
            
            # Pagination
            if current_page * per_page >= data.get('meta', {}).get('total_count', 0):
                break
                
            current_page += 1
            sleep(0.1)  # Rate limiting
        
        df = pd.DataFrame(all_players)
        if not df.empty:
            df['ingestion_timestamp'] = datetime.now().isoformat()
        
        logger.info(f"Retrieved {len(df)} players")
        return df
    
    def get_games(self, season: str = '2024', dates: Optional[List[str]] = None, 
                  per_page: int = 100) -> pd.DataFrame:
        """Récupère les matchs"""
        url = f"{self.base_url}/games"
        params = {
            'seasons[]': [season],
            'per_page': per_page
        }
        
        if dates:
            params['dates[]'] = dates
        
        response = self.session.get(url, params=params)
        response.raise_for_status()
        
        data = response.json()
        games = pd.DataFrame(data.get('data', []))
        
        if not games.empty:
            games['ingestion_timestamp'] = datetime.now().isoformat()
        
        logger.info(f"Retrieved {len(games)} games")
        return games
    
    def get_team_stats(self, team_id: int, season: str = '2024') -> pd.DataFrame:
        """Récupère les stats d'une équipe"""
        url = f"{self.base_url}/stats"
        params = {
            'team_ids[]': [team_id],
            'seasons[]': [season],
            'per_page': 100
        }
        
        response = self.session.get(url, params=params)
        response.raise_for_status()
        
        data = response.json()
        return pd.DataFrame(data.get('data', []))
    
    def get_players_by_team(self, team_id: int) -> pd.DataFrame:
        """Récupère tous les joueurs d'une équipe"""
        all_players = []
        page = 1
        
        while True:
            url = f"{self.base_url}/players"
            params = {
                'team_ids[]': [team_id],
                'per_page': 100,
                'page': page
            }
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            players = data.get('data', [])
            
            if not players:
                break
                
            all_players.extend(players)
            page += 1
            sleep(0.1)
        
        return pd.DataFrame(all_players)