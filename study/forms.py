from django import forms

from .models import Character, StudyDeck


class StudyDeckForm(forms.ModelForm):
    characters = forms.ModelMultipleChoiceField(
        queryset=Character.objects.all().order_by("hsk_level", "hanzi"),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        help_text="Choose the characters you want in this deck.",
    )

    class Meta:
        model = StudyDeck
        fields = ["name", "description", "characters"]
        widgets = {"name": forms.TextInput(attrs={"placeholder": "e.g. HSK 1 Review"})}

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        qs = StudyDeck.objects.filter(owner=self.owner, name__iexact=name)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("You already have a deck with this name.")
        return name

    def save(self, commit=True):
        deck = super().save(commit=False)
        deck.owner = self.owner
        if commit:
            deck.save()
            self.save_m2m()
        return deck
