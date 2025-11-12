"""
Query API URLs
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import QueryViewSet

app_name = 'query'

router = DefaultRouter()
router.register(r'', QueryViewSet, basename='query')  # Changed to empty string

urlpatterns = [
    path('', include(router.urls)),
]