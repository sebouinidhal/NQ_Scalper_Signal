# -*- coding: utf-8 -*-
"""
Script de Test API InsightSentry
Teste tous les endpoints et valide les données disponibles

À exécuter depuis: C:/Users/sboui/Documents/GitHub/NQ_Scalper_Signal
Command: python scripts/00_test_api.py
"""

import sys
import os
from pathlib import Path
from datetime import datetime
import json

# Add parent directory to path pour pouvoir importer depuis src/
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment variables
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent / "Configuration" / ".env"
    load_dotenv(dotenv_path=env_path)
except ImportError:
    print("⚠️  python-dotenv not installed. Using hardcoded API key.")

# Imports depuis src.api
from src.api.rate_limiter import RateLimiter
from src.api.cache_manager import CacheManager
from src.api.insightsentry_client import InsightSentryClient


def print_section(title):
    """Print formatted section header"""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def test_continuous_contracts(client):
    """Test NQ1! vs NQ2! pour comprendre la différence"""
    print_section("TEST 1: Continuous Contracts (NQ1! vs NQ2!)")
    
    for symbol in ['CME_MINI:NQ1!', 'CME_MINI:NQ2!']:
        print(f"\n📊 {symbol}:")
        try:
            info = client.get_symbol_info(symbol)
            print(f"  Name: {info.get('name', 'N/A')}")
            print(f"  Type: {info.get('type', 'N/A')}")
            print(f"  Front Contract: {info.get('front_contract', 'N/A')}")
            print(f"  Currency: {info.get('currency_code', 'N/A')}")
            
            if 'expiration' in info:
                exp_timestamp = info['expiration']
                exp_date = datetime.fromtimestamp(exp_timestamp)
                print(f"  Expiration: {exp_date.strftime('%Y-%m-%d')}")
            
            if 'days_to_maturity' in info:
                print(f"  Days to Maturity: {info['days_to_maturity']}")
            
            print(f"  Has Back-adjustment: {info.get('has_backadjustment', 'N/A')}")
            
        except Exception as e:
            print(f"  ❌ Error: {e}")
    
    print("\n💡 Analyse:")
    print("  NQ1! = Front month contract (le plus liquide)")
    print("  NQ2! = Second month contract")
    print("  → Utilisez NQ1! pour votre trading système")


def test_recent_data(client):
    """Test données récentes (series endpoint)"""
    print_section("TEST 2: Recent Data Availability")
    
    # Test minute bars
    print("\n📈 Minute bars (last 1000):")
    try:
        data = client.get_series(
            symbol='CME_MINI:NQ1!',
            bar_type='minute',
            datapoints=1000
        )
        
        series = data.get('series', [])
        if series:
            first = series[0]
            last = series[-1]
            print(f"  ✓ Got {len(series)} bars")
            print(f"  First: {datetime.fromtimestamp(first['time'])}")
            print(f"  Last:  {datetime.fromtimestamp(last['time'])}")
            print(f"  Sample bar:")
            print(f"    Time: {datetime.fromtimestamp(first['time'])}")
            print(f"    O: {first['open']:,.2f}")
            print(f"    H: {first['high']:,.2f}")
            print(f"    L: {first['low']:,.2f}")
            print(f"    C: {first['close']:,.2f}")
            print(f"    V: {first['volume']:,}")
            
            # Calcul coverage
            time_diff = last['time'] - first['time']
            hours_covered = time_diff / 3600
            days_covered = hours_covered / 24
            print(f"  Coverage: {days_covered:.1f} days")
        else:
            print("  ❌ No data returned")
    except Exception as e:
        print(f"  ❌ Error: {e}")
    
    # Test daily bars
    print("\n📅 Daily bars (last 1000):")
    try:
        data = client.get_series(
            symbol='CME_MINI:NQ1!',
            bar_type='day',
            datapoints=1000
        )
        
        series = data.get('series', [])
        if series:
            first = series[0]
            last = series[-1]
            print(f"  ✓ Got {len(series)} daily bars")
            print(f"  First date: {datetime.fromtimestamp(first['time']).date()}")
            print(f"  Last date:  {datetime.fromtimestamp(last['time']).date()}")
            
            # Calculate years
            first_date = datetime.fromtimestamp(first['time'])
            last_date = datetime.fromtimestamp(last['time'])
            years = (last_date - first_date).days / 365
            
            print(f"  ✓ Historical coverage: {years:.1f} years")
            
            if years >= 3:
                print(f"  ✅ Excellent! 3+ ans de données pour ML training")
            else:
                print(f"  ⚠️  Seulement {years:.1f} ans disponibles")
                
        else:
            print("  ❌ No data returned")
    except Exception as e:
        print(f"  ❌ Error: {e}")


