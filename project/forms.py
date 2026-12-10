# File: forms.py
# Author: Grace Desrochers (gracedes@bu.edu), 12/9/2026
# Descriptions: contains the form fields profile and watchlist creation

from django import forms
from django.contrib.auth.validators import UnicodeUsernameValidator

from .models import *

def validate_username(value, current_user=None):
    """ ensure the username is not already taken """
    qs = User.objects.filter(username=value)
    if current_user:
        qs = qs.exclude(pk=current_user.pk)
    if qs.exists():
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

class EditProfileForm(forms.ModelForm):
    """ form to edit an existing profile """
    username = forms.CharField(
        max_length=150,
        validators=[UnicodeUsernameValidator()],
    )

    class Meta:
        model = Profile
        fields = ['username', 'profile_picture']

    def clean_username(self):
        """ ensure the username is not already taken by someone else """
        username = self.cleaned_data['username']
        qs = User.objects.filter(username=username).exclude(pk=self.instance.user_id)
        if qs.exists():
            raise forms.ValidationError('That username is already taken.')
        return username


class CreateWatchlistForm(forms.ModelForm):
    name = forms.CharField(
        label='Name',
        max_length=100,
        widget=forms.TextInput(),   # forces a single-line input
    )

    class Meta:
        model = Watchlist
        fields = ['name', 'is_private']

class EditWatchlistForm(forms.ModelForm):
    """ form to edit an existing watchlist """
    class Meta:
        model = Watchlist
        fields = ['name', 'is_private']

