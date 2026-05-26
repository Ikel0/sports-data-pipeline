-- =====================================================
-- Snowflake Transformations pour Sports Data Pipeline
-- =====================================================

-- 1. Création de la base de données et du schéma
CREATE DATABASE IF NOT EXISTS SPORTS_DB;
CREATE SCHEMA IF NOT EXISTS SPORTS_DB.PUBLIC;
USE WAREHOUSE SPORTS_WH;
USE DATABASE SPORTS_DB;
USE SCHEMA PUBLIC;

-- =====================================================
-- TABLES FACT
-- =====================================================

-- Table des matchs de football
CREATE OR REPLACE TABLE FOOTBALL_MATCHES (
    match_id INTEGER PRIMARY KEY,
    competition_code VARCHAR(10),
    competition_name VARCHAR(100),
    season VARCHAR(20),
    match_date DATE,
    home_team_id INTEGER,
    home_team_name VARCHAR(100),
    away_team_id INTEGER,
    away_team_name VARCHAR(100),
    home_score INTEGER,
    away_score INTEGER,
    winner VARCHAR(50),
    status VARCHAR(50),
    attendance INTEGER,
    referee VARCHAR(100),
    ingestion_timestamp TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);

-- Table des joueurs basketball
CREATE OR REPLACE TABLE BASKETBALL_PLAYERS (
    player_id INTEGER PRIMARY KEY,
    first_name VARCHAR(50),
    last_name VARCHAR(50),
    full_name VARCHAR(100),
    team_id INTEGER,
    team_name VARCHAR(100),
    position VARCHAR(10),
    height VARCHAR(10),
    weight INTEGER,
    jersey_number INTEGER,
    college VARCHAR(100),
    country VARCHAR(50),
    draft_year INTEGER,
    draft_round INTEGER,
    draft_number INTEGER,
    season VARCHAR(20),
    ingestion_timestamp TIMESTAMP
);

-- Table des stats joueurs (agrégées)
CREATE OR REPLACE TABLE PLAYER_STATS_AGG (
    stat_id INTEGER IDENTITY,
    player_id INTEGER,
    player_name VARCHAR(100),
    season VARCHAR(20),
    team VARCHAR(100),
    games_played INTEGER,
    minutes_per_game FLOAT,
    points_per_game FLOAT,
    rebounds_per_game FLOAT,
    assists_per_game FLOAT,
    steals_per_game FLOAT,
    blocks_per_game FLOAT,
    turnovers_per_game FLOAT,
    field_goal_pct FLOAT,
    three_point_pct FLOAT,
    free_throw_pct FLOAT,
    efficiency_rating FLOAT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP(),
    FOREIGN KEY (player_id) REFERENCES BASKETBALL_PLAYERS(player_id)
);

-- Table des préférences utilisateur (pour recommandation)
CREATE OR REPLACE TABLE USER_PREFERENCES (
    user_id VARCHAR(100),
    sport VARCHAR(50),
    favorite_team VARCHAR(100),
    favorite_player INTEGER,
    content_type VARCHAR(50),
    preference_score FLOAT,
    last_updated TIMESTAMP,
    PRIMARY KEY (user_id, sport)
);

-- =====================================================
-- VUES ANALYTIQUES
-- =====================================================

-- Vue: Performance équipes (football)
CREATE OR REPLACE VIEW TEAM_PERFORMANCE_FOOTBALL AS
SELECT 
    competition_code,
    season,
    home_team_name as team_name,
    COUNT(*) as matches_played,
    SUM(CASE WHEN winner = home_team_name THEN 1 ELSE 0 END) as wins,
    SUM(CASE WHEN winner IS NULL THEN 1 ELSE 0 END) as draws,
    SUM(CASE WHEN winner != home_team_name AND winner IS NOT NULL THEN 1 ELSE 0 END) as losses,
    SUM(home_score) as goals_scored,
    SUM(away_score) as goals_conceded,
    SUM(home_score) - SUM(away_score) as goal_difference,
    ROUND(AVG(home_score), 2) as avg_goals_scored,
    ROUND(AVG(away_score), 2) as avg_goals_conceded
