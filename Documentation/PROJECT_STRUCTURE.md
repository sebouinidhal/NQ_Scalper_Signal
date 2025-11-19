# 📁 NQ SCALPER SIGNAL - STRUCTURE DU PROJET

## Architecture Complète

```
NQ_Scalper_Signal/
│
├── 📋 README.md                          # Documentation principale
├── 📋 ARCHITECTURE.md                    # Ce fichier - Architecture détaillée
├── 📋 .env.example                       # Template variables environnement
├── 📋 requirements.txt                   # Dependencies Python
├── 📋 .gitignore                         # Git ignore file
│
├── 📂 config/                            # Configuration
│   ├── __init__.py
│   ├── settings.py                       # Settings globaux
│   └── api_config.py                     # Config API InsightSentry
│
├── 📂 data/                              # Données & Database
│   ├── database.db                       # SQLite database (créée automatiquement)
│   ├── cache/                            # Cache API responses
│   └── logs/                             # Logs système
│
├── 📂 src/                               # Code source principal
│   │
│   ├── 📂 api/                           # API Client Layer
│   │   ├── __init__.py
│   │   ├── client.py                     # InsightSentry client wrapper
│   │   ├── rate_limiter.py               # Rate limiting (80 req/min)
│   │   ├── cache_manager.py              # Smart caching
│   │   └── websocket_client.py           # WebSocket pour real-time
│   │
│   ├── 📂 data_pipeline/                 # Data Ingestion & Processing
│   │   ├── __init__.py
│   │   ├── database.py                   # Database schema & ops
│   │   ├── downloader.py                 # Historical data download
│   │   ├── aggregator.py                 # Bars aggregation (minute→daily)
│   │   ├── continuous_contract.py        # Gestion NQ1! continuous
│   │   └── validator.py                  # Data quality checks
│   │
│   ├── 📂 features/                      # Feature Engineering
│   │   ├── __init__.py
│   │   ├── price_features.py             # day_range_pct, body_pct, etc.
│   │   ├── ib_features.py                # Initial Balance features
│   │   ├── inside_day_features.py        # Inside day detection & streak
│   │   ├── context_features.py           # Previous days context
│   │   ├── volume_features.py            # Volume patterns
│   │   ├── news_features.py              # Economic events calendar
│   │   └── feature_calculator.py         # Main orchestrator
│   │
│   ├── 📂 labeling/                      # Day Type Labeling
│   │   ├── __init__.py
│   │   ├── auto_labeler.py               # Rules-based auto-labeling
│   │   ├── review_tool.py                # Manual review UI (PyQt6)
│   │   └── label_manager.py              # Label CRUD operations
│   │
│   ├── 📂 ml/                            # Machine Learning
│   │   ├── __init__.py
│   │   ├── trainer.py                    # Model training pipeline
│   │   ├── evaluator.py                  # Model evaluation
│   │   ├── models/                       # Model definitions
│   │   │   ├── __init__.py
│   │   │   ├── random_forest.py
│   │   │   ├── xgboost_model.py
│   │   │   └── ensemble.py
│   │   └── feature_importance.py         # Feature analysis
│   │
│   ├── 📂 prediction/                    # Prediction Engine
│   │   ├── __init__.py
│   │   ├── predictor.py                  # Day type prediction
│   │   ├── confidence.py                 # Confidence scoring
│   │   └── liquidity_predictor.py        # Macro liquidity prediction
│   │
│   ├── 📂 commentary/                    # Commentary Generation
│   │   ├── __init__.py
│   │   ├── engine.py                     # Main commentary engine
│   │   ├── rules_engine.py               # Context evaluation
│   │   ├── templates.py                  # Text templates
│   │   └── formatter.py                  # Output formatting
│   │
│   ├── 📂 dashboard/                     # PyQt6 Dashboard
│   │   ├── __init__.py
│   │   ├── main_window.py                # Main application window
│   │   ├── day_type_panel.py             # Day Type display
│   │   ├── macro_panel.py                # Macro/Liquidity display
│   │   ├── chart_widget.py               # Price charts
│   │   ├── alerts_panel.py               # Alerts display
│   │   └── styles/                       # UI Styling
│   │       ├── __init__.py
│   │       └── dark_theme.py
│   │
│   ├── 📂 alerts/                        # Alert System
│   │   ├── __init__.py
│   │   ├── alert_manager.py              # Alert orchestrator
│   │   ├── conditions.py                 # Alert conditions
│   │   ├── notifier.py                   # Sound & visual notifications
│   │   └── sounds/                       # Alert sounds (.wav files)
│   │
│   └── 📂 utils/                         # Utilities
│       ├── __init__.py
│       ├── logger.py                     # Logging configuration
│       ├── date_utils.py                 # Date/time helpers
│       └── validators.py                 # Data validators
│
├── 📂 tests/                             # Unit Tests
│   ├── __init__.py
│   ├── test_api_client.py
│   ├── test_features.py
│   ├── test_labeling.py
│   └── test_ml_models.py
│
├── 📂 scripts/                           # Standalone Scripts
│   ├── 00_test_api.py                    # Test API connectivity
│   ├── 01_initial_download.py            # Download historical data
│   ├── 02_calculate_features.py          # Calculate all features
│   ├── 03_auto_label.py                  # Auto-label all days
│   ├── 04_train_model.py                 # Train ML models
│   ├── 05_backtest.py                    # Backtest predictions
│   └── 99_morning_briefing.py            # Generate morning briefing
│
├── 📂 models/                            # Saved ML Models
│   └── .gitkeep
│
└── 📂 notebooks/                         # Jupyter Notebooks (analysis)
    ├── data_exploration.ipynb
    ├── feature_analysis.ipynb
    └── model_evaluation.ipynb
```

