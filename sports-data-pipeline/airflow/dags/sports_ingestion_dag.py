"""
DAG pour l'ingestion quotidienne des données sportives
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.dummy import DummyOperator
from airflow.providers.amazon.aws.operators.s3 import S3CreateBucketOperator
from airflow.providers.snowflake.operators.snowflake import SnowflakeOperator
import sys
import os

sys.path.append('/opt/airflow')
from src.ingestion.football_api import FootballAPIClient
from src.ingestion.basketball_api import BasketballAPIClient
from src.ingestion.s3_uploader import S3Uploader

import logging
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

default_args = {
    'owner': 'data_team',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'email_on_failure': True,
    'email_on_retry': False,
    'email': ['admin@example.com'],
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
    'catchup': False
}

dag = DAG(
    'sports_data_ingestion',
    default_args=default_args,
    description='Ingest football and basketball data from APIs',
    schedule_interval='0 6 * * *',  # Daily at 6 AM
    tags=['sports', 'ingestion', 'daily']
)

def ingest_football_matches(**context):
    """Ingère les matchs de football"""
    client = FootballAPIClient(
        api_key=os.getenv('FOOTBALL_API_KEY'),
        base_url=os.getenv('FOOTBALL_BASE_URL')
    )
    
    uploader = S3Uploader(
        bucket_name=os.getenv('S3_BUCKET_RAW'),
        aws_access_key=os.getenv('AWS_ACCESS_KEY_ID'),
        aws_secret_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
        region=os.getenv('AWS_REGION')
    )
    
    competitions = ['PL', 'BL', 'SA', 'PD', 'FL1']
    all_matches = []
    
    for comp in competitions:
        logger.info(f"Ingesting {comp} matches")
        matches = client.get_matches(competition=comp, season='2024')
        all_matches.append(matches)
    
    import pandas as pd
    df = pd.concat(all_matches, ignore_index=True)
    
    # Upload to S3
    s3_path = uploader.upload_dataframe(
        df=df,
        sport='football',
        data_type='matches',
        date=context['ds']
    )
    
    context['task_instance'].xcom_push(key='s3_football_path', value=s3_path)
    logger.info(f"Uploaded {len(df)} football matches to {s3_path}")
    
    return s3_path

def ingest_basketball_data(**context):
    """Ingère les données basketball"""
    client = BasketballAPIClient(api_key=os.getenv('BASKETBALL_API_KEY'))
    
    uploader = S3Uploader(
        bucket_name=os.getenv('S3_BUCKET_RAW'),
        aws_access_key=os.getenv('AWS_ACCESS_KEY_ID'),
        aws_secret_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
        region=os.getenv('AWS_REGION')
    )
    
    # Get players
    players = client.get_players(per_page=500)
    
    # Upload to S3
    s3_path = uploader.upload_dataframe(
        df=players,
        sport='basketball',
        data_type='players',
        date=context['ds']
    )
    
    context['task_instance'].xcom_push(key='s3_basketball_path', value=s3_path)
    logger.info(f"Uploaded {len(players)} basketball players to {s3_path}")
    
    return s3_path

def transform_in_snowflake(**context):
    """Déclenche les transformations Snowflake"""
    # Récupérer les chemins S3 depuis XCom
    ti = context['task_instance']
    football_path = ti.xcom_pull(task_ids='ingest_football_matches', key='s3_football_path')
    basketball_path = ti.xcom_pull(task_ids='ingest_basketball_data', key='s3_basketball_path')
    
    logger.info(f"Transforming data from {football_path} and {basketball_path}")
    
    # Les transformations sont gérées par SnowflakeOperator
    return True

# Création des tâches
start = DummyOperator(task_id='start', dag=dag)

ingest_football = PythonOperator(
    task_id='ingest_football_matches',
    python_callable=ingest_football_matches,
    provide_context=True,
    dag=dag
)

ingest_basketball = PythonOperator(
    task_id='ingest_basketball_data',
    python_callable=ingest_basketball_data,
    provide_context=True,
    dag=dag
)

transform = PythonOperator(
    task_id='transform_in_snowflake',
    python_callable=transform_in_snowflake,
    provide_context=True,
    dag=dag
)

# SQL de transformation Snowflake
create_football_table = SnowflakeOperator(
    task_id='create_football_table',
    snowflake_conn_id='snowflake_default',
    sql="""
    CREATE TABLE IF NOT EXISTS FOOTBALL_MATCHES (
        match_id INTEGER,
        competition VARCHAR,
        home_team VARCHAR,
        away_team VARCHAR,
        home_score INTEGER,
        away_score INTEGER,
        match_date DATE,
        season VARCHAR,
        ingestion_date TIMESTAMP
    );
    """,
    dag=dag
)

create_basketball_table = SnowflakeOperator(
    task_id='create_basketball_table',
    snowflake_conn_id='snowflake_default',
    sql="""
    CREATE TABLE IF NOT EXISTS BASKETBALL_PLAYERS (
        player_id INTEGER,
        player_name VARCHAR,
        team VARCHAR,
        position VARCHAR,
        height VARCHAR,
        weight INTEGER,
        season VARCHAR,
        ingestion_date TIMESTAMP
    );
    """,
    dag=dag
)

end = DummyOperator(task_id='end', dag=dag)

# Définition des dépendances
start >> [ingest_football, ingest_basketball] >> transform
transform >> [create_football_table, create_basketball_table] >> end