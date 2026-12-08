from django.urls import path

from . import views

app_name = "recommendations"

urlpatterns = [
    path("trending/", views.trending, name="trending"),
    path("for/<slug:slug>/", views.product_recommendations, name="for_product"),
]
