# File: forms.py
# Author: Grace Desrochers (gracedes@bu.edu), 12/9/2026
# Descriptions: contains the form fields profile and watchlist creation

from django import forms
from django.contrib.auth.validators import UnicodeUsernameValidator

from .models import *

def validate_username(value):
    """ ensure the username is not already taken """
    if User.objects.filter(username=value).exists():
        raise forms.ValidationError('That username is already taken.')

class CreateProfileForm(forms.ModelForm):
    """ form to create a new profile """
    username = forms.CharField(
        max_length=50,
        validators=[UnicodeUsernameValidator(), validate_username],
    )

    class Meta:
        model = Profile
        fields = ['username', 'profile_picture']

class CreateWatchlistForm(forms.ModelForm):
    """ form to create a new watchlist """
    class Meta:
        model = Watchlist
        fields = ['name', 'is_private']
