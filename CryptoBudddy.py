import requests
import json
import sys
import time
from typing import Dict, Optional
from cache_utils import MarketCache

# Optional dependencies (voice, translation, NLP) are imported lazily so CLI-only use is possible
try:
    import spacy
    NLP_AVAILABLE = True
except Exception:
    spacy = None
    NLP_AVAILABLE = False

try:
    import nltk
    from nltk.tokenize import word_tokenize
    NLTK_AVAILABLE = True
except Exception:
    nltk = None
    NLTK_AVAILABLE = False

try:
    import speech_recognition as sr
    import pyttsx3
    VOICE_AVAILABLE = True
except Exception:
    sr = None
    pyttsx3 = None
    VOICE_AVAILABLE = False

try:
    from googletrans import Translator
    TRANSLATE_AVAILABLE = True
except Exception:
    Translator = None
    TRANSLATE_AVAILABLE = False

# Load small spaCy model if available
nlp = None
if NLP_AVAILABLE:
    try:
        nlp = spacy.load("en_core_web_sm")
    except Exception:
        # Model not installed; fall back to a trivial parser
        nlp = None

# Basic voice setup
engine = None
recognizer = None
mic = None
translator = None
if VOICE_AVAILABLE:
    try:
        engine = pyttsx3.init()
        voices = engine.getProperty('voices')
        if len(voices) > 1:
            engine.setProperty('voice', voices[1].id)
    except Exception:
        engine = None
    try:
        recognizer = sr.Recognizer()
        mic = sr.Microphone()
    except Exception:
        recognizer = None
        mic = None

if TRANSLATE_AVAILABLE:
    try:
        translator = Translator()
    except Exception:
        translator = None

# Predefined sustainability data (can be extended)
sustainability_scores: Dict[str, Dict] = {
    "bitcoin": {"energy_use": "high", "score": 3, "notes": "Proof-of-Work; high energy consumption"},
    "ethereum": {"energy_use": "medium", "score": 6, "notes": "Proof-of-Stake (after merge); improved efficiency"},
    "cardano": {"energy_use": "low", "score": 8, "notes": "Proof-of-Stake; research-driven governance"}
}


def get_market_data(coin_id: str) -> Optional[Dict]:
    """Fetch basic market metrics from CoinGecko for a given coin id."""
    url = f"https://api.coingecko.com/api/v3/coins/{coin_id}?localization=false&tickers=false&market_data=true&community_data=false&developer_data=false&sparkline=false"
    # Try cache first (unless live mode is used by caller)
    cached = MarketCache.get(coin_id, max_age_seconds=300)
    if cached:
        return cached
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        md = data.get("market_data", {})
        price = md.get("current_price", {}).get("usd")
        trend_7d = md.get("price_change_percentage_7d_in_currency", {}).get("usd")
        trend_30d = md.get("price_change_percentage_30d_in_currency", {}).get("usd")
        market_cap = md.get("market_cap", {}).get("usd")
        result = {
            "name": data.get("name"),
            "price": price,
            "trend_7d": trend_7d,
            "trend_30d": trend_30d,
            "market_cap": market_cap
        }
        MarketCache.set(coin_id, result)
        return result
    except Exception as e:
        print(f"Warning: failed to fetch data for {coin_id}: {e}")
        return None


def simple_intent_extractor(text: str) -> str:
    t = text.lower()
    # Prefer spaCy-based noun/lemma extraction if available
    if nlp:
        try:
            doc = nlp(text)
            lemmas = [tok.lemma_.lower() for tok in doc]
            t = " ".join(lemmas)
        except Exception:
            t = text.lower()
    if any(x in t for x in ["sustain", "eco", "green", "energy"]):
        return "sustainability"
    if any(x in t for x in ["trend", "rise", "up", "fall", "down", "momentum"]):
        return "trending"
    if any(x in t for x in ["long", "hold", "hodl", "long-term"]):
        return "long_term"
    if any(x in t for x in ["price", "cost", "value"]):
        return "price"
    if "market cap" in t or ("market" in t and "cap" in t):
        return "market_cap"
    # NLTK fallback: look for question words
    if NLTK_AVAILABLE and nltk:
        try:
            tokens = [w.lower() for w in word_tokenize(text)]
            if any(w in tokens for w in ["which", "what", "who"]) and any(x in text.lower() for x in ["trending", "up"]):
                return "trending"
            if any(w in tokens for w in ["most", "best"]) and any(x in text.lower() for x in ["sustain", "eco", "green"]):
                return "sustainability"
        except Exception:
            pass
    return "unknown"


