"""
Service for calculating calories using ChatGPT.
"""

import os
import json
import logging
from typing import Dict, Any, List
import openai
from openai import OpenAIError
from google.oauth2 import service_account
from googleapiclient.discovery import build
from ..config.database import FOOD_DATABASE_URL, DATABASE_COLUMNS
from ..config.openai_config import OPENAI_MODEL

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

class CalorieCalculator:
    def __init__(self):
        """Initialize the CalorieCalculator with OpenAI API key and Google Sheets client"""
        # Initialize OpenAI
        self.api_key = os.getenv('OPENAI_API_KEY')
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY environment variable not set")
            
        try:
            # Initialize OpenAI client with specific configuration
            self.openai_client = openai.OpenAI(
                api_key=self.api_key,
                base_url="https://api.openai.com/v1",  # Explicitly set base URL
                timeout=30.0,  # Set timeout
                max_retries=2,  # Set retries
            )
            logging.info("Successfully initialized OpenAI client")
        except Exception as e:
            logging.error(f"Failed to initialize OpenAI client: {str(e)}")
            raise

        # Initialize Google Sheets client
        try:
            # Get the path to the service account credentials
            creds_path = os.path.join(os.path.dirname(__file__), '../../credentials/service-account.json')
            if not os.path.exists(creds_path):
                raise FileNotFoundError(f"Service account credentials not found at {creds_path}")

            # Create credentials object
            credentials = service_account.Credentials.from_service_account_file(
                creds_path,
                scopes=['https://www.googleapis.com/auth/spreadsheets.readonly']
            )

            # Build the Sheets API service
            self.sheets_client = build('sheets', 'v4', credentials=credentials)
            logging.info("Successfully initialized Google Sheets client")
        except Exception as e:
            logging.error(f"Failed to initialize Google Sheets client: {str(e)}")
            raise
        
        self.parsing_prompt = """
You are a food calorie calculation expert. Your task is to parse the input food items and quantities.

Input Format Examples:
1. Simple quantity and item: 
"5 almonds" -> {{"name": "almonds", "quantity": 5, "unit": "pieces"}}
"biriyani 300 g" -> {{"name": "biriyani", "quantity": 300, "unit": "g"}}
2. Item with quantity and unit: "sunny side up 1 egg" -> {{"name": "sunny side up", "quantity": 1, "unit": "egg"}}
3. Multiple items: "2 apples and 1 banana" -> [
    {{"name": "apple", "quantity": 2, "unit": "pieces"}},
    {{"name": "banana", "quantity": 1, "unit": "pieces"}}
]
"ice cream 2 scoops, coconut 200 grams, oil 1 spoon" -> [
    {{"name": "ice cream", "quantity": 2, "unit": "scoops"}},
    {{"name": "coconut", "quantity": 200, "unit": "grams"}},
    {{"name": "oil", "quantity": 1, "unit": "spoon"}}
]
4. Mixed format: "biriyani 300 g, curd 1 cup" -> [
    {{"name": "biriyani", "quantity": 300, "unit": "g"}},
    {{"name": "curd", "quantity": 1, "unit": "cup"}}
]
"i had biriyani, curd, sweet, bread 1 slice" -> [
    {{"name": "biriyani"}},
    {{"name": "curd"}},
    {{"name": "sweet"}},
    {{"name": "bread", "quantity": 1, "unit": "slice"}}
]

Please parse the input and respond in this JSON format:
{{
    "food_items": [
        {{
            "name": "string",
            "quantity": number,
            "unit": "string",
            "original_text": "string"
        }}
    ]
}}

Rules:
1. Extract each food item and its quantity/unit if present
2. If no quantity is specified, set quantity and unit to null
3. Keep the original text for reference
4. Clean up the food name by removing prefixes like "i had", "a", "an"
5. Convert all text to lowercase
6. Handle decimal numbers in quantities
7. Support various units (g, ml, scoops, pieces, egg, cup, etc.)
8. For items like "sunny side up 1 egg", treat "sunny side up" as the name and "egg" as the unit
9. For any food item with a number but no unit, use "pieces" as the default unit
10. Always treat numbers as quantities, regardless of their position in the text
11. If a food item has a number but no unit, use "pieces" as the default unit

Input: {input_text}
"""
        
    def parse_input(self, text: str) -> Dict[str, Any]:
        """
        Parse food items from text using ChatGPT
        
        Args:
            text (str): The text containing food items
            
        Returns:
            Dict[str, Any]: Parsed food items with quantities and units
        """
        try:
            logging.info(f"Parsing food items from text: {text}")
            
            # Log API key status (masked for security)
            api_key = self.api_key
            if api_key:
                masked_key = api_key[:4] + '*' * (len(api_key) - 8) + api_key[-4:]
                logging.info(f"API Key status: Present (masked: {masked_key})")
            else:
                logging.error("API Key status: Missing")
                raise ValueError("OpenAI API key is not set")
            
            # Log client status
            if self.openai_client:
                logging.info("OpenAI client is initialized")
            else:
                logging.error("OpenAI client is not initialized")
                raise ValueError("OpenAI client is not initialized")
            
            # Format the prompt with the input text
            formatted_prompt = self.parsing_prompt.format(input_text=text)
            
            try:
                # Call ChatGPT API
                response = self.openai_client.chat.completions.create(
                    model=OPENAI_MODEL,
                    messages=[
                        {"role": "system", "content": "You are a food calorie calculation expert that parses food items and their quantities."},
                        {"role": "user", "content": formatted_prompt}
                    ],
                    temperature=0.3
                )
            except Exception as api_error:
                logging.error(f"Error during API call: {str(api_error)}")
                logging.error(f"Error type: {type(api_error)}")
                raise
            
            # Extract and parse the response
            result = response.choices[0].message.content.strip()
            
            # Parse the JSON response
            try:
                food_items = json.loads(result)
                logging.info(f"Successfully parsed JSON: {food_items}")
                return {"food_items": food_items}
            except json.JSONDecodeError as e:
                logging.error(f"JSON Parse Error Details:")
                logging.error(f"Error message: {str(e)}")
                logging.error(f"Failed to parse this content: {result}")
                return {"food_items": [{"name": text, "quantity": None, "unit": None, "original_text": text}]}
                
        except OpenAIError as e:
            logging.error(f"OpenAI API error: {str(e)}")
            return {"food_items": [{"name": text, "quantity": None, "unit": None, "original_text": text}]}
        except Exception as e:
            logging.error(f"Error parsing food items: {str(e)}")
            return {"food_items": [{"name": text, "quantity": None, "unit": None, "original_text": text}]}
        
    def process_food_item(self, food_text: str) -> Dict[str, Any]:
        """
        Process a food item text to get calories
        
        Args:
            food_text (str): The food item text (e.g., "2 chapathi")
            
        Returns:
            Dict[str, Any]: {
                "original_text": str,  # The input text
                "total_calories": int  # Calculated total calories
            }
        """
        try:
            # 1. Parse the input
            parsed_items = self.parse_input(food_text)
            
            # 2. Match with database and calculate calories
            calorie_result = self.match_with_database(parsed_items)
            
            # 3. Return only what we need
            return {
                "original_text": food_text,
                "total_calories": calorie_result['total_calories']
            }
            
        except Exception as e:
            logging.error(f"Error processing food item: {str(e)}")
            return {
                "original_text": food_text,
                "total_calories": 0
            }

    def match_with_database(self, parsed_items: Dict[str, Any]) -> Dict[str, Any]:
        """
        Match the parsed food items with the database entries and calculate calories
        
        Args:
            parsed_items (Dict[str, Any]): The parsed food items from parse_input
            
        Returns:
            Dict[str, Any]: Matched items with their calorie calculations
        """
        try:
            # Get database items from Google Sheet
            try:
                # Extract spreadsheet ID from URL
                spreadsheet_id = FOOD_DATABASE_URL.split('/d/')[1].split('/')[0]
                
                # Get the sheet data
                result = self.sheets_client.spreadsheets().values().get(
                    spreadsheetId=spreadsheet_id,
                    range='Sheet1!A:D'  # Assuming data is in columns A through D
                ).execute()
                
                values = result.get('values', [])
                if not values:
                    logging.warning("No data found in the spreadsheet")
                    return {
                        "results": [],
                        "total_calories": 0,
                        "summary": {
                            "database_matches": 0,
                            "gpt_estimates": 0,
                            "confidence_level": "low"
                        }
                    }
                
                # Skip header row and convert to list of dictionaries
                database_items = []
                for row in values[1:]:  # Skip header row
                    if len(row) > DATABASE_COLUMNS["ITEMS"] and row[DATABASE_COLUMNS["ITEMS"]]:  # Only add if there's a name
                        database_items.append({
                            "name": row[DATABASE_COLUMNS["ITEMS"]].lower(),
                            "calories": float(row[DATABASE_COLUMNS["CALORIES"]]) if len(row) > DATABASE_COLUMNS["CALORIES"] and row[DATABASE_COLUMNS["CALORIES"]] else 0,
                            "quantity": row[DATABASE_COLUMNS["QUANTITY"]] if len(row) > DATABASE_COLUMNS["QUANTITY"] else "",
                            "category": row[DATABASE_COLUMNS["CATEGORY"]] if len(row) > DATABASE_COLUMNS["CATEGORY"] else ""
                        })
                
                logging.info(f"Successfully loaded {len(database_items)} items from database")
                
            except Exception as e:
                logging.error(f"Error loading database from Google Sheet: {str(e)}")
                return {
                    "results": [],
                    "total_calories": 0,
                    "summary": {
                        "database_matches": 0,
                        "gpt_estimates": 0,
                        "confidence_level": "low"
                    }
                }

            matching_prompt = f"""
You are a food calorie calculation expert. Your task is to match the parsed food items with the database entries and calculate calories.

Database Items:
{json.dumps(database_items, indent=2)}

Parsed Food Items:
{json.dumps(parsed_items, indent=2)}

In the database_items, the parameter name is the food/dish name. this needs to be compared to the input food/dish items. the dishes needs to be matched not only the name. Please match each food item with the database and calculate calories. If an item is not found in the database, use your knowledge to estimate calories.

Rules:
1. First try to match with the database items
2. If no match found in database, use your knowledge to estimate calories
3. Match food items considering variations in names (e.g., "chapathi" matches "chapati")
4. Convert units if needed (e.g., "pieces" to "piece")
5. Calculate calories based on quantity and base calories
6. Include the original parsed data in the response
7. Clearly indicate the source of calorie information
8. IMPORTANT: Return ONLY the JSON object without any markdown formatting or comments
9. Example: input='Watermelon feta salad 1 portion'. there is an entry called 'Sharmila usual salad' but these 2 are not the same. because sharmila usual sald is a customized dish for sharmila but watermelon feta salad is a common dish.
10. Example: input='milk 300ml', you should not match with 'akshayakalpa milk' or 'nanadhini milk', in this case you have to check your database.

Respond with ONLY this JSON object (no markdown, no comments):
{{
    "results": [
        {{
            "input_item": {{
                "name": "string",
                "quantity": number,
                "unit": "string",
                "original_text": "string"
            }},
            "match": {{
                "item": "string",
                "calories": number,
                "quantity": "string",
                "category": "string"
            }},
            "calculated_calories": number,
            "source": "database" | "gpt_estimate",
            "confidence": "high" | "medium" | "low"
        }}
    ],
    "total_calories": number,
    "summary": {{
        "database_matches": number,
        "gpt_estimates": number,
        "confidence_level": "high" | "medium" | "low"
    }}
}}
"""
            myMessage=[
                    {"role": "system", "content": "You are a food calorie calculation expert that matches food items with a database and calculates calories."},
                    {"role": "user", "content": matching_prompt}
                ];
            logging.info("=== ......To Anand..... ===")
            logging.info(f"My Message: {myMessage}")
            logging.info("===............ ......To Anand ends..... ..............===")
            # Call ChatGPT API
            response = self.openai_client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=myMessage,
                temperature=0.3
            )

            # Parse the response
            result = response.choices[0].message.content.strip()
            logging.info("=== ChatGPT Matching Response ===")
            logging.info(f"Response content: {result}")
            logging.info("=== End ChatGPT Response ===")

            # Parse the JSON response
            try:
                matched_items = json.loads(result)
                logging.info(f"Successfully parsed matching JSON: {matched_items}")
                return matched_items
            except json.JSONDecodeError as e:
                logging.error(f"JSON Parse Error in matching: {str(e)}")
                logging.error(f"Failed to parse this content: {result}")
                return {
                    "results": [],
                    "total_calories": 0,
                    "summary": {
                        "database_matches": 0,
                        "gpt_estimates": 0,
                        "confidence_level": "low"
                    }
                }

        except Exception as e:
            logging.error(f"Error matching food items: {str(e)}")
            return {
                "results": [],
                "total_calories": 0,
                "summary": {
                    "database_matches": 0,
                    "gpt_estimates": 0,
                    "confidence_level": "low"
                }
            }
        
    def calculate_calories(self, input_text: str) -> Dict[str, Any]:
        """
        Calculate calories for the given input
        
        Args:
            input_text (str): The input text containing food items
            
        Returns:
            Dict[str, Any]: Calculated calories for each item and total
        """
        # TODO: Implement calorie calculation logic
        pass 