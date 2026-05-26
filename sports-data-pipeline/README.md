# 🏀⚽ Sports Data Pipeline - End-to-End Analytics Platform

[![Python 3.10](https://img.shields.io/badge/python-3.10-blue.svg)](https://www.python.org/)
[![Airflow](https://img.shields.io/badge/Airflow-2.8.0-green.svg)](https://airflow.apache.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.29.0-red.svg)](https://streamlit.io/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

## Vue d'ensemble

Plateforme complète de données sportives avec :
- **Ingestion automatique** via APIs sportives (Football-Data.org, BallDontLie.io)
- **Stockage scalable** sur AWS S3 + Data Warehouse Snowflake
- **Orchestration quotidienne** avec Apache Airflow
- **ML Models** : Recommandation de joueurs similaires (scikit-learn)
- **Dashboards** : Streamlit interactif + Power BI

##  Architecture
┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│ APIs │────▶│ Airflow │────▶│ S3 │────▶│ Snowflake │
│ Sportives │ │ (DAGs) │ │ (Raw Data) │ │ (DW) │
└─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘
│
▼
┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│ Power BI │◀────│ Streamlit │◀────│ Models │◀────│ Training │
│ Dashboard │ │ Dashboard │ │ Scikit │ │ Pipeline │
└─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘


## Quick Start

```bash
# 1. Cloner
git clone https://github.com/yourusername/sports-data-pipeline.git
cd sports-data-pipeline

# 2. Configurer les variables d'environnement
cp .env.example .env
# Éditer .env avec vos clés API

# 3. Lancer avec Docker
docker-compose up -d

# 4. Accéder aux services
# Airflow: http://localhost:8080 (admin/admin)
# Streamlit: http://localhost:8501

📊 Fonctionnalités
1. Pipeline de données
Composant	Technologie	Description
Ingestion	Python + Requests	Récupération matchs/stats
Stockage	AWS S3	Partitionné par sport/date
Transformation	Snowflake SQL	Nettoyage et agrégation
Orchestration	Airflow	Schedule quotidien
2. Modèles ML
Player Similarity Recommender
python
from src.models.player_similarity import PlayerSimilarityRecommender

recommender = PlayerSimilarityRecommender()
recommender.fit(player_stats_df)
similar_players = recommender.recommend_similar_players(player_id=42, top_n=5)
Features utilisées:

Points, rebounds, assists par match

Pourcentages de tirs (FG, 3PT, FT)

Rating d'efficacité

Minutes jouées

Content Recommender
TF-IDF + Cosine Similarity

Profils utilisateur personnalisés

Hybrid (content-based + collaborative)

3. Dashboards
Streamlit (6 modules interactifs):

🔍 Player Similarity Search

📊 Team Performance Analytics

📈 Season Trends

🎯 Personalized Recommendations

🏆 Player Comparison

📉 Advanced Stats

Power BI:

KPIs executives

Tendances saisonnières

Comparaisons équipes

📁 Structure du projet
text
sports-data-pipeline/
├── airflow/                    # Orchestration
│   ├── dags/                   # DAGs Airflow
│   │   ├── sports_ingestion_dag.py
│   │   ├── ml_training_dag.py
│   │   └── quality_check_dag.py
│   └── Dockerfile
├── src/
│   ├── ingestion/              # API clients
│   │   ├── football_api.py
│   │   ├── basketball_api.py
│   │   └── s3_uploader.py
│   ├── models/                 # ML Models
│   │   ├── player_similarity.py
│   │   ├── content_recommender.py
│   │   └── team_clustering.py
│   └── dashboard/              # Streamlit
│       ├── streamlit_app.py
│       └── pages/
├── docker-compose.yml
├── requirements.txt
└── .env.example
🔧 Configuration
APIs nécessaires
Football-Data.org : S'inscrire

BallDontLie.io : API Key gratuite

Base de données Snowflake
sql
-- Créer les tables nécessaires
CREATE DATABASE SPORTS_DB;
CREATE SCHEMA PUBLIC;

CREATE TABLE PLAYER_STATS (
    player_id INT,
    player_name VARCHAR,
    team VARCHAR,
    points_per_game FLOAT,
    rebounds_per_game FLOAT,
    assists_per_game FLOAT,
    season VARCHAR,
    updated_at TIMESTAMP
);

CREATE TABLE MATCH_HISTORY (
    match_id INT,
    date DATE,
    home_team VARCHAR,
    away_team VARCHAR,
    home_score INT,
    away_score INT,
    competition VARCHAR
);
🧪 Tests
bash
# Installer les dépendances de test
pip install pytest pytest-cov

# Lancer les tests
pytest tests/ -v --cov=src

# Test spécifique des modèles
pytest tests/test_models.py -v
📈 Monitoring
Airflow : Monitoring des DAGs et retries automatiques

Logs : Centralisés dans logs/

Alertes : Email sur échec (configurable)

🚢 Déploiement
Option 1: Local (Docker)
bash
docker-compose up -d
Option 2: AWS (Production)
bash
# Déployer avec Terraform
cd terraform/
terraform apply

# Pusher les images Docker
aws ecr push sports-pipeline:latest
Option 3: Streamlit Cloud
Pousser sur GitHub

Connecter sur share.streamlit.io

Configurer les secrets

🤝 Contribution
Fork le projet

Créer une branche (git checkout -b feature/AmazingFeature)

Commit (git commit -m 'Add AmazingFeature')

Push (git push origin feature/AmazingFeature)

Ouvrir une Pull Request

📝 License
Distributed under the MIT License.

📧 Contact
Your Name - @yourtwitter - email@example.com

Project Link: https://github.com/yourusername/sports-data-pipeline