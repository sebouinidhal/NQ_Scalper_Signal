# ⚡ QUICK START GUIDE

Guide de démarrage rapide - À exécuter dans l'ordre

---

## 📋 PRÉREQUIS

- ✅ Python 3.9+
- ✅ API Key InsightSentry (Mega plan)
- ✅ Windows 10/11 (ou Linux/Mac avec adaptations path)

---

## 🚀 SETUP EN 5 MINUTES

### Étape 1: Créer la structure

```bash
# Naviguer vers le répertoire
cd C:\Users\sboui\Documents\GitHub\NQ_Scalper_Signal

# Créer virtual environment
python -m venv venv

# Activer
venv\Scripts\activate

# Installer requirements
pip install -r requirements.txt
```

### Étape 2: Configuration

```bash
# Copier template
copy .env.example .env

# Éditer .env dans VS Code ou notepad
notepad .env
```

**Mettre votre API key:**
```
INSIGHTSENTRY_API_KEY=eyJhbGciOiJIUzI1NiJ9.eyJ1dWlkIjoic2JvdWluaWRoYWxAZ21haWwuY29tIiwicGxhbiI6Im1lZ2EiLCJuZXdzZmVlZF9lbmFibGVkIjp0cnVlLCJ3ZWJzb2NrZXRfc3ltYm9scyI6MTIsIndlYnNvY2tldF9jb25uZWN0aW9ucyI6Mn0.6m3Q-Hj96Ty07wb1uQ-71YOrhiat1VwQCmtRdvgSGbM
```

### Étape 3: Créer les répertoires

```bash
mkdir data
mkdir data\logs
mkdir data\cache
mkdir models
```

### Étape 4: Organiser les fichiers

**Copiez les fichiers téléchargés dans:**

```
NQ_Scalper_Signal/
├── src/
│   └── api/
│       ├── rate_limiter.py          ← Copier ici
│       ├── cache_manager.py         ← Copier ici
│       └── insightsentry_client.py  ← Copier ici
│
├── src/
│   └── data_pipeline/
│       └── database.py              ← Copier ici
│
├── scripts/
│   └── 00_test_api.py               ← Copier ici
│
├── requirements.txt                 ← Copier ici
├── .env.example                     ← Copier ici
├── README.md                        ← Copier ici
├── PROJECT_STRUCTURE.md             ← Copier ici
└── ARCHITECTURE_DECISIONS.md        ← Copier ici
```

### Étape 5: Test API

```bash
# Dans chaque fichier Python, ajouter en haut:
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Puis run test
python scripts/00_test_api.py
```

---

## 🎯 PROCHAINES ÉTAPES

### Si test API réussit ✅

**Vous verrez:**
```
======================================================================
  InsightSentry API - COMPLETE TEST SUITE
======================================================================

TEST 1: Continuous Contracts (NQ1! vs NQ2!)
...
✅ ALL TESTS COMPLETED SUCCESSFULLY!
```

**→ Passez à Phase 1: Data Download**

### Si test API échoue ❌

**Erreurs communes:**

1. **API Key invalide**
   ```
   401 Unauthorized
   ```
   → Vérifier .env, copier exact la clé

2. **Module not found**
   ```
   ModuleNotFoundError: No module named 'xxx'
   ```
   → Réinstaller: `pip install -r requirements.txt`

3. **Import error**
   ```
   ImportError: cannot import name 'RateLimiter'
   ```
   → Vérifier structure fichiers (voir Étape 4)

---

## 📦 STRUCTURE FICHIERS MINIMUM

Pour que `00_test_api.py` marche:

```
NQ_Scalper_Signal/
├── venv/                      # Virtual environment
├── data/                      # Créé auto par script
├── .env                       # Avec votre API key
├── requirements.txt
│
├── src/
│   └── api/
│       ├── __init__.py        # Vide (créer si manque)
│       ├── rate_limiter.py
│       ├── cache_manager.py
│       └── insightsentry_client.py
│
└── scripts/
    └── 00_test_api.py
```

**Créer __init__.py files:**
```bash
# Windows
type nul > src\__init__.py
type nul > src\api\__init__.py

# Linux/Mac
touch src/__init__.py
touch src/api/__init__.py
```

---

## 🐛 DEBUGGING

### Activer logging détaillé

