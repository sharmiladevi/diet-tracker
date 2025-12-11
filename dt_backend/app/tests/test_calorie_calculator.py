import unittest
from app.services.calorie_calculator import CalorieCalculator

class TestCalorieCalculator(unittest.TestCase):
    def setUp(self):
        self.calculator = CalorieCalculator()
        
    def test_input_parsing(self):
        """Test parsing of different input formats"""
        test_cases = [
            {
                "input": "grilled fish 250 g",
                "expected": {
                    "food_items": [
                        {
                            "name": "grilled fish",
                            "quantity": 250,
                            "unit": "g",
                            "original_text": "grilled fish 250 g"
                        }
                    ]
                }
            },
            {
                "input": "ice cream 2 scoops, coconut 200 grams, oil 1 spoon",
                "expected": {
                    "food_items": [
                        {
                            "name": "ice cream",
                            "quantity": 2,
                            "unit": "scoops",
                            "original_text": "ice cream 2 scoops"
                        },
                        {
                            "name": "coconut",
                            "quantity": 200,
                            "unit": "grams",
                            "original_text": "coconut 200 grams"
                        },
                        {
                            "name": "oil",
                            "quantity": 1,
                            "unit": "spoon",
                            "original_text": "oil 1 spoon"
                        }
                    ]
                }
            },
            {
                "input": "i had biriyani, curd, sweet, bread 1 slice",
                "expected": {
                    "food_items": [
                        {
                            "name": "biriyani",
                            "quantity": None,
                            "unit": None,
                            "original_text": "biriyani"
                        },
                        {
                            "name": "curd",
                            "quantity": None,
                            "unit": None,
                            "original_text": "curd"
                        },
                        {
                            "name": "sweet",
                            "quantity": None,
                            "unit": None,
                            "original_text": "sweet"
                        },
                        {
                            "name": "bread",
                            "quantity": 1,
                            "unit": "slice",
                            "original_text": "bread 1 slice"
                        }
                    ]
                }
            }
        ]
        
        for test_case in test_cases:
            with self.subTest(input=test_case["input"]):
                result = self.calculator.parse_input(test_case["input"])
                self.assertEqual(result, test_case["expected"])
                
    def test_database_matching(self):
        """Test matching food items with database entries"""
        test_cases = [
            {
                "input": "cucumber 200 g",
                "expected": {
                    "results": [
                        {
                            "input_item": {
                                "name": "cucumber",
                                "quantity": 200,
                                "unit": "g"
                            },
                            "database_match": {
                                "item": "Cucumber",
                                "calories": 15,
                                "quantity": "Per 100 gram"
                            },
                            "calculated_calories": 30,
                            "confidence": "high",
                            "notes": "Exact match found"
                        }
                    ],
                    "total_calories": 30
                }
            },
            {
                "input": "grilled chicken 150 g",
                "expected": {
                    "results": [
                        {
                            "input_item": {
                                "name": "grilled chicken",
                                "quantity": 150,
                                "unit": "g"
                            },
                            "database_match": {
                                "item": "Cooked Chicken Breast or Grilled chicken",
                                "calories": 148,
                                "quantity": "Per 100 gram"
                            },
                            "calculated_calories": 222,
                            "confidence": "high",
                            "notes": "Close match found"
                        }
                    ],
                    "total_calories": 222
                }
            }
        ]
        
        for test_case in test_cases:
            with self.subTest(input=test_case["input"]):
                result = self.calculator.match_with_database(test_case["input"])
                self.assertEqual(result, test_case["expected"])
                
    def test_calorie_calculations(self):
        """Test calorie calculations for different scenarios"""
        test_cases = [
            {
                "input": "cucumber 200 g",
                "database": {
                    "calories": 15,
                    "quantity": "Per 100 gram"
                },
                "expected": 30
            },
            {
                "input": "milk 1 glass",
                "database": {
                    "calories": 64,
                    "quantity": "Per 100 gram"
                },
                "expected": 160  # Assuming 1 glass = 250ml
            },
            {
                "input": "apple 100g, milk 200g",
                "expected_total": 180  # (52 + 64) * 2
            }
        ]
        
        for test_case in test_cases:
            with self.subTest(input=test_case["input"]):
                result = self.calculator.calculate_calories(test_case["input"])
                if "expected_total" in test_case:
                    self.assertEqual(result["total_calories"], test_case["expected_total"])
                else:
                    self.assertEqual(result["results"][0]["calculated_calories"], test_case["expected"])

if __name__ == '__main__':
    unittest.main() 