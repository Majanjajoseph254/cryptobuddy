import unittest
import CryptoBudddy as cb

class TestIntentExtractor(unittest.TestCase):
    def test_simple_keywords(self):
        self.assertEqual(cb.simple_intent_extractor('Tell me about sustainability'), 'sustainability')
        self.assertEqual(cb.simple_intent_extractor('What is the trend?'), 'trending')
        self.assertEqual(cb.simple_intent_extractor('Price please'), 'price')
        self.assertEqual(cb.simple_intent_extractor('Show market cap'), 'market_cap')

if __name__ == '__main__':
    unittest.main()
