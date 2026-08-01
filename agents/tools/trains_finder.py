import os
from typing import Optional

import serpapi
from pydantic import BaseModel, Field
from langchain_core.tools import tool


class TrainsInput(BaseModel):
    origin: str = Field(description='Departure city or station, e.g. Madrid')
    destination: str = Field(description='Arrival city or station, e.g. Barcelona')
    travel_date: Optional[str] = Field(
        None, description='Date of travel. Format YYYY-MM-DD, e.g. 2026-10-01. Optional.')


class TrainsInputSchema(BaseModel):
    params: TrainsInput


@tool(args_schema=TrainsInputSchema)
def trains_finder(params: TrainsInput):
    '''
    Find train travel options between two locations.

    Unlike flights_finder and hotels_finder, there is no dedicated structured
    "Google Trains" engine — this runs a targeted Google Search instead and
    returns the top real booking-site results (title, link, snippet) for the
    route. It does NOT return guaranteed structured prices/times the way the
    flight and hotel tools do; treat it as pointers to check, not confirmed
    fares, and say so when presenting results to the user.

    Returns:
        list[dict]: Up to 6 search results with 'title', 'link', 'snippet'.
    '''

    date_part = f" on {params.travel_date}" if params.travel_date else ""
    query = f"trains from {params.origin} to {params.destination}{date_part} tickets price booking"

    search_params = {
        'api_key': os.environ.get('SERPAPI_API_KEY'),
        'engine': 'google',
        'hl': 'en',
        'gl': 'us',
        'q': query,
        'num': 8,
    }

    try:
        search = serpapi.search(search_params)
        organic = search.data.get('organic_results', [])
        results = []
        for r in organic[:6]:
            results.append({
                'title': r.get('title'),
                'link': r.get('link'),
                'snippet': r.get('snippet'),
                'source': r.get('source'),
            })
        if not results:
            return 'No train search results found for this route.'
        return results
    except Exception as e:
        return str(e)
