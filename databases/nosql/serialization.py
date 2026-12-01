"""
serialization.py
FoodGo University Project - Part 2: NoSQL Data Serialization Helpers

Provides recursive JSON-safe serialization for MongoDB documents containing
ObjectId, datetime, or other non-JSON-native types.
"""


def _make_serializable(doc: dict) -> dict:
    """Recursively converts a MongoDB document into a JSON-serializable dict.

    Converts non-JSON-native types such as ObjectId, datetime, or Decimal128
    into strings while preserving nested dicts, lists, and primitive values.

    Parameters:
        doc (dict): A MongoDB document dictionary to convert.

    Returns:
        dict: A new dictionary with all values safe for json.dumps().
    """
    result = {}
    for key, value in doc.items():
        if isinstance(value, dict):
            result[key] = _make_serializable(value)
        elif isinstance(value, list):
            result[key] = [
                _make_serializable(item) if isinstance(item, dict) else str(item)
                if not isinstance(item, (str, int, float, bool, type(None))) else item
                for item in value
            ]
        elif isinstance(value, (str, int, float, bool, type(None))):
            result[key] = value
        else:
            result[key] = str(value)
    return result
