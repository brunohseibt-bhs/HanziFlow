from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import StudyDeckForm
from .models import DeckCharacter, ReviewRecord, StudyDeck


@login_required
def deck_list(request):
    decks = StudyDeck.objects.filter(owner=request.user).prefetch_related("deck_cards__character")
    return render(request, "study/deck_list.html", {"decks": decks})


@login_required
def deck_create(request):
    form = StudyDeckForm(request.POST or None, owner=request.user)
    if request.method == "POST" and form.is_valid():
        deck = form.save()
        return redirect("deck_detail", deck_id=deck.pk)
    return render(request, "study/deck_form.html", {"form": form, "heading": "Create a deck"})


@login_required
def deck_detail(request, deck_id):
    deck = get_object_or_404(
        StudyDeck.objects.prefetch_related("deck_cards__character"),
        pk=deck_id,
        owner=request.user,
    )
    now = timezone.now()
    due_count = deck.deck_cards.filter(next_review_at__isnull=True).count() + deck.deck_cards.filter(next_review_at__lte=now).count()
    return render(request, "study/deck_detail.html", {"deck": deck, "due_count": due_count})


@login_required
def deck_edit(request, deck_id):
    deck = get_object_or_404(StudyDeck, pk=deck_id, owner=request.user)
    form = StudyDeckForm(request.POST or None, instance=deck, owner=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("deck_detail", deck_id=deck.pk)
    return render(request, "study/deck_form.html", {"form": form, "heading": "Edit deck", "deck": deck})


@login_required
def deck_delete(request, deck_id):
    deck = get_object_or_404(StudyDeck, pk=deck_id, owner=request.user)
    if request.method == "POST":
        deck.delete()
        return redirect("deck_list")
    return render(request, "study/deck_confirm_delete.html", {"deck": deck})


def _due_cards(deck):
    now = timezone.now()
    return deck.deck_cards.select_related("character").filter(
        Q(next_review_at__isnull=True) | Q(next_review_at__lte=now)
    ).order_by("next_review_at", "pk")


@login_required
def study_session(request, deck_id):
    deck = get_object_or_404(StudyDeck, pk=deck_id, owner=request.user)
    revealed_key = f"hanzi_revealed_{deck.pk}"

    if request.method == "POST" and request.POST.get("action") == "reveal":
        card_id = request.POST.get("card_id")
        card = get_object_or_404(_due_cards(deck), pk=card_id)
        request.session[revealed_key] = card.pk
        request.session[f"hanzi_drawing_{deck.pk}"] = request.POST.get("drawing_data", "")
        return redirect("study_session", deck_id=deck.pk)

    if request.method == "POST" and request.POST.get("action") == "rate":
        card_id = request.POST.get("card_id")
        rating = request.POST.get("rating")
        card = get_object_or_404(_due_cards(deck), pk=card_id)
        if request.session.get(revealed_key) != card.pk or rating not in dict(ReviewRecord.RATING_CHOICES):
            return redirect("study_session", deck_id=deck.pk)

        with transaction.atomic():
            old_interval = card.interval_days
            if rating == "again":
                interval = 0
                next_review = timezone.now() + timedelta(minutes=10)
            elif rating == "hard":
                interval = max(1, round(old_interval * 1.2)) if old_interval else 1
                next_review = timezone.now() + timedelta(days=interval)
            elif rating == "good":
                interval = max(3, old_interval * 2) if old_interval else 3
                next_review = timezone.now() + timedelta(days=interval)
            else:
                interval = max(7, round(old_interval * 2.5)) if old_interval else 7
                next_review = timezone.now() + timedelta(days=interval)

            card.interval_days = interval
            card.repetition_count += 1
            card.next_review_at = next_review
            card.save(update_fields=["interval_days", "repetition_count", "next_review_at"])
            ReviewRecord.objects.create(deck_character=card, rating=rating, interval_days=interval)

        request.session.pop(revealed_key, None)
        request.session.pop(f"hanzi_drawing_{deck.pk}", None)
        return redirect("study_session", deck_id=deck.pk)

    card = _due_cards(deck).first()
    revealed = bool(card and request.session.get(revealed_key) == card.pk)
    reviewed_count = ReviewRecord.objects.filter(
        deck_character__deck=deck,
        reviewed_at__date=timezone.localdate(),
    ).count()
    return render(request, "study/study_session.html", {
        "deck": deck,
        "card": card,
        "revealed": revealed,
        "reviewed_count": reviewed_count,
        "remaining_count": _due_cards(deck).count(),
        "drawing_data": request.session.get(f"hanzi_drawing_{deck.pk}", ""),
    })
