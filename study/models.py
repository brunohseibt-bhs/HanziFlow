from django.conf import settings
from django.db import models
from django.utils import timezone

# Spreadsheet for characters. All the info that the app will use to show the student

class Character(models.Model):
    hanzi = models.CharField(max_length=16)
    pinyin = models.CharField(max_length=100)
    definition = models.CharField(max_length=255)
    hsk_level = models.PositiveSmallIntegerField()
    stroke_count = models.PositiveSmallIntegerField()
    
    def __str__(self):
        return self.hanzi


class StudyDeck(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="study_decks")
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=255, blank=True)
    characters = models.ManyToManyField(Character, through="DeckCharacter", related_name="decks")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["owner", "name"], name="unique_deck_name_per_owner")
        ]

    def __str__(self):
        return self.name


class DeckCharacter(models.Model):
    deck = models.ForeignKey(StudyDeck, on_delete=models.CASCADE, related_name="deck_cards")
    character = models.ForeignKey(Character, on_delete=models.CASCADE, related_name="deck_memberships")
    added_at = models.DateTimeField(auto_now_add=True)
    next_review_at = models.DateTimeField(null=True, blank=True)
    interval_days = models.PositiveSmallIntegerField(default=0)
    repetition_count = models.PositiveSmallIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["deck", "character"], name="unique_character_per_deck")
        ]

    @property
    def is_due(self):
        return self.next_review_at is None or self.next_review_at <= timezone.now()


class ReviewRecord(models.Model):
    RATING_CHOICES = [("again", "Again"), ("hard", "Hard"), ("good", "Good"), ("easy", "Easy")]

    deck_character = models.ForeignKey(DeckCharacter, on_delete=models.CASCADE, related_name="reviews")
    rating = models.CharField(max_length=8, choices=RATING_CHOICES)
    reviewed_at = models.DateTimeField(auto_now_add=True)
    interval_days = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["-reviewed_at"]
