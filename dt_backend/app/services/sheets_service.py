"""
Google Sheets service for handling sheet operations.
This service will handle all interactions with Google Sheets.
"""

import gspread
import logging
from typing import Dict, Any, Tuple, Optional
from datetime import datetime
from ..config.family_members import get_family_member_sheet_url
from ..services.calorie_calculator import CalorieCalculator

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

class SheetsService:
    # Constants for sheet structure
    HEADER_ROW = 1
    DATE_ROW = 2
    WEIGHT_ROW = 3
    BMR_ROW = 4
    CALORIES_BURNT_ROW = 5
    CALORIES_INTAKE_ROW = 6
    CALORIE_DEFICIT_ROW = 7
    FOOD_ENTRIES_START_ROW = 8

    def __init__(self):
        """Initialize the Google Sheets service"""
        self.client = None
        self.initialized = False
        self.calorie_calculator = CalorieCalculator()

    def initialize(self, credentials_path: str) -> None:
        """
        Initialize the Google Sheets client with credentials
        
        Args:
            credentials_path (str): Path to the Google service account credentials JSON file
        """
        try:
            self.client = gspread.service_account(filename=credentials_path)
            self.initialized = True
        except Exception as e:
            logging.error(f"Failed to initialize Google Sheets client: {str(e)}")
            raise Exception(f"Failed to initialize Google Sheets client: {str(e)}")

    def get_sheet_by_url(self, sheet_url: str) -> gspread.Spreadsheet:
        """
        Get a Google Sheet instance by its URL
        
        Args:
            sheet_url (str): The URL of the Google Sheet
            
        Returns:
            gspread.Spreadsheet: The Google Sheet instance
        """
        if not self.initialized:
            raise Exception("SheetsService not initialized. Call initialize() first.")
            
        try:
            return self.client.open_by_url(sheet_url)
        except Exception as e:
            logging.error(f"Error accessing sheet: {str(e)}")
            # If connection is dropped, try to reinitialize
            if "timed out" in str(e).lower() or "connection" in str(e).lower():
                try:
                    self.initialize("credentials/service-account.json")
                    return self.client.open_by_url(sheet_url)
                except Exception as retry_error:
                    logging.error(f"Failed to refresh connection: {str(retry_error)}")
                    raise Exception(f"Failed to refresh Google Sheets connection: {str(retry_error)}")
            raise Exception(f"Failed to open sheet: {str(e)}")

    def get_month_sheet(self, sheet: gspread.Spreadsheet, date: datetime) -> gspread.Worksheet:
        """
        Get the worksheet for the given date's month
        
        Args:
            sheet (gspread.Spreadsheet): The spreadsheet
            date (datetime): The date to find the sheet for
            
        Returns:
            gspread.Worksheet: The worksheet for the month
        """
        sheet_name = date.strftime('%B %Y')  # e.g., 'June 2025'
        try:
            return sheet.worksheet(sheet_name)
        except gspread.exceptions.WorksheetNotFound:
            raise Exception(f"Sheet '{sheet_name}' not found")

    def find_date_columns(self, worksheet: gspread.Worksheet, date: datetime) -> Tuple[int, int]:
        """
        Find the columns for a given date
        
        Args:
            worksheet (gspread.Worksheet): The worksheet to search in
            date (datetime): The date to find columns for
            
        Returns:
            Tuple[int, int]: The key and value column indices (1-based)
        """
        # Get all values from the date row
        date_row = worksheet.row_values(self.DATE_ROW)
        target_date = date.strftime('%m-%d-%Y')  # Changed to match sheet format
        
        
        # Search for the date in the value columns (odd indices)
        for i in range(1, len(date_row), 2):
            current_date = date_row[i]
            if current_date == target_date:
                return i, i + 1  # Return key and value column indices (1-based)
                
        return None, None

    def get_next_empty_columns(self, worksheet: gspread.Worksheet) -> Tuple[int, int]:
        """
        Get the next empty pair of columns
        
        Args:
            worksheet (gspread.Worksheet): The worksheet
            
        Returns:
            Tuple[int, int]: The key and value column indices (1-based)
        """
        # Get all values from the date row
        date_row = worksheet.row_values(self.DATE_ROW)
        
        # Find the last used column
        last_col = len(date_row)
        if last_col % 2 == 0:
            next_cols = (last_col + 1, last_col + 2)
        else:
            next_cols = (last_col, last_col + 1)
            
        return next_cols

    def update_cell_if_value(self, worksheet: gspread.Worksheet, row: int, col: int, value: Any) -> None:
        """
        Update a cell only if the value is not None and not zero
        
        Args:
            worksheet (gspread.Worksheet): The worksheet
            row (int): The row number (1-based)
            col (int): The column number (1-based)
            value (Any): The value to set
        """
        if value is not None and value != 0:
            worksheet.update_cell(row, col, value)

    def format_calorie_deficit_cells(self, worksheet: gspread.Worksheet, key_col: int, value_col: int, deficit: float) -> None:
        """
        Format the calorie deficit cells based on the deficit value
        
        Args:
            worksheet (gspread.Worksheet): The worksheet
            key_col (int): The key column number (1-based)
            value_col (int): The value column number (1-based)
            deficit (float): The calorie deficit value
        """
        try:
            # Get the cell references
            key_cell = f"{gspread.utils.rowcol_to_a1(self.CALORIE_DEFICIT_ROW, key_col)}"
            value_cell = f"{gspread.utils.rowcol_to_a1(self.CALORIE_DEFICIT_ROW, value_col)}"
            
            # Format based on deficit value
            if deficit is None or deficit == '':
                # Reset to default format
                worksheet.format(key_cell, {"backgroundColor": {"red": 1, "green": 1, "blue": 1}})
                worksheet.format(value_cell, {"backgroundColor": {"red": 1, "green": 1, "blue": 1}})
            elif deficit < 0:
                # Red for negative deficit
                worksheet.format(key_cell, {"backgroundColor": {"red": 1, "green": 0.8, "blue": 0.8}})
                worksheet.format(value_cell, {"backgroundColor": {"red": 1, "green": 0.8, "blue": 0.8}})
            else:
                # Green for zero or positive deficit
                worksheet.format(key_cell, {"backgroundColor": {"red": 0.8, "green": 1, "blue": 0.8}})
                worksheet.format(value_cell, {"backgroundColor": {"red": 0.8, "green": 1, "blue": 0.8}})
                
        except Exception as e:
            logging.error(f"Error formatting calorie deficit cells: {str(e)}")

    def calculate_calorie_deficit(self, worksheet: gspread.Worksheet, key_col: int, value_col: int) -> None:
        """
        Calculate and update the calorie deficit
        
        Args:
            worksheet (gspread.Worksheet): The worksheet
            key_col (int): The key column number (1-based)
            value_col (int): The value column number (1-based)
        """
        try:
            bmr = float(worksheet.cell(self.BMR_ROW, value_col).value or 0)
            calories_burnt = float(worksheet.cell(self.CALORIES_BURNT_ROW, value_col).value or 0)
            calories_intake = float(worksheet.cell(self.CALORIES_INTAKE_ROW, value_col).value or 0)
            
            deficit = (bmr + calories_burnt) - calories_intake
            worksheet.update_cell(self.CALORIE_DEFICIT_ROW, key_col, "Calorie Deficit")
            worksheet.update_cell(self.CALORIE_DEFICIT_ROW, value_col, deficit)
            
            # Format the cells based on the deficit value
            self.format_calorie_deficit_cells(worksheet, key_col, value_col, deficit)
            
        except (ValueError, TypeError) as e:
            logging.error(f"Error calculating calorie deficit: {str(e)}")
            # Format cells as default when there's an error
            self.format_calorie_deficit_cells(worksheet, key_col, value_col, None)

    def save_entry_to_sheet(self, member_id: int, entry_data: Dict[str, Any]) -> None:
        """
        Save an entry to the member's Google Sheet
        
        Args:
            member_id (int): The ID of the family member
            entry_data (Dict[str, Any]): The entry data to save
        """
        logging.debug(f"Entry data: {entry_data}")
        
        if not self.initialized:
            logging.error("SheetsService not initialized")
            raise Exception("SheetsService not initialized. Call initialize() first.")
            
        sheet_url = get_family_member_sheet_url(member_id)
        if not sheet_url:
            logging.error(f"No sheet URL found for member ID {member_id}")
            raise Exception(f"No sheet URL found for member ID {member_id}")
        
            
        try:
            # Get the sheet and worksheet
            sheet = self.get_sheet_by_url(sheet_url)
            
            worksheet = self.get_month_sheet(sheet, entry_data['date'])
            
            # Find or create columns for the date
            key_col, value_col = self.find_date_columns(worksheet, entry_data['date'])
            if not key_col:
                key_col, value_col = self.get_next_empty_columns(worksheet)
                # Add headers and date
                worksheet.update_cell(self.HEADER_ROW, key_col, "Key")
                worksheet.update_cell(self.HEADER_ROW, value_col, "Value")
                worksheet.update_cell(self.DATE_ROW, key_col, "Date")
                worksheet.update_cell(self.DATE_ROW, value_col, entry_data['date'].strftime('%Y-%m-%d'))
            else:
                logging.info(f"Found existing columns: key_col={key_col}, value_col={value_col}")
            
            # Update the basic entries
            self.update_cell_if_value(worksheet, self.WEIGHT_ROW, key_col, "Weight")
            self.update_cell_if_value(worksheet, self.WEIGHT_ROW, value_col, entry_data.get('weight'))
            logging.debug(f"Updated weight: {entry_data.get('weight')}")
            
            self.update_cell_if_value(worksheet, self.BMR_ROW, key_col, "BMR")
            self.update_cell_if_value(worksheet, self.BMR_ROW, value_col, entry_data.get('bmr'))
            logging.debug(f"Updated BMR: {entry_data.get('bmr')}")
            
            self.update_cell_if_value(worksheet, self.CALORIES_BURNT_ROW, key_col, "Total Calories Burnt")
            self.update_cell_if_value(worksheet, self.CALORIES_BURNT_ROW, value_col, entry_data.get('calories_burned'))
            logging.debug(f"Updated calories burnt: {entry_data.get('calories_burned')}")
            
            # Handle food entries
            if entry_data.get('food_item'):
                logging.info("Processing food entry")
                if not entry_data.get('food_calories'):
                    # Process the food item to get calories
                    result = self.calorie_calculator.process_food_item(entry_data['food_item'])
                    
                    # Save to sheet
                    food_row = self.FOOD_ENTRIES_START_ROW
                    while worksheet.cell(food_row, key_col).value:
                        food_row += 1
                    
                    logging.info(f"Adding food entry at row {food_row}")
                    worksheet.update_cell(food_row, key_col, result['original_text'])
                    worksheet.update_cell(food_row, value_col, result['total_calories'])
                else:
                    # If calories are provided, save directly
                    food_row = self.FOOD_ENTRIES_START_ROW
                    while worksheet.cell(food_row, key_col).value:
                        food_row += 1
                    
                    logging.info(f"Adding food entry at row {food_row}")
                    worksheet.update_cell(food_row, key_col, entry_data['food_item'])
                    worksheet.update_cell(food_row, value_col, entry_data['food_calories'])
                
                # Update total calories intake formula
                formula = f'=SUM({gspread.utils.rowcol_to_a1(self.FOOD_ENTRIES_START_ROW, value_col)}:{gspread.utils.rowcol_to_a1(food_row, value_col)})'
                worksheet.update_cell(self.CALORIES_INTAKE_ROW, key_col, "Total Calories Intake")
                worksheet.update_cell(self.CALORIES_INTAKE_ROW, value_col, formula)
                logging.debug(f"Updated calories intake formula: {formula}")
            
            # Calculate and update calorie deficit
            self.calculate_calorie_deficit(worksheet, key_col, value_col)
            
            logging.info("Successfully saved entry to sheet")
            
        except gspread.exceptions.APIError as e:
            logging.error(f"Google Sheets API error: {str(e)}")
            raise Exception(f"Google Sheets API error: {str(e)}")
        except Exception as e:
            logging.error(f"Failed to save entry to sheet: {str(e)}")
            raise Exception(f"Failed to save entry to sheet: {str(e)}") 