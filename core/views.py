"""
Core utility views
"""
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.conf import settings
from core.qdrant_manager import QdrantManager  # UPDATED IMPORT
import redis
import logging

logger = logging.getLogger(__name__)


@api_view(['GET'])
def health_check(request):
    """System health check"""
    
    health_status = {
        'status': 'healthy',
        'checks': {}
    }
    
    # Check PostgreSQL/SQLite
    try:
        from django.db import connection
        connection.ensure_connection()
        health_status['checks']['database'] = 'up'
    except Exception as e:
        health_status['checks']['database'] = f'down: {str(e)}'
        health_status['status'] = 'degraded'
        logger.error(f"Database health check failed: {e}")
    
    # Check Redis
    try:
        r = redis.Redis.from_url(settings.CELERY_BROKER_URL)
        r.ping()
        health_status['checks']['redis'] = 'up'
    except Exception as e:
        health_status['checks']['redis'] = f'down: {str(e)}'
        health_status['status'] = 'degraded'
        logger.error(f"Redis health check failed: {e}")
    
    # Check Qdrant (UPDATED)
    try:
        qdrant = QdrantManager()
        collections = qdrant.client.get_collections()
        health_status['checks']['qdrant'] = 'up'
        health_status['checks']['qdrant_server'] = f"{qdrant.host}:{qdrant.port}"
        health_status['checks']['qdrant_collections'] = len(collections.collections)
    except Exception as e:
        health_status['checks']['qdrant'] = f'down: {str(e)}'
        health_status['status'] = 'degraded'
        logger.error(f"Qdrant health check failed: {e}")
    
    # Check Gemini API key
    if hasattr(settings, 'GEMINI_API_KEY') and settings.GEMINI_API_KEY:
        health_status['checks']['gemini_api_key'] = 'configured'
    else:
        health_status['checks']['gemini_api_key'] = 'missing'
        health_status['status'] = 'degraded'
    
    # Determine response status
    response_status = (
        status.HTTP_200_OK 
        if health_status['status'] == 'healthy' 
        else status.HTTP_503_SERVICE_UNAVAILABLE
    )
    
    return Response(health_status, status=response_status)