def search_coin_by_name(name: str) -> Optional[str]:
    """Search CoinGecko coin list for a matching id by common name or symbol."""
    try:
        resp = requests.get("https://api.coingecko.com/api/v3/coins/list", timeout=10)
        resp.raise_for_status()
        coins = resp.json()
        name_l = name.lower()
        # Prefer exact name or symbol match
        for c in coins:
            if c.get('id') == name_l or (c.get('symbol') and c.get('symbol').lower() == name_l) or (c.get('name') and c.get('name').lower() == name_l):
                return c.get('id')
        # Fallback: substring match
        for c in coins:
            if c.get('name') and name_l in c.get('name').lower():
                return c.get('id')
    except Exception:
        return None
    return None


ETHICS_TONES = {
    'friendly': "Hey there! Let's find you a green and growing crypto!",
    'professional': "Crypto is risky — always do your own research before investing.",
    'meme': "To the moon? Maybe. But DYOR — don't rocket your savings away."
}


def ethics_disclaimer(tone: str = 'professional') -> str:
    return ETHICS_TONES.get(tone, ETHICS_TONES['professional'])


def score_profitability(market: Dict) -> float:
    """Compute a simple profitability score based on recent trends and market cap.

    Returns 0..10 where higher means better short-to-mid-term profitability signal.
    """
    if not market:
        return 0.0
    score = 5.0
    # Reward positive 7d and 30d trends
    if market.get("trend_7d") is not None:
        score += max(min(market["trend_7d"] / 5.0, 3.0), -3.0)
    if market.get("trend_30d") is not None:
        score += max(min(market["trend_30d"] / 10.0, 2.0), -2.0)
    # Slight boost for larger market cap (stability)
    mc = market.get("market_cap") or 0
    if mc > 50_000_000_000:
        score += 1.0
    elif mc > 10_000_000_000:
        score += 0.5
    # Normalize
    return max(0.0, min(10.0, score))


def score_sustainability(coin_id: str) -> float:
    info = sustainability_scores.get(coin_id.lower())
    if not info:
        return 5.0
    return float(info.get("score", 5))


def generate_advice(coin_id: str, market: Dict) -> str:
    """Produce a rule-based advice string combining profitability and sustainability."""
    pf = score_profitability(market)
    ss = score_sustainability(coin_id)
    name = market.get("name") if market else coin_id

    parts = [f"Analysis for {name}:", f"Profitability score: {pf:.1f}/10", f"Sustainability score: {ss:.1f}/10"]

    # Rules
    if pf >= 7 and ss >= 7:
        parts.append("Recommendation: Good candidate for long-term investment — strong trend and sustainable model.")
    elif pf >= 7 and ss < 7:
        parts.append("Recommendation: Promising for short-to-mid-term gains but lower sustainability; consider position sizing and exit rules.")
    elif pf < 4 and ss >= 7:
        parts.append("Recommendation: Sustainable project but weak short-term momentum — good to research for long-term hold.")
    else:
        parts.append("Recommendation: Caution — low profitability signals and moderate-to-low sustainability. Not recommended to increase exposure now.")

    # Add rationale
    rationale = []
    if market:
        t7 = market.get("trend_7d")
        t30 = market.get("trend_30d")
        if t7 is not None:
            rationale.append(f"7d change: {t7:.2f}%")
        if t30 is not None:
            rationale.append(f"30d change: {t30:.2f}%")
        mc = market.get("market_cap")
        if mc:
            rationale.append(f"Market cap: ${mc:,.0f}")

    info = sustainability_scores.get(coin_id.lower())
    if info:
        rationale.append(f"Energy profile: {info.get('energy_use')} ({info.get('notes')})")

    parts.append("Rationale: " + "; ".join(rationale) if rationale else "Rationale: data limited.")

    parts.append("Note: This is rule-based guidance, not financial advice. Always do your own research.")
    return "\n".join(parts)


