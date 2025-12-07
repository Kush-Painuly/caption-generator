from django.urls import path
from . import views


urlpatterns = [
    path("", views.index, name="index"),
    path("generate/", views.generate, name="generate"),
    path("download_srt/", views.download_srt, name="download_srt")
]