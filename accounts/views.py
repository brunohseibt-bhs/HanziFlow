from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.shortcuts import redirect, render
from django.utils import timezone
from study.models import Character, DeckCharacter, ReviewRecord, StudyDeck

from .forms import SignUpForm


@login_required
def dashboard(request):
    decks = StudyDeck.objects.filter(owner=request.user)
    due_count = DeckCharacter.objects.filter(
        deck__owner=request.user,
        next_review_at__isnull=True,
    ).count() + DeckCharacter.objects.filter(
        deck__owner=request.user,
        next_review_at__lte=timezone.now(),
    ).count()
    return render(request, "accounts/dashboard.html", {
        "character_count": Character.objects.count(),
        "decks": decks,
        "deck_count": decks.count(),
        "due_count": due_count,
        "review_count": ReviewRecord.objects.filter(deck_character__deck__owner=request.user).count(),
    })


def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("dashboard")
    return render(request, "accounts/signup.html", {"form": form})
