"""
DAG pour la validation de la qualité des données
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.dummy import DummyOperator
from great_expectations.core import ExpectationSuite
import pandas as pd
import logging

logger = logging.getLogger(__name__)

default_args = {
    'owner': 'data_quality',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

dag = DAG(
    'data_quality_checks',
    default_args=default_args,
    description='Run data quality checks daily',
    schedule_interval='0 8 * * *',  # Daily at 8 AM
    tags=['quality', 'validation']
)

def check_data_completeness(**context):
    """Vérifie la complétude des données"""
    import snowflake.connector
    import os
    
    conn = snowflake.connector.connect(
        account=os.getenv('SNOWFLAKE_ACCOUNT'),
        user=os.getenv('SNOWFLAKE_USER'),
        password=os.getenv('SNOWFLAKE_PASSWORD')
    )
    
    checks = {
        'football_matches': "SELECT COUNT(*) FROM FOOTBALL_MATCHES WHERE match_date >= DATEADD(day, -7, CURRENT_DATE())",
        'basketball_players': "SELECT COUNT(*) FROM BASKETBALL_PLAYERS WHERE ingestion_date >= DATEADD(day, -7, CURRENT_DATE())",
    }
    
    results = {}
    for table, query in checks.items():
        cursor = conn.cursor()
        cursor.execute(query)
        count = cursor.fetchone()[0]
        results[table] = count
        logger.info(f"{table}: {count} records in last 7 days")
        
        if count == 0:
            raise ValueError(f"No data found for {table} in last 7 days")
    
    conn.close()
    return results

def validate_statistical_properties(**context):
    """Valide les propriétés statistiques"""
    import snowflake.connector
    import os
    
    conn = snowflake.connector.connect(
        account=os.getenv('SNOWFLAKE_ACCOUNT'),
        user=os.getenv('SNOWFLAKE_USER'),
        password=os.getenv('SNOWFLAKE_PASSWORD')
    )
    
    # Vérifier les valeurs aberrantes
    query = """
    SELECT 
        AVG(points_per_game) as avg_pts,
        STDDEV(points_per_game) as std_pts,
        MIN(points_per_game) as min_pts,
        MAX(points_per_game) as max_pts
    FROM PLAYER_STATS
    WHERE season = '2024'
    """
    
    df = pd.read_sql(query, conn)
    
    # Les vérifications
    assert df['avg_pts'].iloc[0] > 0, "Average points should be > 0"
    assert df['max_pts'].iloc[0] <= 50, "Max points realistic?"
    
    logger.info(f"Statistical validation passed: {df.to_dict()}")
    conn.close()
    
    return True

def check_for_duplicates(**context):
    """Vérifie les doublons"""
    import snowflake.connector
    import os
    
    conn = snowflake.connector.connect(
        account=os.getenv('SNOWFLAKE_ACCOUNT'),
        user=os.getenv('SNOWFLAKE_USER'),
        password=os.getenv('SNOWFLAKE_PASSWORD')
    )
    
    query = """
    SELECT 
        player_id,
        COUNT(*) as duplicate_count
    FROM PLAYER_STATS
    GROUP BY player_id
    HAVING COUNT(*) > 1
    """
    
    df = pd.read_sql(query, conn)
    
    if len(df) > 0:
        logger.warning(f"Found {len(df)} duplicate player records")
        # Log duplicates for review
        df.to_csv('/tmp/duplicates.csv', index=False)
    
    conn.close()
    return len(df) == 0

start = DummyOperator(task_id='start', dag=dag)

check_completeness = PythonOperator(
    task_id='check_data_completeness',
    python_callable=check_data_completeness,
    provide_context=True,
    dag=dag
)

check_stats = PythonOperator(
    task_id='validate_statistical_properties',
    python_callable=validate_statistical_properties,
    provide_context=True,
    dag=dag
)

check_duplicates = PythonOperator(
    task_id='check_for_duplicates',
    python_callable=check_for_duplicates,
    provide_context=True,
    dag=dag
)

end = DummyOperator(task_id='end', dag=dag)

start >> [check_completeness, check_stats, check_duplicates] >> end