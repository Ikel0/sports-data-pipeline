"""
Fonctions utilitaires pour le projet
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import hashlib
import json
import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)

def hash_string(s: str) -> str:
    """Génère un hash MD5 d'une chaîne"""
    return hashlib.md5(s.encode()).hexdigest()[:16]

def safe_divide(a: float, b: float, default: float = 0.0) -> float:
    """Division sécurisée avec gestion de division par zéro"""
    return a / b if b != 0 else default

def normalize_date_range(start_date: str, end_date: str) -> tuple:
    """Normalise une plage de dates"""
    start = datetime.strptime(start_date, '%Y-%m-%d')
    end = datetime.strptime(end_date, '%Y-%m-%d')
    return start, end

def calculate_efficiency_rating(points: float, rebounds: float, assists: float,
                                 steals: float, blocks: float, turnovers: float,
                                 field_goal_pct: float) -> float:
    """Calcule le rating d'efficacité d'un joueur"""
    return (points + rebounds + assists + steals + blocks - turnovers) * (field_goal_pct * 2)

def validate_dataframe(df: pd.DataFrame, required_columns: List[str]) -> bool:
    """Valide qu'un DataFrame contient les colonnes requises"""
    missing_cols = set(required_columns) - set(df.columns)
    if missing_cols:
        logger.error(f"Missing columns: {missing_cols}")
        return False
    return True

def chunk_list(lst: List[Any], chunk_size: int) -> List[List[Any]]:
    """Divise une liste en chunks de taille spécifiée"""
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]

def retry_with_backoff(func, max_retries: int = 3, initial_delay: float = 1.0):
    """Décorateur pour réessayer avec backoff exponentiel"""
    import time
    
    def wrapper(*args, **kwargs):
        delay = initial_delay
        for attempt in range(max_retries):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if attempt == max_retries - 1:
                    raise
                logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {delay}s...")
                time.sleep(delay)
                delay *= 2
    return wrapper

def generate_partition_path(base_path: str, date: datetime, sport: str) -> str:
    """Génère un chemin de partitionnement pour S3"""
    return f"{base_path}/{sport}/year={date.year}/month={date.month:02d}/day={date.day:02d}"

def convert_to_serializable(obj: Any) -> Any:
    """Convertit un objet en format JSON-serializable"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, pd.Timestamp):
        return obj.isoformat()
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        return float(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, pd.DataFrame):
        return obj.to_dict('records')
    if isinstance(obj, dict):
        return {k: convert_to_serializable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [convert_to_serializable(item) for item in obj]
    return obj

def save_to_json(data: Any, filepath: str) -> None:
    """Sauvegarde des données en JSON"""
    serializable_data = convert_to_serializable(data)
    with open(filepath, 'w') as f:
        json.dump(serializable_data, f, indent=2, default=str)
    logger.info(f"Saved to {filepath}")

def load_from_json(filepath: str) -> dict:
    """Charge des données depuis JSON"""
    with open(filepath, 'r') as f:
        return json.load(f)

def get_season_from_date(date: datetime) -> str:
    """Détermine la saison à partir d'une date"""
    year = date.year
    if date.month >= 10:  # Nouvelle saison commence en octobre
        return f"{year}-{year + 1}"
    else:
        return f"{year - 1}-{year}"

def compute_player_similarity_features(df: pd.DataFrame) -> pd.DataFrame:
    """Calcule les features pour la similarité des joueurs"""
    features = df.copy()
    
    # Normalisation des stats
    for col in ['points_per_game', 'assists_per_game', 'rebounds_per_game']:
        if col in features.columns:
            features[f'{col}_normalized'] = (features[col] - features[col].mean()) / features[col].std()
    
    # Feature composite: score d'impact
    if all(col in features.columns for col in ['points_per_game', 'assists_per_game', 'rebounds_per_game']):
        features['impact_score'] = (
            features['points_per_game'] * 0.5 +
            features['assists_per_game'] * 0.3 +
            features['rebounds_per_game'] * 0.2
        )
    
    return features

def setup_logging(log_level: str = "INFO", log_file: Optional[str] = None):
    """Configure le logging pour l'application"""
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(log_file) if log_file else logging.NullHandler()
        ]
    )

class Timer:
    """Context manager pour mesurer le temps d'exécution"""
    def __init__(self, name: str = "Operation"):
        self.name = name
    
    def __enter__(self):
        self.start = datetime.now()
        return self
    
    def __exit__(self, *args):
        self.end = datetime.now()
        self.elapsed = (self.end - self.start).total_seconds()
        logger.info(f"{self.name} took {self.elapsed:.2f} seconds")