## 🔄 Data Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                    INSIGHTSENTRY API                            │
│  /series (recent) | /history (archive) | /quotes (realtime)    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                      API CLIENT LAYER                           │
│  Rate Limiter (80/min) | Cache Manager | WebSocket Client      │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                    DATA PIPELINE LAYER                          │
│  Downloader → Validator → Aggregator → Database                │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                   FEATURE ENGINEERING LAYER                     │
│  45 Day Type Features + 35 Macro Features                       │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                      LABELING LAYER                             │
│  Auto-Label (rules) → Manual Review → Confirmed Labels         │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                    MACHINE LEARNING LAYER                       │
│  RandomForest + XGBoost + Ensemble → Trained Models            │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                      PREDICTION LAYER                           │
│  Day Type Predictor | Liquidity Predictor | Confidence Scorer  │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                    COMMENTARY ENGINE                            │
│  ML Processor → Rules Engine → Templates → Formatted Output    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ↓
┌─────────────────────────────────────────────────────────────────┐
│                      DASHBOARD (PyQt6)                          │
│  Day Type Panel | Macro Panel | Charts | Alerts                │
└─────────────────────────────────────────────────────────────────┘
```

## 🚀 Deployment Strategy

### Phase 1: Foundation (Week 1-2)
- API client with rate limiting
- Database setup
- Historical data download (3-4 years)
- Data validation

### Phase 2: Features (Week 2-3)
- Calculate 10 core features MVP
- Validate calculations
- Expand to full 45 features

### Phase 3: ML Training (Week 3-5)
- Auto-labeling
- Manual review
- Model training
- Evaluation

### Phase 4: Prediction & Commentary (Week 5-6)
- Prediction engine
- Commentary generation
- Morning briefing system

### Phase 5: Dashboard (Week 6-8)
- PyQt6 UI
- Real-time monitoring
- Alert system

### Phase 6: Live Testing (Week 8+)
- Paper trading
- Continuous improvement
- Feature refinement

## 🔧 Technologies

- **Python 3.9+**
- **Data**: pandas, numpy
- **ML**: scikit-learn, xgboost, lightgbm
- **Database**: SQLite3
- **API**: requests, websockets
- **UI**: PyQt6
- **Visualization**: matplotlib, plotly
- **Testing**: pytest

## 📊 Database Schema

Voir `src/data_pipeline/database.py` pour le schéma complet SQLite.

Tables principales:
- `bars` - Raw OHLCV data
- `daily_aggregated` - Daily metrics + ADR
- `features_day_type` - 45 features pour ML
- `features_macro` - 35 features macro
- `labels` - Day type labels
- `predictions` - ML predictions
- `liquidity_levels` - PDH/PDL/PWH/PWL tracking
- `api_cache` - API response cache

## 🎯 Key Features

### Rate Limiting
80 requests/minute enforced avec queue system

### Smart Caching
- Daily bars: 24h TTL
- Minute bars: 1h TTL
- Real-time: No cache

### WebSocket Support
Real-time data avec 0 HTTP requests après setup

### Continuous Contracts
NQ1! et NQ2! gérés automatiquement par InsightSentry

### Robust Error Handling
Retry logic, validation, logging complet
