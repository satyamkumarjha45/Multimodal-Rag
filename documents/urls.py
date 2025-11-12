"""
URLs for documents app
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'documents'

# Create router for viewsets
router = DefaultRouter()
router.register(r'kb', views.KnowledgeBaseViewSet, basename='knowledge-base')
router.register(r'documents', views.DocumentViewSet, basename='document')

urlpatterns = [
    path('', include(router.urls)),
]