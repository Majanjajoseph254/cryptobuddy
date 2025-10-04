# CryptoBuddy — Rule-based Crypto Advisor

A lightweight, rule-based chatbot that analyzes cryptocurrency market data (via CoinGecko) and provides simple investment guidance based on profitability (price trends) and sustainability (energy profile, project viability).

Features
- Fetches price, 7-day and 30-day trends, and market cap from CoinGecko
- Scores profitability and sustainability and provides rule-based recommendations with rationale
- CLI interactive mode (default)
- Optional voice/speech and translation support when dependencies are installed

Files
- `CryptoBudddy.py`: Main chatbot script
- `requirements.txt`: Python deps (some optional)
 - `CryptoBudddy.py`: Main chatbot script
 - `cache_utils.py`: small file-based TTL cache used for market data
 - `requirements.txt`: Python deps (some optional)
 - `test_cryptobuddy.py`, `test_cache_utils.py`, `test_intent.py`: unit tests

Quick start
1. Create and activate a Python 3.8+ virtual environment.
2. Install dependencies (optional ones can be skipped):

```powershell
python -m pip install -r requirements.txt
python -m spacy download en_core_web_sm  # optional, improves intent parsing
```

3. Run the chatbot:

```powershell
python CryptoBudddy.py
```

Run tests:

```powershell
python -m unittest discover -v
```

Usage
- Type `prices` to get current prices for the watchlist (bitcoin, ethereum, cardano)
- Type `trending` to see which coins are up in the last 7 days
- Type `sustainability` to get a sustainability-focused recommendation
- Ask about a specific coin, e.g., `Tell me about bitcoin` or `bitcoin long term`
- Type `exit` or `quit` to leave

Notes and limitations
- This is a rules-based educational tool and not financial advice. Always do your own research.
- Sustainability scores are static and simplified; consider integrating on-chain metrics, research reports, or external datasets for deeper analysis.
- CoinGecko API has rate limits; for heavy use consider an API key or caching.

Note: This repository now includes a simple file-based TTL cache (`cache_utils.py`) which is used by the chatbot to avoid excessive CoinGecko requests during short-term testing.

Potential next steps
- Add unit tests and CI checks
- Expand watchlist and allow dynamic coin lookup
- Add caching and better error handling for network failures
- Implement a small web UI or integrate with messaging platforms

License: MIT