**Dans 00_test_api.py, ajouter en haut:**
```python
import logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

### Vérifier imports

```python
# test_imports.py
try:
    from src.api.rate_limiter import RateLimiter
    print("✓ RateLimiter OK")
except ImportError as e:
    print(f"✗ RateLimiter failed: {e}")

try:
    from src.api.cache_manager import CacheManager
    print("✓ CacheManager OK")
except ImportError as e:
    print(f"✗ CacheManager failed: {e}")

try:
    from src.api.insightsentry_client import InsightSentryClient
    print("✓ InsightSentryClient OK")
except ImportError as e:
    print(f"✗ InsightSentryClient failed: {e}")
```

### Test API key manuellement

```python
# test_api_key.py
import requests

API_KEY = "your_key_here"
headers = {"Authorization": f"Bearer {API_KEY}"}

response = requests.get(
    "https://api.insightsentry.com/v3/symbols/CME_MINI:NQ1!/info",
    headers=headers
)

print(f"Status: {response.status_code}")
if response.ok:
    print("✓ API Key works!")
    print(response.json())
else:
    print(f"✗ Error: {response.text}")
```

---

## 📊 CE QUI DOIT SE PASSER

### Test API réussi affiche:

```
======================================================================
TEST 1: Continuous Contracts (NQ1! vs NQ2!)
======================================================================

📊 CME_MINI:NQ1!:
  Name: Continuous
  Type: FUTURES
  Front Contract: NQZ2025  (ou current month)
  Currency: USD
  Has Back-adjustment: True

📊 CME_MINI:NQ2!:
  Name: Continuous
  Front Contract: NQH2026  (next month)

💡 Analyse:
  NQ1! = Front month contract (le plus liquide)
  NQ2! = Second month contract
  → Utilisez NQ1! pour votre trading système

======================================================================
TEST 2: Recent Data Availability
======================================================================

📈 Minute bars (last 1000):
  ✓ Got 1000 bars
  First: 2025-11-18 14:30:00
  Last:  2025-11-19 15:59:00
  Sample bar:
    Time: 2025-11-18 14:30:00
    O: 21,456.25
    H: 21,458.75
    L: 21,454.00
    C: 21,457.50
    V: 2,453
  Coverage: 1.1 days

📅 Daily bars (last 1000):
  ✓ Got 1000 daily bars
  First date: 2021-12-01
  Last date:  2025-11-19
  ✓ Historical coverage: 3.9 years
  ✅ Excellent! 3+ ans de données pour ML training

... (autres tests) ...

======================================================================
FINAL STATISTICS
======================================================================

📊 Request Statistics:
  Total Requests: 12
  Cache Hits: 3
  Cache Misses: 9
  Errors: 0
  Retries: 0

⚡ Rate Limiter:
  Current Usage: 12/72
  Usage: 16.7%
  Available: 60 requests

💾 Cache Statistics:
  Total Entries: 9
  Active Entries: 9
  Total Hits: 3
  Hit Rate: 33.3%

======================================================================
✅ ALL TESTS COMPLETED SUCCESSFULLY!
======================================================================

📝 NEXT STEPS:
  1. Review test results above
  2. Confirm NQ1! has sufficient historical data
  3. Proceed to Phase 1: Historical data download
  4. Run: python scripts/01_initial_download.py
```

---

## ✅ VALIDATION COMPLÈTE

Vous êtes prêt si:

- [x] Python 3.9+ installé
- [x] Virtual env créé et activé
- [x] Requirements installés sans erreur
- [x] .env configuré avec API key
- [x] Structure fichiers correcte
- [x] 00_test_api.py run avec succès
- [x] Voir "✅ ALL TESTS COMPLETED"
- [x] NQ1! a 3+ ans de données

---

## 🚀 NEXT: Phase 1

```bash
# Download historical data (3-4 ans)
python scripts/01_initial_download.py
```

---

## 💬 BESOIN D'AIDE?

**Checklist debug:**

1. Virtual env activé? (voir `(venv)` dans prompt)
2. Dans bon répertoire? `pwd` ou `cd`
3. Python version? `python --version`
4. Packages installés? `pip list`
5. API key valid? Test manuel
6. Imports work? `test_imports.py`
7. Firewall/proxy? Peut bloquer API

**Tout OK mais test fail quand même?**
→ Copier output complet + error trace pour debug

---

Bon démarrage! 🎯
