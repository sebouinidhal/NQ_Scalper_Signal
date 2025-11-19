"""
Database Schema pour NQ Scalper Signal
SQLite database avec toutes les tables nécessaires
"""

import sqlite3
import logging
from typing import Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class Database:
    """
    Database manager pour le projet
    
    Gère toutes les opérations CRUD et le schéma SQLite
    """
    
    def __init__(self, db_path: str):
        """
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.conn = None
        
        # Créer répertoire si nécessaire
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Connect et initialize
        self.connect()
        self.create_tables()
    
    def connect(self):
        """Connect to database"""
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row  # Return rows as dicts
        logger.info(f"Connected to database: {self.db_path}")
    
    def create_tables(self):
        """Create all tables if they don't exist"""
        
        # ====================================================================
        # TABLE: bars - Raw OHLCV data (minute bars)
        # ====================================================================
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS bars (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                timestamp INTEGER NOT NULL,
                bar_type TEXT NOT NULL,
                open REAL NOT NULL,
                high REAL NOT NULL,
                low REAL NOT NULL,
                close REAL NOT NULL,
                volume INTEGER NOT NULL,
                is_adjusted BOOLEAN DEFAULT 0,
                source TEXT DEFAULT 'insightsentry',
                UNIQUE(symbol, timestamp, bar_type)
            )
        """)
        
        # Indexes pour performance
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_bars_symbol_time 
            ON bars(symbol, timestamp)
        """)
        
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_bars_type 
            ON bars(bar_type)
        """)
        
        # ====================================================================
        # TABLE: daily_aggregated - Daily OHLCV + metrics
        # ====================================================================
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS daily_aggregated (
                date DATE PRIMARY KEY,
                symbol TEXT NOT NULL,
                
                -- OHLCV
                daily_open REAL NOT NULL,
                daily_high REAL NOT NULL,
                daily_low REAL NOT NULL,
                daily_close REAL NOT NULL,
                daily_volume INTEGER NOT NULL,
                
                -- Initial Balance (9:30-10:00)
                ib_high REAL,
                ib_low REAL,
                ib_range REAL,
                
                -- Context
                adr_20 REAL,
                
                -- Labels
                day_type TEXT,
                day_type_confidence REAL,
                
                -- Metadata
                open_type TEXT,
                close_type TEXT,
                is_inside_day BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # ====================================================================
        # TABLE: features_day_type - 45 features pour Day Type ML
        # ====================================================================
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS features_day_type (
                date DATE PRIMARY KEY,
                symbol TEXT NOT NULL,
                
                -- Price Structure (8 features)
                day_range_pct REAL,
                body_pct REAL,
                open_position REAL,
                close_position REAL,
                upper_wick_pct REAL,
                lower_wick_pct REAL,
                intraday_volatility REAL,
                directional_strength REAL,
                
                -- Initial Balance (5 features)
                ib_range_pct REAL,
                ib_extension_up_pct REAL,
                ib_extension_down_pct REAL,
                ib_breakout_time INTEGER,
                ib_position REAL,
                
                -- Open Characteristics (6 features)
                gap_pct REAL,
                gap_vs_adr REAL,
                open_drive_score REAL,
                open_test_score REAL,
                open_reject_score REAL,
                overnight_range_pct REAL,
                
                -- Context Previous Days (9 features)
                prev_day_type TEXT,
                prev_close_position REAL,
                prev_inside_day BOOLEAN,
                prev_range_pct REAL,
                days_since_trend INTEGER,
                trend_sequence TEXT,
                
                -- Inside Day Features (8 features)
                is_inside_day BOOLEAN,
                inside_day_streak INTEGER,
                inside_compression_pct REAL,
                compression_trend TEXT,
                prev_3days_context TEXT,
                days_since_last_breakout INTEGER,
                
                -- News/Events (3 features)
                has_scheduled_news BOOLEAN,
                news_importance INTEGER,
                time_until_news INTEGER,
                
                -- Volume Patterns (4 features)
                volume_vs_avg REAL,
                volume_distribution REAL,
                early_volume_ratio REAL,
                climax_volume INTEGER,
                
                -- Session Coverage (2 features)
                rth_vs_globex_range REAL,
                globex_direction TEXT,
                
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (date) REFERENCES daily_aggregated(date)
            )
        """)
        
        # ====================================================================
        # TABLE: features_macro - 35 features pour Macro/Liquidity
        # ====================================================================
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS features_macro (
                date DATE PRIMARY KEY,
                symbol TEXT NOT NULL,
                
                -- Liquidity Features (8)
                pdh_distance REAL,
                pdl_distance REAL,
                pwh_distance REAL,
                pwl_distance REAL,
                pmh_distance REAL,
                pml_distance REAL,
                sweep_probability REAL,
                reversal_distance_avg REAL,
                
                -- Market Structure (7)
                daily_trend TEXT,
                h4_trend TEXT,
                swing_high_count INTEGER,
                swing_low_count INTEGER,
                structure_break BOOLEAN,
                choch_detected BOOLEAN,
                fair_value_gaps INTEGER,
                
                -- Volume Profile (6)
                poc_position REAL,
                value_area_high REAL,
                value_area_low REAL,
                hvn_levels_count INTEGER,
                lvn_levels_count INTEGER,
                volume_distribution_shape TEXT,
                
                -- Context & Confluence (9)
                liquidity_confluence INTEGER,
                structure_confluence BOOLEAN,
                timeframe_alignment BOOLEAN,
                level_reaction_count INTEGER,
                average_reaction_size REAL,
                false_break_rate REAL,
                adr_ratio REAL,
                volatility_regime TEXT,
                trend_strength REAL,
                
                -- Participants Analysis (5)
                institutional_flow REAL,
                retail_sentiment REAL,
                time_participant_mix TEXT,
                smart_money_flow REAL,
                order_flow_toxicity REAL,
                
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (date) REFERENCES daily_aggregated(date)
            )
        """)
        
        # ====================================================================
        # TABLE: labels - Day Type Labels
        # ====================================================================
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS labels (
                date DATE PRIMARY KEY,
                symbol TEXT NOT NULL,
                label TEXT NOT NULL,
                confidence REAL,
                method TEXT,
                reviewed BOOLEAN DEFAULT 0,
                reviewer_notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (date) REFERENCES daily_aggregated(date)
            )
        """)
        
        # ====================================================================
        # TABLE: predictions - ML Predictions
        # ====================================================================
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prediction_date DATE NOT NULL,
                prediction_time TIMESTAMP NOT NULL,
                model_name TEXT NOT NULL,
                prediction_type TEXT NOT NULL,
                predicted_class TEXT NOT NULL,
                confidence REAL NOT NULL,
                all_probabilities TEXT,
                features_snapshot TEXT,
                actual_outcome TEXT,
                was_correct BOOLEAN,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_predictions_date 
            ON predictions(prediction_date)
        """)
        
        # ====================================================================
        # TABLE: liquidity_levels - Historical Liquidity Tracking
        # ====================================================================
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS liquidity_levels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE NOT NULL,
                symbol TEXT NOT NULL,
                level_type TEXT NOT NULL,
                level_price REAL NOT NULL,
                distance_at_open INTEGER,
                was_swept BOOLEAN DEFAULT 0,
                sweep_time TIME,
                reversal_distance INTEGER,
                reversal_time INTEGER,
                day_type TEXT,
                context_features TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(date, symbol, level_type)
            )
        """)
        
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_liquidity_level_type 
            ON liquidity_levels(level_type)
        """)
        
        # ====================================================================
        # TABLE: api_cache - API Response Cache (already created by CacheManager)
        # ====================================================================
        # Created by CacheManager, just ensure it exists
        
        # ====================================================================
        # TABLE: model_metadata - ML Model Tracking
        # ====================================================================
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS model_metadata (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                model_name TEXT NOT NULL,
                model_type TEXT NOT NULL,
                version TEXT NOT NULL,
                hyperparameters TEXT,
                features_used TEXT,
                training_date TIMESTAMP,
                accuracy REAL,
                precision_weighted REAL,
                recall_weighted REAL,
                f1_weighted REAL,
                confusion_matrix TEXT,
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(model_name, version)
            )
        """)
        
        self.conn.commit()
        logger.info("All database tables created/verified")
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")
    
    # ========================================================================
    # UTILITY METHODS
    # ========================================================================
    
    def execute(self, query, params=None):
        """Execute query and return cursor"""
        if params:
            return self.conn.execute(query, params)
        return self.conn.execute(query)
    
    def fetchone(self, query, params=None):
        """Execute and fetch one result"""
        cursor = self.execute(query, params)
        return cursor.fetchone()
    
    def fetchall(self, query, params=None):
        """Execute and fetch all results"""
        cursor = self.execute(query, params)
        return cursor.fetchall()
    
    def commit(self):
        """Commit transaction"""
        self.conn.commit()
    
    def get_table_info(self, table_name: str):
        """Get table schema info"""
        cursor = self.conn.execute(f"PRAGMA table_info({table_name})")
        return cursor.fetchall()
    
    def get_row_count(self, table_name: str) -> int:
        """Get number of rows in table"""
        cursor = self.conn.execute(f"SELECT COUNT(*) FROM {table_name}")
        return cursor.fetchone()[0]
    
    def vacuum(self):
        """Optimize database"""
        self.conn.execute("VACUUM")
        logger.info("Database optimized (VACUUM)")
