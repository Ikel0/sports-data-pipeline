"""
Module pour les transformations Snowflake
"""

import snowflake.connector
import pandas as pd
import os
import logging
from typing import Optional, Dict, List

logger = logging.getLogger(__name__)

class SnowflakeTransformer:
    """Gère les connexions et transformations Snowflake"""
    
    def __init__(self):
        self.conn = None
        self.cursor = None
    
    def connect(self):
        """Établit la connexion à Snowflake"""
        try:
            self.conn = snowflake.connector.connect(
                account=os.getenv('SNOWFLAKE_ACCOUNT'),
                user=os.getenv('SNOWFLAKE_USER'),
                password=os.getenv('SNOWFLAKE_PASSWORD'),
                warehouse=os.getenv('SNOWFLAKE_WAREHOUSE', 'SPORTS_WH'),
                database=os.getenv('SNOWFLAKE_DATABASE', 'SPORTS_DB'),
                schema=os.getenv('SNOWFLAKE_SCHEMA', 'PUBLIC')
            )
            self.cursor = self.conn.cursor()
            logger.info("Connected to Snowflake")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Snowflake: {e}")
            return False
    
    def disconnect(self):
        """Ferme la connexion"""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
        logger.info("Disconnected from Snowflake")
    
    def execute_query(self, query: str) -> Optional[pd.DataFrame]:
        """Exécute une requête SQL"""
        try:
            self.cursor.execute(query)
            if query.strip().upper().startswith('SELECT'):
                return pd.DataFrame.from_records(
                    self.cursor.fetchall(),
                    columns=[desc[0] for desc in self.cursor.description]
                )
            return None
        except Exception as e:
            logger.error(f"Query failed: {e}")
            raise
    
    def create_tables(self):
        """Crée les tables nécessaires"""
        queries = [
            """
            CREATE TABLE IF NOT EXISTS FOOTBALL_MATCHES (
                match_id INTEGER,
                competition_code VARCHAR(10),
                season VARCHAR(20),
                match_date DATE,
                home_team VARCHAR(100),
                away_team VARCHAR(100),
                home_score INTEGER,
                away_score INTEGER,
                ingestion_timestamp TIMESTAMP
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS BASKETBALL_PLAYERS (
                player_id INTEGER,
                first_name VARCHAR(50),
                last_name VARCHAR(50),
                team VARCHAR(100),
                position VARCHAR(10),
                season VARCHAR(20),
                ingestion_timestamp TIMESTAMP
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS PLAYER_STATS (
                player_id INTEGER,
                player_name VARCHAR(100),
                season VARCHAR(20),
                points_per_game FLOAT,
                assists_per_game FLOAT,
                rebounds_per_game FLOAT,
                steals_per_game FLOAT,
                blocks_per_game FLOAT,
                updated_at TIMESTAMP
            )
            """
        ]
        
        for query in queries:
            self.execute_query(query)
        logger.info("Tables created/verified")
    
    def load_from_s3(self, s3_path: str, table_name: str):
        """Charge des données depuis S3 vers Snowflake"""
        query = f"""
        COPY INTO {table_name}
        FROM '{s3_path}'
        FILE_FORMAT = (TYPE = PARQUET)
        MATCH_BY_COLUMN_NAME = CASE_INSENSITIVE
        """
        self.execute_query(query)
        logger.info(f"Loaded data from {s3_path} to {table_name}")
    
    def get_player_stats(self, season: str = '2024') -> pd.DataFrame:
        """Récupère les stats des joueurs"""
        query = f"""
        SELECT * FROM PLAYER_STATS
        WHERE season = '{season}'
        """
        return self.execute_query(query)
    
    def get_team_performance(self, sport: str = 'basketball') -> pd.DataFrame:
        """Récupère les performances des équipes"""
        if sport == 'basketball':
            query = """
            SELECT 
                team,
                COUNT(*) as games_played,
                AVG(points_per_game) as avg_points,
                AVG(assists_per_game) as avg_assists,
                AVG(rebounds_per_game) as avg_rebounds
            FROM PLAYER_STATS
            GROUP BY team
            """
        else:
            query = """
            SELECT 
                home_team as team,
                COUNT(*) as games_played,
                SUM(CASE WHEN home_score > away_score THEN 1 ELSE 0 END) as wins,
                AVG(home_score) as avg_points_scored,
                AVG(away_score) as avg_points_conceded
            FROM FOOTBALL_MATCHES
            GROUP BY home_team
            """
        return self.execute_query(query)