# 🏛️ ARCHITECTURE DECISIONS & RATIONALE

Documentation des choix techniques majeurs pour le projet NQ Scalper Signal

---

## 🎯 DECISIONS API & DATA

### ✅ DECISION 1: InsightSentry comme source unique

**Choix:** InsightSentry API exclusive (remplace Barchart + NinjaTrader + Jigsaw)

**Raisons:**
1. **Continuous contracts disponibles** (NQ1!, NQ2!)
   - Pas de rollover manual nécessaire
   - InsightSentry gère automatiquement
   
2. **Données riches**
   - Tick, second, minute, hour, day bars
   - Historical archive (20+ ans)
   - Real-time avec WebSocket
   - Fundamentals, options, calendar bonus

3. **Une seule intégration**
   - Simplifie architecture
   - Moins de maintenance
   - Une seule API key

**Trade-offs:**
- ⚠️ Rate limit 80 req/min (gérable avec cache)
- ⚠️ Dépendance unique (risque si API down)
- ✅ Compensé par caching agressif + offline mode possible

---

### ✅ DECISION 2: NQ1! comme symbole principal

**Choix:** Utiliser `CME_MINI:NQ1!` pour tout

**Raisons:**
1. **Front month = Plus liquide**
   - Volume maximal
   - Spreads minimaux
   - Meilleure exécution

2. **Rollover automatique**
   - NQ1! = toujours le contrat le plus actif
   - InsightSentry ajuste automatiquement
   - Pas de gap artificiel

**NQ2! (second month):**
- Utilisé seulement pour analyse spread (optionnel Phase 2)
- Moins liquide, pas pour trading principal

---

### ✅ DECISION 3: 3-4 ans de données historiques

**Choix:** Télécharger 1200-1500 jours (~3.5 ans)

**Raisons:**
1. **ML training robuste**
   - Plus de données = meilleurs patterns
   - Capture cycles market différents
   - Validation temporelle solide

2. **Budget API acceptable**
   - /series: 1000 daily bars = 1 request
   - /history: Par mois (36-48 requests pour 3 ans)
   - **Total: ~50-100 requests one-time**

3. **Balance optimal**
   - < 2 ans: Pas assez patterns
   - > 5 ans: Market conditions trop old
   - 3-4 ans: Sweet spot

**Calcul storage:**
```
1200 jours × 390 minutes/jour (RTH 6.5h) = 468,000 bars
468k × 50 bytes/bar ≈ 23 MB
→ Négligeable!
```

---

### ✅ DECISION 4: Minute bars comme résolution primaire

**Choix:** Stocker minute bars, agréger vers daily au besoin

**Raisons:**
1. **Flexibilité**
   - Peut créer 5min, 15min, 30min bars
   - Peut calculer IB (Initial Balance 9:30-10:00)
   - Granularité suffisante pour features

2. **Storage raisonnable**
   - Voir calcul ci-dessus: ~25 MB pour 3 ans
   - SQLite gère facilement

3. **Real-time compatible**
   - Même résolution pour historical + live
   - Consistency complete

**Why not tick data?**
- Storage explosion (GB vs MB)
- Pas nécessaire pour Day Type prediction
- Peut ajouter plus tard si besoin (Phase 2)

---

## 🔧 DECISIONS TECHNIQUES

### ✅ DECISION 5: SQLite comme database

**Choix:** SQLite au lieu de PostgreSQL/MySQL

**Raisons:**
1. **Zero setup**
   - Fichier unique
   - Pas de serveur
   - Cross-platform

2. **Performance suffisante**
   - 1-2 millions rows = OK
   - Pas de concurrent writes critical
   - Queries simples et rapides

3. **Easy backup**
   - Copy fichier .db
   - Git-compatible (si petit)

**Limitations acceptées:**
- Pas de concurrent writes (pas un problème - single user)
- Pas de replication (pas nécessaire)

**When to migrate:**
- Si multi-user futur
- Si > 10M rows
- Si real-time distributed system

---

### ✅ DECISION 6: Rate limiting avec buffer 90%

**Choix:** Utiliser 72 req/min au lieu de 80

**Raisons:**
1. **Safety margin**
   - Évite accidental burst
   - Clock skew protection
   - Autres requests background

2. **Smooth operation**
   - Pas de blocking frequent
   - Predictable behavior

**Budget Quotidien (RTH 6.5h):**
```
Morning briefing: 8 req
Real-time (10s polling): 6 req/min × 390 min = 2,340 req
Post-market: 5 req
──────────────────────────────
Total: ~2,350 req/day

Daily limit: 80 × 60 × 24 = 115,200 req/day
Usage: 2% 

→ HUGE margin! 🎉
```

---

### ✅ DECISION 7: Smart caching avec TTL différencié

**Choix:** Cache aggressive avec TTL adaptatif

**Strategy:**
```python
Daily bars:   24h TTL  # Données finales, ne changent pas
Minute bars:  1h TTL   # Peuvent être updated intraday
Quotes:       No cache # Always fresh
Calendar:     6h TTL   # Events rarely change
```

**Benefits:**
- **Reduce API calls 80-90%**
- Faster responses
- Offline capability (partial)

**Implementation:**
- SQLite table `api_cache`
- MD5 hash des parameters
- Automatic expiry cleanup

