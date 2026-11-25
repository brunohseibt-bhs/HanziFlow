"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from accounts.views import dashboard, signup
from study import views as study_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', dashboard, name='home'),
    path('dashboard/', dashboard, name='dashboard'),
    path('login/', auth_views.LoginView.as_view(template_name='accounts/login.html', redirect_authenticated_user=True), name='login'),
    path('signup/', signup, name='signup'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('decks/', study_views.deck_list, name='deck_list'),
    path('decks/new/', study_views.deck_create, name='deck_create'),
    path('decks/<int:deck_id>/', study_views.deck_detail, name='deck_detail'),
    path('decks/<int:deck_id>/edit/', study_views.deck_edit, name='deck_edit'),
    path('decks/<int:deck_id>/delete/', study_views.deck_delete, name='deck_delete'),
    path('decks/<int:deck_id>/study/', study_views.study_session, name='study_session'),
]
