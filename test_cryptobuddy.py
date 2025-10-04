import unittest
import types
import CryptoBudddy as cb

class TestCryptoBuddy(unittest.TestCase):
    def test_score_sustainability_known(self):
        self.assertEqual(cb.score_sustainability('bitcoin'), 3.0)
        self.assertEqual(cb.score_sustainability('cardano'), 8.0)

    def test_score_profitability_none(self):
        self.assertEqual(cb.score_profitability(None), 0.0)

    def test_score_profitability_basic(self):
        market = {"trend_7d": 10.0, "trend_30d": 20.0, "market_cap": 60_000_000_000}
        s = cb.score_profitability(market)
        self.assertTrue(s > 7.0)

    def test_generate_advice_contains_recommendation(self):
        market = {"name": "TestCoin", "trend_7d": 12.0, "trend_30d": 25.0, "market_cap": 60_000_000_000}
        # Temporarily add a sustainability score so logic is deterministic
        cb.sustainability_scores['testcoin'] = {"energy_use": "low", "score": 9, "notes": "test"}
        advice = cb.generate_advice('testcoin', market)
        self.assertIn('Recommendation', advice)
        self.assertIn('Profitability score', advice)
        self.assertIn('Sustainability score', advice)

if __name__ == '__main__':
    unittest.main()