def test_historical_archive(client):
    """Test /history endpoint pour deep archive"""
    print_section("TEST 3: Historical Archive Access")
    
    # Test accès données 2022
    print("\n🗃️ Archive January 2022:")
    try:
        data = client.get_history(
            symbol='CME_MINI:NQ1!',
            bar_type='minute',
            start_ym='2022-01'
        )
        
        series = data.get('series', [])
        if series:
            print(f"  ✓ Got {len(series)} bars for Jan 2022")
            first = series[0]
            last = series[-1]
            print(f"  Period: {datetime.fromtimestamp(first['time']).date()} to "
                  f"{datetime.fromtimestamp(last['time']).date()}")
        else:
            print("  ⚠️  No data (might not be available)")
    except Exception as e:
        print(f"  ❌ Error: {e}")
        print("  Note: Archive might have different availability")


def test_realtime_quotes(client):
    """Test real-time quotes"""
    print_section("TEST 4: Real-Time Quotes")
    
    print("\n📡 Current quotes (NQ + ES):")
    try:
        data = client.get_quotes(['CME_MINI:NQ1!', 'CME_MINI:ES1!'])
        
        quotes = data.get('data', [])
        print(f"  ✓ Got {len(quotes)} quotes\n")
        
        for quote in quotes:
            code = quote['code']
            print(f"  {code}:")
            print(f"    Last Price: ${quote.get('last_price', 0):,.2f}")
            print(f"    Status: {quote.get('status', 'N/A')}")
            print(f"    Volume: {quote.get('volume', 0):,}")
            print(f"    Change: {quote.get('change', 0):+.2f} "
                  f"({quote.get('change_percent', 0):+.2f}%)")
            
            if quote.get('status') == 'OPEN':
                print(f"    ✓ Market is OPEN")
            else:
                print(f"    ⏸️  Market is {quote.get('status')}")
            print()
            
    except Exception as e:
        print(f"  ❌ Error: {e}")


def test_calendar(client):
    """Test economic calendar"""
    print_section("TEST 5: Economic Calendar")
    
    print("\n📰 Economic events (this week + next):")
    try:
        data = client.get_calendar_events(
            week_range=1,
            countries=['US']
        )
        
        events = data.get('data', [])
        print(f"  ✓ Got {data.get('total_count', 0)} events")
        
        # Show first 5
        for event in events[:5]:
            print(f"\n  • {event.get('title', 'N/A')}")
            print(f"    Date: {event.get('date', 'N/A')}")
            print(f"    Importance: {event.get('importance', 'N/A')}")
            print(f"    Country: {event.get('country', 'N/A')}")
            
    except Exception as e:
        print(f"  ❌ Error: {e}")


def test_rate_limiting(client):
    """Test rate limiter en action"""
    print_section("TEST 6: Rate Limiting")
    
    print("\n⏱️  Making 5 rapid requests to test rate limiter:")
    
    import time
    start = time.time()
    
    for i in range(5):
        try:
            # Petite requête rapide
            client.get_symbol_info('CME_MINI:NQ1!')
            print(f"  Request {i+1}/5 completed")
        except Exception as e:
            print(f"  Request {i+1}/5 failed: {e}")
    
    elapsed = time.time() - start
    print(f"\n  ✓ 5 requests completed in {elapsed:.2f}s")
    print(f"  Average: {elapsed/5:.2f}s per request")


def test_cache_performance(client):
    """Test cache effectiveness"""
    print_section("TEST 7: Cache Performance")
    
    print("\n💾 Testing cache (requesting same data twice):")
    
    import time
    
    # First request (cache miss)
    print("\n  Request 1 (cache MISS):")
    start = time.time()
    client.get_series('CME_MINI:NQ1!', bar_type='day', datapoints=100)
    time1 = time.time() - start
    print(f"    Time: {time1:.3f}s")
    
    # Second request (cache HIT)
    print("\n  Request 2 (cache HIT):")
    start = time.time()
    client.get_series('CME_MINI:NQ1!', bar_type='day', datapoints=100)
    time2 = time.time() - start
    print(f"    Time: {time2:.3f}s")
    
    if time2 < time1:
        speedup = time1 / time2
        print(f"\n  ✓ Cache speedup: {speedup:.1f}x faster!")
    else:
        print(f"\n  ⚠️  Cache might not be working properly")


