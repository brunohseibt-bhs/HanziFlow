from django.contrib import admin
from .models import Character, DeckCharacter, ReviewRecord, StudyDeck

admin.site.register([Character, StudyDeck, DeckCharacter, ReviewRecord])

# Model Registers


