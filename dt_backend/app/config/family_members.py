"""
Configuration file for family members.
This should match the frontend configuration in dt_frontend/src/config/familyMembers.js
"""

FAMILY_MEMBERS = [
    {
        "id": 1,
        "name": "Sharmila",
        "sheet_url": "https://docs.google.com/spreadsheets/d/1uP5b-HeupiK4ykf-CQrtGd5HdxHmn0sW_czVJyjvJEI/edit?usp=sharing"
    },
    {
        "id": 2,
        "name": "Anand",
        "sheet_url": "https://docs.google.com/spreadsheets/d/1XqP7JvQ1sCviGuQPVOJe2gehpvX5Xvgc92sgDuVexZ0/edit?usp=sharing"
    }
]

def get_family_member_ids() -> list[int]:
    """Get list of valid family member IDs"""
    return [member["id"] for member in FAMILY_MEMBERS]

def is_valid_family_member_id(member_id: int) -> bool:
    """Check if the given ID is a valid family member ID"""
    return member_id in get_family_member_ids()

def get_family_member_name(member_id: int) -> str:
    """Get family member name by ID"""
    for member in FAMILY_MEMBERS:
        if member["id"] == member_id:
            return member["name"]
    return None

def get_family_member_sheet_url(member_id: int) -> str:
    """Get Google Sheet URL for a family member by ID"""
    for member in FAMILY_MEMBERS:
        if member["id"] == member_id:
            return member["sheet_url"]
    return None