FROM FOOTBALL_MATCHES
GROUP BY competition_code, season, home_team_name;

-- Vue: Top joueurs par statistique
CREATE OR REPLACE VIEW TOP_PLAYERS_BY_CATEGORY AS
SELECT 
    'Points' as category,
    player_name,
    team,
    points_per_game as value,
    RANK() OVER (ORDER BY points_per_game DESC) as rank
FROM PLAYER_STATS_AGG
WHERE games_played >= 10
UNION ALL
SELECT 
    'Rebounds',
    player_name,
    team,
    rebounds_per_game,
    RANK() OVER (ORDER BY rebounds_per_game DESC)
FROM PLAYER_STATS_AGG
WHERE games_played >= 10
UNION ALL
SELECT 
    'Assists',
    player_name,
    team,
    assists_per_game,
    RANK() OVER (ORDER BY assists_per_game DESC)
FROM PLAYER_STATS_AGG
WHERE games_played >= 10;

-- =====================================================
-- STORED PROCEDURES
-- =====================================================

-- Procédure: Refresh des stats joueurs
CREATE OR REPLACE PROCEDURE REFRESH_PLAYER_STATS()
RETURNS STRING
LANGUAGE JAVASCRIPT
AS
$$
    var result = [];
    
    // Supprimer les anciennes stats
    var truncate_query = "TRUNCATE TABLE PLAYER_STATS_AGG";
    snowflake.execute({sqlText: truncate_query});
    
    // Recalculer les stats depuis les données brutes
    var insert_query = `
        INSERT INTO PLAYER_STATS_AGG (player_id, player_name, season, team, games_played, 
                                       minutes_per_game, points_per_game, rebounds_per_game, 
                                       assists_per_game, steals_per_game, blocks_per_game,
                                       turnovers_per_game, field_goal_pct, three_point_pct,
                                       free_throw_pct, efficiency_rating)
        SELECT 
            p.player_id,
            p.full_name as player_name,
            '2024' as season,
            p.team_name as team,
            COUNT(DISTINCT g.game_id) as games_played,
            AVG(s.minutes) as minutes_per_game,
            AVG(s.points) as points_per_game,
            AVG(s.rebounds) as rebounds_per_game,
            AVG(s.assists) as assists_per_game,
            AVG(s.steals) as steals_per_game,
            AVG(s.blocks) as blocks_per_game,
            AVG(s.turnovers) as turnovers_per_game,
            AVG(s.fg_pct) as field_goal_pct,
            AVG(s.three_pct) as three_point_pct,
            AVG(s.ft_pct) as free_throw_pct,
            AVG(s.pts + s.rebounds + s.assists + s.steals + s.blocks - s.turnovers) as efficiency_rating
        FROM BASKETBALL_PLAYERS p
        JOIN PLAYER_GAME_STATS s ON p.player_id = s.player_id
        JOIN GAMES g ON s.game_id = g.game_id
        WHERE g.season = '2024'
        GROUP BY p.player_id, p.full_name, p.team_name
    `;
    
    snowflake.execute({sqlText: insert_query});
    
    return "Player stats refreshed successfully";
$$;

-- =====================================================
-- TÂCHES PLANIFIÉES (Snowflake Tasks)
-- =====================================================

-- Tâche quotidienne de refresh
CREATE OR REPLACE TASK REFRESH_STATS_TASK
    WAREHOUSE = SPORTS_WH
    SCHEDULE = 'USING CRON 0 7 * * * UTC'
AS
    CALL REFRESH_PLAYER_STATS();

-- Activer la tâche
ALTER TASK REFRESH_STATS_TASK RESUME;

-- =====================================================
-- STREAMLITS (Change Data Capture)
-- =====================================================

-- Stream pour capturer les changements dans les matchs
CREATE OR REPLACE STREAM MATCHES_STREAM ON TABLE FOOTBALL_MATCHES;

-- Stream pour les stats joueurs
CREATE OR REPLACE STREAM PLAYER_STATS_STREAM ON TABLE PLAYER_STATS_AGG;