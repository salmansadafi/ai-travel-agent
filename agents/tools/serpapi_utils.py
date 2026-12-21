import logging


logger = logging.getLogger(__name__)


def safe_serpapi_error(error: Exception) -> dict:
    response = getattr(error, 'response', None)
    status_code = getattr(response, 'status_code', None)
    if status_code is None:
        status_code = getattr(error, 'status_code', None)

    if status_code in (401, 403):
        code = 'api_key_rejected'
        message = (
            f'SerpAPI rejected the API key or account access (HTTP {status_code}). '
            'Check that SERPAPI_API_KEY is active and has access to this service. '
            'The request URL and key were omitted.'
        )
    elif status_code == 429:
        code = 'api_quota'
        message = (
            'SerpAPI rate limit or account quota reached (HTTP 429). '
            'Check the SerpAPI account quota.'
        )
    elif status_code is not None:
        code = 'http_error'
        message = f'SerpAPI request failed (HTTP {status_code}). The request URL and key were omitted.'
    else:
        code = 'request_error'
        message = (
            f'SerpAPI request failed ({type(error).__name__}). '
            'The request URL and key were omitted.'
        )

    logger.warning(message)
    return {'error': message, 'code': code}