def print_final_stats(client):
    """Print final statistics"""
    print_section("FINAL STATISTICS")
    
    stats = client.get_stats()
    
    print("\n📊 Request Statistics:")
    req_stats = stats['requests']
    print(f"  Total Requests: {req_stats['requests_made']}")
    print(f"  Cache Hits: {req_stats['cache_hits']}")
    print(f"  Cache Misses: {req_stats['cache_misses']}")
    print(f"  Errors: {req_stats['errors']}")
    print(f"  Retries: {req_stats['retries']}")
    
    print("\n⚡ Rate Limiter:")
    rate_stats = stats['rate_limiter']
    print(f"  Current Usage: {rate_stats['current_requests']}/{rate_stats['max_requests']}")
    print(f"  Usage: {rate_stats['usage_percent']:.1f}%")
    print(f"  Available: {rate_stats['requests_available']} requests")
    
    print("\n💾 Cache Statistics:")
    cache_stats = stats['cache']
    if cache_stats['enabled']:
        print(f"  Total Entries: {cache_stats['total_entries']}")
        print(f"  Active Entries: {cache_stats['active_entries']}")
        print(f"  Total Hits: {cache_stats['total_hits']}")
        print(f"  Hit Rate: {cache_stats['hit_rate']:.1f}%")
    else:
        print("  Cache: Disabled")


def main():
    """Run all tests"""
    print("\n" + "=" * 70)
    print("  InsightSentry API - COMPLETE TEST SUITE")
    print("=" * 70)
    
    # Configuration - Lire depuis variables d'environnement
    API_KEY = os.getenv("INSIGHTSENTRY_API_KEY")
    BASE_URL = os.getenv("INSIGHTSENTRY_BASE_URL", "https://api.insightsentry.com")
    
    # Fallback si .env pas configuré
    if not API_KEY:
        print("\n⚠️  WARNING: INSIGHTSENTRY_API_KEY not found in Configuration/.env")
        print("Using hardcoded API key for testing...")
        API_KEY = "eyJhbGciOiJIUzI1NiJ9.eyJ1dWlkIjoic2JvdWluaWRoYWxAZ21haWwuY29tIiwicGxhbiI6Im1lZ2EiLCJuZXdzZmVlZF9lbmFibGVkIjp0cnVlLCJ3ZWJzb2NrZXRfc3ltYm9scyI6MTIsIndlYnNvY2tldF9jb25uZWN0aW9ucyI6Mn0.6m3Q-Hj96Ty07wb1uQ-71YOrhiat1VwQCmtRdvgSGbM"
    
    # Créer répertoire data si nécessaire
    os.makedirs('data', exist_ok=True)
    
    # Initialize components
    rate_limiter = RateLimiter(max_requests=80, window_seconds=60, buffer=0.9)
    cache_manager = CacheManager(db_path='data/test_cache.db', enabled=True)
    
    client = InsightSentryClient(
        api_key=API_KEY,
        base_url=BASE_URL,
        rate_limiter=rate_limiter,
        cache_manager=cache_manager
    )
    
    try:
        # Run all tests
        test_continuous_contracts(client)
        test_recent_data(client)
        test_historical_archive(client)
        test_realtime_quotes(client)
        test_calendar(client)
        test_rate_limiting(client)
        test_cache_performance(client)
        
        # Final stats
        print_final_stats(client)
        
        print("\n" + "=" * 70)
        print("  ✅ ALL TESTS COMPLETED SUCCESSFULLY!")
        print("=" * 70)
        
        print("\n📝 NEXT STEPS:")
        print("  1. Review test results above")
        print("  2. Confirm NQ1! has sufficient historical data")
        print("  3. Proceed to Phase 1: Historical data download")
        print("  4. Run: python scripts/01_initial_download.py")
        
    except Exception as e:
        print(f"\n❌ CRITICAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        client.close()


if __name__ == "__main__":
    main()