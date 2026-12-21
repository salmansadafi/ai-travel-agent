import os
from typing import Optional

import serpapi
from langchain.pydantic_v1 import BaseModel, Field
from langchain_core.tools import tool

from agents.tools.serpapi_utils import safe_serpapi_error
from agents.tools.validation import validate_date_range

# from pydantic import BaseModel, Field


class HotelsInput(BaseModel):
    q: str = Field(description='Location of the hotel')
    check_in_date: str = Field(description='Check-in date. The format is YYYY-MM-DD. e.g. 2024-06-22')
    check_out_date: str = Field(description='Check-out date. The format is YYYY-MM-DD. e.g. 2024-06-28')
    sort_by: Optional[str] = Field(8, description='Parameter is used for sorting the results. Default is sort by highest rating')
    adults: Optional[int] = Field(1, description='Number of adults. Default to 1.')
    children: Optional[int] = Field(0, description='Number of children. Default to 0.')
    rooms: Optional[int] = Field(1, description='Number of rooms. Default to 1.')
    hotel_class: Optional[str] = Field(
        None, description='Parameter defines to include only certain hotel class in the results. for example- 2,3,4')


class HotelsInputSchema(BaseModel):
    params: HotelsInput


@tool(args_schema=HotelsInputSchema)
def hotels_finder(params: HotelsInput):
    '''
    Find hotels using the Google Hotels engine.

    Returns:
        dict: Hotel search results.
    '''

    date_error = validate_date_range(
        params.check_in_date, params.check_out_date, 'Check-in date', 'Check-out date'
    )
    if date_error:
        return {'error': date_error, 'code': 'invalid_dates'}
    if not params.q or not params.q.strip():
        return {'error': 'Enter a destination or hotel location to search.', 'code': 'invalid_location'}

    api_key = os.environ.get('SERPAPI_API_KEY')
    if not api_key:
        return {
            'error': 'Set SERPAPI_API_KEY in the project .env file to search for hotels.',
            'code': 'missing_api_key',
        }

    params = {
        'api_key': api_key,
        'engine': 'google_hotels',
        'hl': 'en',
        'gl': 'us',
        'q': params.q,
        'check_in_date': params.check_in_date,
        'check_out_date': params.check_out_date,
        'currency': 'USD',
        'adults': params.adults,
        'children': params.children,
        'rooms': params.rooms,
        'sort_by': params.sort_by,
        'hotel_class': params.hotel_class
    }

    try:
        search = serpapi.search(params)
        results = search.data
        properties = results.get('properties', [])
        if not properties:
            return {'error': 'No hotel options were found for this location and date range.', 'code': 'no_results'}
        return properties[:5]
    except Exception as e:
        return safe_serpapi_error(e)
