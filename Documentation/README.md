# 🎯 NQ SCALPER SIGNAL - ML TRADING SYSTEM

Système de Machine Learning pour prédire le type de journée (Day Type Classification) et mapper la liquidité sur les futures NQ/ES.

**Objectif:** Éviter les pertes catastrophiques sur trend days en prédisant le comportement intraday AVANT l'ouverture RTH.

---

## 📊 QUICK START

### 1. Installation

```bash
# Clone/Create le projet
cd C:\Users\sboui\Documents\GitHub\NQ_Scalper_Signal

# Créer virtual environment
python -m venv venv
venv\Scripts\activate  # Windows

# Installer dependencies
pip install -r requirements.txt
```

### 2. Configuration

```bash
# Copier template .env
copy .env.example .env

# Éditer .env et ajouter votre API key
# INSIGHTSENTRY_API_KEY=your_key_here
```

### 3. Test API

```bash
# Test connexion et disponibilité données
python scripts/00_test_api.py
```

✅ **Si tests passent, vous êtes prêt!**

---

## 🏗️ ARCHITECTURE DU PROJET

```
NQ_Scalper_Signal/
├── config/              # Configuration
├── data/                # Database & cache
├── src/                 # Code source
│   ├── api/             # API client
│   ├── data_pipeline/   # Data ingestion
│   ├── features/        # Feature engineering
│   ├── labeling/        # Day type labeling
│   ├── ml/              # Machine learning
│   ├── prediction/      # Prediction engine
│   ├── commentary/      # Commentary generation
│   ├── dashboard/       # PyQt6 dashboard
│   └── alerts/          # Alert system
├── scripts/             # Standalone scripts
├── tests/               # Unit tests
└── models/              # Saved ML models
```

---

## 🚀 ROADMAP DE DÉVELOPPEMENT

### ✅ Phase 0: Setup (1-2 jours)
- [x] Structure projet créée
- [x] Dependencies installées
- [ ] API testée
- [ ] Configuration validée

**Scripts:** `00_test_api.py`

### 📦 Phase 1: Data Pipeline (3-5 jours)
**Objectif:** Télécharger et stocker données historiques

**Tâches:**
1. Download 3-4 ans de données NQ1! (daily + minute bars)
2. Valider qualité données (pas de gaps, rollover OK)
3. Aggregation daily
4. Calcul ADR (20 jours)

**Scripts:** `01_initial_download.py`

**Validation:**
```sql
SELECT COUNT(*) FROM daily_aggregated;  -- Should be ~1200+
SELECT MIN(date), MAX(date) FROM daily_aggregated;
```

### 🔧 Phase 2: Feature Engineering (5-7 jours)
**Objectif:** Calculer les 45 features Day Type

**MVP (10 features critiques):**
- day_range_pct
- body_pct
- close_position
- gap_pct
- is_inside_day
- inside_day_streak
- prev_day_type
- days_since_trend
- volume_vs_avg
- ib_range_pct

**Scripts:** `02_calculate_features.py`

**Validation:**
```python
import pandas as pd
df = pd.read_sql("SELECT * FROM features_day_type", conn)
print(df.describe())  # Check ranges sensés
print(df.isna().sum())  # No NaN acceptable
```

### 🏷️ Phase 3: Labeling (4-6 jours)
**Objectif:** Labeler 1200+ jours

**Approche:**
1. Auto-labeling avec rules (70-80% confidence)
2. Manual review pour low confidence
3. Validation distribution classes

**Types:** TREND_UP, TREND_DOWN, NORMAL, NEUTRAL, VARIATION, NON_TREND

**Scripts:** `03_auto_label.py`

**Validation:**
```sql
SELECT day_type, COUNT(*) as count, 
       AVG(confidence) as avg_confidence
FROM labels
GROUP BY day_type;
```

### 🤖 Phase 4: ML Training (5-8 jours)
**Objectif:** Train Day Type classifier

**Models:**
- RandomForest (baseline)
- XGBoost (performance)
- Ensemble (optimal)

**Scripts:** `04_train_model.py`

**Target Metrics:**
- Accuracy > 65%
- Precision/Recall balanced
- Feature importance analysée

### 🔮 Phase 5: Prediction & Commentary (3-5 jours)
**Objectif:** Morning briefing system

**Output Example:**
```
========================================
MORNING BRIEFING - November 20, 2025
========================================

DAY TYPE PREDICTION:
Primary: TREND DAY UP (68% confidence)

REASONING:
- Gap up +18 points (moderate)
- 2 inside days preceding (compression)
- Similar patterns: 73% trended up

STRATEGY:
✓ Look for pullback entries
✓ Avoid fading extremes
⚠️ Reduce size 50%
========================================
```

**Scripts:** `99_morning_briefing.py`

### 📊 Phase 6: Dashboard (4-6 jours)
**Objectif:** PyQt6 GUI

