from django.db import models

# Spreadsheet for characters. All the info that the app will use to show the student

class Character(models.Model):
    hanzi = models.CharField(max_length=16)
    pinyin = models.CharField(max_length=100)
    definition = models.CharField(max_length=255)
    hsk_level = models.PositiveSmallIntegerField()
    stroke_count = models.PositiveSmallIntegerField()
    
    def __str__(self):
        return self.hanzi
