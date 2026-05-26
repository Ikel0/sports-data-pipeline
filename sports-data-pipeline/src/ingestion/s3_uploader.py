import boto3
import pandas as pd
from io import BytesIO, StringIO
from datetime import datetime
from typing import Optional, List
import logging

logger = logging.getLogger(__name__)

class S3Uploader:
    """Gère l'upload et le download des données vers/depuis S3"""
    
    def __init__(self, bucket_name: str, aws_access_key: str, aws_secret_key: str, region: str = 'eu-west-3'):
        self.bucket_name = bucket_name
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=aws_access_key,
            aws_secret_access_key=aws_secret_key,
            region_name=region
        )
    
    def upload_dataframe(self, df: pd.DataFrame, sport: str, data_type: str, date: datetime) -> str:
        """
        Upload un DataFrame vers S3 au format Parquet
        
        Args:
            df: DataFrame à uploader
            sport: 'football' ou 'basketball'
            data_type: 'matches', 'players', 'stats'
            date: Date de l'ingestion
        
        Returns:
            Chemin S3 du fichier
        """
        # Partitionnement: sport/type/year/month/day/
        s3_key = f"{sport}/{data_type}/{date.year}/{date.month:02d}/{date.day:02d}/data_{date.strftime('%Y%m%d_%H%M%S')}.parquet"
        
        # Conversion en Parquet
        buffer = BytesIO()
        df.to_parquet(buffer, index=False, compression='snappy')
        buffer.seek(0)
        
        # Upload
        self.s3_client.upload_fileobj(buffer, self.bucket_name, s3_key)
        
        logger.info(f"✅ Uploaded {len(df)} rows to s3://{self.bucket_name}/{s3_key}")
        return f"s3://{self.bucket_name}/{s3_key}"
    
    def upload_json(self, data: dict, sport: str, data_type: str, date: datetime) -> str:
        """Upload des données JSON vers S3"""
        import json
        
        s3_key = f"{sport}/{data_type}/{date.year}/{date.month:02d}/{date.day:02d}/data_{date.strftime('%Y%m%d_%H%M%S')}.json"
        
        json_str = json.dumps(data, default=str)
        buffer = BytesIO(json_str.encode())
        
        self.s3_client.upload_fileobj(buffer, self.bucket_name, s3_key)
        logger.info(f"✅ Uploaded JSON to s3://{self.bucket_name}/{s3_key}")
        
        return f"s3://{self.bucket_name}/{s3_key}"
    
    def download_dataframe(self, s3_key: str) -> pd.DataFrame:
        """Télécharge un DataFrame depuis S3"""
        response = self.s3_client.get_object(Bucket=self.bucket_name, Key=s3_key)
        return pd.read_parquet(BytesIO(response['Body'].read()))
    
    def list_files(self, prefix: str) -> List[str]:
        """Liste les fichiers dans un préfixe S3"""
        response = self.s3_client.list_objects_v2(Bucket=self.bucket_name, Prefix=prefix)
        return [obj['Key'] for obj in response.get('Contents', [])]
    
    def file_exists(self, s3_key: str) -> bool:
        """Vérifie si un fichier existe dans S3"""
        try:
            self.s3_client.head_object(Bucket=self.bucket_name, Key=s3_key)
            return True
        except:
            return False
    
    def delete_file(self, s3_key: str) -> bool:
        """Supprime un fichier de S3"""
        try:
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=s3_key)
            logger.info(f"🗑️ Deleted s3://{self.bucket_name}/{s3_key}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete {s3_key}: {e}")
            return False