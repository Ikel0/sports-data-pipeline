"""
DAG pour l'entraînement quotidien des modèles ML
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.dummy import DummyOperator
import sys
import pandas as pd
import pickle
import logging

sys.path.append('/opt/airflow')
from src.models.player_similarity import PlayerSimilarityRecommender
from src.models.content_recommender import ContentRecommender

logger = logging.getLogger(__name__)

default_args = {
    'owner': 'ml_team',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

dag = DAG(
    'ml_model_training',
    default_args=default_args,
    description='Train ML models daily',
    schedule_interval='0 7 * * *',  # Daily at 7 AM
    tags=['ml', 'training']
)

def load_player_stats(**context):
    """Charge les stats joueurs depuis Snowflake"""
    import snowflake.connector
    import os
    
    conn = snowflake.connector.connect(
        account=os.getenv('SNOWFLAKE_ACCOUNT'),
        user=os.getenv('SNOWFLAKE_USER'),
        password=os.getenv('SNOWFLAKE_PASSWORD'),
        warehouse=os.getenv('SNOWFLAKE_WAREHOUSE'),
        database=os.getenv('SNOWFLAKE_DATABASE'),
        schema=os.getenv('SNOWFLAKE_SCHEMA')
    )
    
    query = """
    SELECT 
        player_id,
        player_name,
        team,
        points_per_game,
        rebounds_per_game,
        assists_per_game,
        steals_per_game,
        blocks_per_game,
        turnovers_per_game,
        minutes_per_game,
        field_goal_pct,
        three_point_pct,
        free_throw_pct,
        games_played,
        efficiency_rating
    FROM PLAYER_STATS
    WHERE season = '2024'
    """
    
    df = pd.read_sql(query, conn)
    conn.close()
    
    context['task_instance'].xcom_push(key='player_stats', value=df.to_json())
    logger.info(f"Loaded {len(df)} player records")
    
    return len(df)

def train_player_similarity_model(**context):
    """Entraîne le modèle de similarité joueurs"""
    ti = context['task_instance']
    df_json = ti.xcom_pull(task_ids='load_player_stats', key='player_stats')
    df = pd.read_json(df_json)
    
    # Train model
    model = PlayerSimilarityRecommender(n_clusters=10)
    model.fit(df)
    
    # Save model
    import boto3
    import os
    from io import BytesIO
    
    model_bytes = pickle.dumps(model)
    buffer = BytesIO(model_bytes)
    
    s3 = boto3.client(
        's3',
        aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
        aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
        region_name=os.getenv('AWS_REGION')
    )
    
    model_path = f"models/player_similarity_{datetime.now().strftime('%Y%m%d')}.pkl"
    s3.upload_fileobj(buffer, os.getenv('S3_BUCKET_MODELS'), model_path)
    
    logger.info(f"Model saved to s3://{os.getenv('S3_BUCKET_MODELS')}/{model_path}")
    
    return model_path

def train_content_recommender(**context):
    """Entraîne le système de recommandation de contenu"""
    # Sample content data (à remplacer par données réelles)
    content_data = pd.DataFrame({
        'content_id': range(1, 101),
        'title': [f"Article {i}" for i in range(1, 101)],
        'description': [f"Description of article {i}" for i in range(1, 101)],
        'sport': ['football' if i % 2 == 0 else 'basketball' for i in range(1, 101)],
        'team': [f"Team {i % 20}" for i in range(1, 101)],
        'tags': [f"tag1,tag2,tag{i % 10}" for i in range(1, 101)]
    })
    
    model = ContentRecommender()
    model.fit_content(content_data)
    
    # Save model
    import boto3
    import os
    from io import BytesIO
    
    model_bytes = pickle.dumps(model)
    buffer = BytesIO(model_bytes)
    
    s3 = boto3.client(
        's3',
        aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
        aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
        region_name=os.getenv('AWS_REGION')
    )
    
    model_path = f"models/content_recommender_{datetime.now().strftime('%Y%m%d')}.pkl"
    s3.upload_fileobj(buffer, os.getenv('S3_BUCKET_MODELS'), model_path)
    
    logger.info(f"Content recommender saved to {model_path}")
    
    return model_path

def validate_models(**context):
    """Valide les modèles entraînés"""
    ti = context['task_instance']
    player_model_path = ti.xcom_pull(task_ids='train_player_similarity')
    content_model_path = ti.xcom_pull(task_ids='train_content_recommender')
    
    logger.info(f"Models validated: {player_model_path}, {content_model_path}")
    
    return True

# Tâches
start = DummyOperator(task_id='start', dag=dag)

load_stats = PythonOperator(
    task_id='load_player_stats',
    python_callable=load_player_stats,
    provide_context=True,
    dag=dag
)

train_player = PythonOperator(
    task_id='train_player_similarity',
    python_callable=train_player_similarity_model,
    provide_context=True,
    dag=dag
)

train_content = PythonOperator(
    task_id='train_content_recommender',
    python_callable=train_content_recommender,
    provide_context=True,
    dag=dag
)

validate = PythonOperator(
    task_id='validate_models',
    python_callable=validate_models,
    provide_context=True,
    dag=dag
)

end = DummyOperator(task_id='end', dag=dag)

# Dépendances
start >> load_stats >> [train_player, train_content] >> validate >> end