**Features:**
- Day Type prediction display
- Confidence visualization
- Real-time monitoring
- Alert system

### 🔬 Phase 7: Live Testing (Ongoing)
**Objectif:** Paper trading validation

---

## 🔑 KEY CONCEPTS

### Continuous Contracts (NQ1! vs NQ2!)

- **NQ1!** = Front month (most liquid) → **UTILISEZ CELUI-CI**
- **NQ2!** = Second month

InsightSentry gère rollover automatiquement. Pas besoin de back-adjustment manuel!

### Day Types (6 classes)

1. **TREND_DAY_UP** - Range > 80% ADR, close near high
2. **TREND_DAY_DOWN** - Range > 80% ADR, close near low
3. **NORMAL_DAY** - Range 60-80% ADR, balanced
4. **NORMAL_VARIATION** - Range 40-60% ADR, some bias
5. **NEUTRAL_DAY** - Range < 40% ADR, compression
6. **NON_TREND_DAY** - Normal range but choppy

### Rate Limiting (IMPORTANT!)

- Limite: **80 requests/minute**
- Buffer: Utilisé à 90% (72 req/min safe)
- Caching automatique pour minimiser requests
- Queue system pour throttling

**Budget Quotidien:**
- Morning briefing: ~5-8 requests
- RTH monitoring (10s polling): ~360 requests
- **Total: ~400 requests/day (50% budget)**

### Features Critiques

**Top 10 selon importance attendue:**
1. `inside_day_streak` - Compression → Breakout timing
2. `gap_pct` - Gap influence day type
3. `day_range_pct` - Volatility pattern
4. `prev_day_type` - Sequential patterns
5. `close_position` - Momentum continuation
6. `body_pct` - Directional strength
7. `ib_range_pct` - Early volatility indicator
8. `volume_vs_avg` - Participation level
9. `days_since_trend` - Cycle patterns
10. `overnight_range_pct` - Overnight momentum

---

## 📝 SCRIPTS DISPONIBLES

### Phase 0: Testing
```bash
python scripts/00_test_api.py
```
Teste API, valide données, comprend NQ1!/NQ2!

### Phase 1: Data Download
```bash
python scripts/01_initial_download.py
```
Download 3-4 ans de données historiques

### Phase 2: Features
```bash
python scripts/02_calculate_features.py
```
Calcule toutes les features

### Phase 3: Labeling
```bash
python scripts/03_auto_label.py
```
Auto-label + manual review tool

### Phase 4: Training
```bash
python scripts/04_train_model.py
```
Train ML models

### Phase 5: Backtest
```bash
python scripts/05_backtest.py
```
Backtest predictions sur test set

### Daily Usage: Morning Briefing
```bash
python scripts/99_morning_briefing.py
```
Génère briefing matinal (run avant 8:30 AM)

---

## 🧪 TESTING

```bash
# Run all tests
pytest tests/

# Run specific test
pytest tests/test_api_client.py

# With coverage
pytest --cov=src tests/
```

---

## 📊 DATABASE

SQLite database: `data/database.db`

**Tables principales:**
- `bars` - Raw OHLCV (minute bars)
- `daily_aggregated` - Daily metrics
- `features_day_type` - 45 features ML
- `labels` - Day type labels
- `predictions` - ML predictions
- `liquidity_levels` - PDH/PDL/PWH/PWL tracking

**Accès:**
```python
import sqlite3
import pandas as pd

conn = sqlite3.connect('data/database.db')
df = pd.read_sql("SELECT * FROM daily_aggregated LIMIT 10", conn)
print(df)
```

---

## ⚠️ IMPORTANT NOTES

### Ce que le système FAIT:
✅ Prédit type de journée avec confidence score
✅ Map liquidité (PDH, PDL, PWH, PWL)
✅ Génère commentary actionnable
✅ Alerts real-time

### Ce que le système NE FAIT PAS:
❌ Ne trade PAS automatiquement
❌ Ne place PAS d'ordres
❌ Ne garantit PAS 100% accuracy
❌ N'est PAS un get-rich-quick scheme

**Le système INFORME, vous TRADEZ.**

---

## 🤝 SUPPORT

Questions? Issues?
1. Check documentation complète: `PROJECT_STRUCTURE.md`
2. Review specs: Documents originaux (5000+ lignes)
3. Debug: Check logs in `data/logs/`

---

## 📈 SUCCESS METRICS

**Target Accuracy:** 65-70%
- Mieux que random guessing (16.6% pour 6 classes)
- Assez pour éviter 50% pertes trend days

**ROI Attendu:**
- Avant système: -150 ticks/trend day × 12/mois = -1800 ticks
- Avec système (70% accuracy): -450 ticks = **75% reduction**
- **Saving: ~$675/mois sur micro contracts**

---

## 🚀 LET'S GO!

```bash
# Start here
python scripts/00_test_api.py
```

**Good luck! 🎯**
