
from django.contrib import admin
from django.urls import path
from app import views
urlpatterns = [
    path('', views.index, name='index.html'),
    path('register', views.register, name='register.html'),
    path('log_in', views.log_in, name='log_in'),
    path('dashboard', views.dashboard, name='dashboard'),
    path('predict_profile', views.predict_profile, name='predict_profile'),
    path('sentiment_predict', views.sentiment_predict, name='sentiment_predict'),
    path('sentiment_text_tool', views.sentiment_text_tool, name='sentiment_text_tool'),
    path('log_out/', views.log_out, name='log_out.html'),

]