def respond_to_text(query: str, coins=None) -> str:
    if coins is None:
        coins = ["bitcoin", "ethereum", "cardano"]
    intent = simple_intent_extractor(query)
    # Fetch market data for coins
    coin_data = {c: get_market_data(c) for c in coins}

    if intent == "sustainability":
        best = max(coins, key=lambda x: score_sustainability(x))
        return generate_advice(best, coin_data.get(best))
    if intent == "trending":
        rising = [coin_data[c]["name"] for c in coins if coin_data.get(c) and (coin_data[c].get("trend_7d") or 0) > 0]
        if not rising:
            return "No coins in the watchlist are trending up this week."
        return "Trending up: " + ", ".join(rising)
    if intent == "long_term":
        picks = [c for c in coins if coin_data.get(c) and score_profitability(coin_data[c]) >= 6 and score_sustainability(c) >= 7]
        if not picks:
            return "No strong long-term picks found in the watchlist."
        return "Long-term picks: " + ", ".join([coin_data[p]["name"] for p in picks])
    if intent == "price":
        prices = [f"{coin_data[c]['name']}: ${coin_data[c]['price']:.2f}" for c in coins if coin_data.get(c) and coin_data[c].get('price') is not None]
        return "Current Prices:\n" + "\n".join(prices)
    if intent == "market_cap":
        high_cap = [coin_data[c]["name"] for c in coins if coin_data.get(c) and (coin_data[c].get("market_cap") or 0) > 10_000_000_000]
        return "High market cap coins: " + (", ".join(high_cap) if high_cap else "None in watchlist")

    # If user asked about a specific coin by name
    for c in coins:
        if c in query.lower():
            return generate_advice(c, coin_data.get(c))

    return "I didn't understand that. Ask about prices, trends, sustainability, or a specific coin (e.g., 'bitcoin')."


def speak_text(text: str, lang: str = 'en'):
    # Translate if translator available
    out = text
    if TRANSLATE_AVAILABLE and translator:
        try:
            out = translator.translate(text, dest=lang).text
        except Exception:
            out = text
    print(out)
    if engine:
        try:
            engine.say(out)
            engine.runAndWait()
        except Exception:
            pass


def interactive_cli():
    print("CryptoBuddy — rule-based crypto advisor (type 'exit' to quit)")
    print("Try: 'prices', 'trending', 'sustainability', 'long term', or ask about 'bitcoin'")
    # Ask user for ethics tone and live mode
    tone = input("Choose disclaimer tone (friendly/professional/meme) [professional]: ").strip().lower() or 'professional'
    live_mode_input = input("Enable live mode (bypass cache)? (y/N): ").strip().lower() or 'n'
    live_mode = live_mode_input in ('y', 'yes')
    print(ethics_disclaimer(tone))
    while True:
        try:
            qry = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not qry:
            continue
        if qry.strip().lower() in ("exit", "quit"):
            print("Goodbye — always DYOR!")
            break
        # If query mentions a coin name, attempt to map it to an id
        ql = qry.strip().lower()
        coins = None
        # e.g., 'tell me about solana' -> search coin id
        for word in ql.split():
            coin_id = search_coin_by_name(word)
            if coin_id:
                coins = [coin_id]
                break
        resp = respond_to_text(qry, coins=coins)
        speak_text(resp)


def main():
    # If voice is available, offer to use it; otherwise fall back to CLI
    if VOICE_AVAILABLE and recognizer and mic and engine:
        print("Voice mode is available but CLI is the default for safety in this environment.")
    interactive_cli()


if __name__ == "__main__":
    main()