---

### ✅ DECISION 8: PyQt6 pour dashboard

**Choix:** PyQt6 au lieu de web-based (Dash, Streamlit)

**Raisons:**
1. **Desktop app native**
   - Faster rendering
   - Better widgets
   - System tray possible

2. **Rich toolkit**
   - Charts built-in
   - Audio alerts easy
   - Keyboard shortcuts

3. **No server needed**
   - Self-contained
   - Portable executable possible

**Trade-offs:**
- Plus difficile qu'HTML/CSS
- Mais meilleure UX pour trading app

---

### ✅ DECISION 9: RandomForest + XGBoost ensemble

**Choix:** Combiner 2 models au lieu de 1 seul

**Raisons:**
1. **Robustesse**
   - RF: Robuste aux outliers
   - XGBoost: Meilleure accuracy
   - Ensemble: Best of both

2. **Feature importance**
   - RF: Interpretable
   - XGBoost: Capture complexité

3. **Proven approach**
   - Standard dans finance ML
   - Kaggle winners strategy

**Phase 1: RF baseline**
- Train rapide
- Établir baseline

**Phase 2: XGBoost**
- Optimize hyperparameters
- Compare vs RF

**Phase 3: Ensemble**
- Weighted average ou voting
- Final production model

---

### ✅ DECISION 10: Hybrid labeling (auto + manual)

**Choix:** Auto-label avec rules + manual review low confidence

**Raisons:**
1. **Efficiency**
   - 70-80% auto-labeled (high confidence)
   - 20-30% manual review
   - Saves hours vs full manual

2. **Quality**
   - Rules garantissent baseline
   - Manual corrige edge cases
   - Best of both worlds

**Rules Examples:**
```python
if range_pct > 80 and close_position > 0.8:
    label = TREND_UP, confidence = 0.85
elif range_pct < 40 and body_pct < 30:
    label = NEUTRAL, confidence = 0.75
else:
    label = NORMAL, confidence = 0.50  # → Manual review
```

---

## 🚫 DECISIONS: Ce qu'on NE FAIT PAS (et pourquoi)

### ❌ Pas de Deep Learning (LSTM, Transformer)

**Pourquoi:**
- Dataset trop petit (1200 jours)
- DL needs 10k+ samples minimum
- RandomForest/XGBoost suffisants pour ce problème

**Quand reconsidérer:**
- Si 5+ ans de données
- Si tick-level patterns
- Phase 3+ projet

---

### ❌ Pas de trading automatique

**Pourquoi:**
- Objectif = aide décision, pas automation
- Regulatory concerns
- User garde control total

---

### ❌ Pas de multi-threading complexe

**Pourquoi:**
- SQLite pas thread-safe pour writes
- Single-user application
- Complexity pas justifiée

**Simple approach:**
- Main thread: UI
- Background thread: API calls (si nécessaire)
- Works perfectly

---

### ❌ Pas de microservices

**Pourquoi:**
- Overkill pour single-user desktop app
- Monolith modulaire suffit
- Easier deployment

---

## 📊 PERFORMANCE TARGETS

### API Performance
- Morning briefing: < 10 seconds
- Feature calculation: < 30 seconds
- Real-time update: < 1 second
- Dashboard refresh: < 100ms

### ML Performance
- Training time: < 5 minutes (1200 days)
- Prediction time: < 100ms
- Accuracy: > 65%

### Storage
- Database size: < 100 MB
- Cache size: < 50 MB
- Logs: < 20 MB/month

---

## 🔄 FUTURE IMPROVEMENTS (Phase 2+)

### Considered but deferred:

1. **WebSocket real-time**
   - Phase 1: HTTP polling (simpler)
   - Phase 2: WebSocket (optimal)

2. **Tick data analysis**
   - Phase 1: Minute bars (sufficient)
   - Phase 2: Tick for order flow

3. **Multi-symbol (ES, RTY, YM)**
   - Phase 1: NQ only (focus)
   - Phase 2: Expand

4. **Spread trading NQ/ES**
   - Phase 1: NQ standalone
   - Phase 2: Pair analysis

5. **Mobile app**
   - Phase 1: Desktop only
   - Phase 2: Cross-platform

---

## ✅ VALIDATION CHECKLIST

Avant de déployer chaque phase:

- [ ] Tests unitaires pass
- [ ] Performance targets met
- [ ] Error handling robust
- [ ] Logging sufficient
- [ ] Documentation updated
- [ ] User tested (paper trading)

---

## 🎯 PHILOSOPHY

**Principes guidant toutes décisions:**

1. **Simplicity over complexity**
   - KISS principle
   - Monolith modulaire
   - Clear separation of concerns

2. **Reliability over features**
   - Solid MVP d'abord
   - Feature creep après validation
   - Quality > Quantity

3. **Data-driven decisions**
   - Tester hypothèses
   - ML découvre patterns
   - Pas d'assumptions imposées

4. **User control always**
   - Système INFORME
   - User DECIDE
   - Transparency totale

---

**Architecture = Living Document**

Ces décisions peuvent évoluer basées sur:
- Real-world usage
- Performance observations
- User feedback
- Market changes

**Flexibilité > Rigidité** 🚀
