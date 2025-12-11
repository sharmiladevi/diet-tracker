"""
Configuration for database settings
"""

# Google Sheet Database URL
FOOD_DATABASE_URL = "https://docs.google.com/spreadsheets/d/1hay1jyaQg6t54_QDKOdPvOj7bUWt4fy7pi71yMqlGx4/edit?gid=0"

# Database Sheet Structure
DATABASE_COLUMNS = {
    "ITEMS": 0,      # Column index for food items
    "CALORIES": 1,   # Column index for calories
    "QUANTITY": 2,   # Column index for quantity
    "CATEGORY": 3    # Column index for category
} 