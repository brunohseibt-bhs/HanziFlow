from django.conf import settings
from django.db import models
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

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
    MIN_EASE_FACTOR = Decimal("1.30")
    RATING_QUALITY = {"again": 1, "hard": 3, "good": 4, "easy": 5}

    deck = models.ForeignKey(StudyDeck, on_delete=models.CASCADE, related_name="deck_cards")
    character = models.ForeignKey(Character, on_delete=models.CASCADE, related_name="deck_memberships")
    added_at = models.DateTimeField(auto_now_add=True)
    next_review_at = models.DateTimeField(null=True, blank=True)
    interval_days = models.PositiveSmallIntegerField(default=0)
    repetition_count = models.PositiveSmallIntegerField(default=0)
    ease_factor = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal("2.50"))

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["deck", "character"], name="unique_character_per_deck")
        ]

    @property
    def is_due(self):
        return self.next_review_at is None or self.next_review_at <= timezone.now()

    def schedule_review(self, rating, reviewed_at=None):
        """Apply an SM-2 review grade and update this card's next due time.

        The four UI ratings map to SM-2 quality grades: Again=1, Hard=3,
        Good=4, Easy=5. A failed recall resets the repetition sequence and
        stays due for another pass in the current study session; successful
        reviews use SM-2's 1 day, 6 day, then ease-adjusted intervals.
        """
        if rating not in self.RATING_QUALITY:
            raise ValueError(f"Unknown review rating: {rating}")

        now = reviewed_at or timezone.now()
        quality = self.RATING_QUALITY[rating]
        difference = Decimal(5 - quality)
        ease_change = Decimal("0.10") - difference * (
            Decimal("0.08") + difference * Decimal("0.02")
        )
        self.ease_factor = max(
            self.MIN_EASE_FACTOR,
            self.ease_factor + ease_change,
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        if quality < 3:
            self.repetition_count = 0
            self.interval_days = 0
            self.next_review_at = now
        else:
            if self.repetition_count == 0:
                interval = 1
            elif self.repetition_count == 1:
                interval = 6
            else:
                interval = int(
                    (Decimal(self.interval_days) * self.ease_factor).quantize(
                        Decimal("1"), rounding=ROUND_HALF_UP
                    )
                )

            self.interval_days = max(1, interval)
            self.repetition_count += 1
            self.next_review_at = now + timedelta(days=self.interval_days)

        return self.next_review_at


class ReviewRecord(models.Model):
    RATING_CHOICES = [("again", "Again"), ("hard", "Hard"), ("good", "Good"), ("easy", "Easy")]

    deck_character = models.ForeignKey(DeckCharacter, on_delete=models.CASCADE, related_name="reviews")
    rating = models.CharField(max_length=8, choices=RATING_CHOICES)
    reviewed_at = models.DateTimeField(auto_now_add=True)
    interval_days = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["-reviewed_at"]
