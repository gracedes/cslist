# File: views.py
# Author: Grace Desrochers (gracedes@bu.edu), 12/8/2026
# Descriptions: defines the views for the site

from django.shortcuts import render
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.db.models import Q
from django import forms
from django.urls import reverse, reverse_lazy
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required

from .models import *
from .constants import *
from .forms import *

import plotly
import plotly.graph_objs as go

class WatchlistView(ListView):
    """ a list view showing items in a watchlist """
    model = Item
    template_name = 'project/watchlist.html'
    context_object_name = 'items'
    paginate_by = 100

    def get_queryset(self):
        """ get the queryset of Items in this watchlist """
        watchlist = get_object_or_404(Watchlist, pk=self.kwargs['pk'])
        return watchlist.get_items()

    def get_context_data(self, **kwargs):
        """ add the watchlist and, for the owner, the edit form and flag """
        context = super().get_context_data(**kwargs)
        watchlist = get_object_or_404(Watchlist, pk=self.kwargs['pk'])
        is_owner = (self.request.user.is_authenticated
                    and watchlist.profile.user_id == self.request.user.pk)
        context['watchlist'] = watchlist
        context['items'] = watchlist.get_items()
        context['is_owner'] = is_owner
        if is_owner:
            context['edit_form'] = EditWatchlistForm(instance=watchlist)
        # likes and comments:
        context['comments'] = watchlist.get_comments().order_by('timestamp')
        context['has_liked'] = (self.request.user.is_authenticated
            and Like.objects.filter(watchlist=watchlist,
                                    profile__user=self.request.user).exists())
        context['current_profile'] = (self.request.user.project_profile.first()
            if self.request.user.is_authenticated else None)
        return context

class ProfileView(DetailView):
    """ displays a profile's picture, username, and watchlists """
    model = Profile
    template_name = 'project/profile.html'
    context_object_name = 'profile'
    paginate_by = 20

    def get_object(self):
        """ get the Profile object from the pk in the url """
        return Profile.objects.get(pk=self.kwargs['pk'])

    def get_queryset(self):
        """ get the queryset of Watchlists by this Profile """
        watchlists = Watchlist.objects.filter(profile=self.kwargs['pk'])
        is_owner = (self.request.user.is_authenticated
                    and Profile.objects.filter(pk=self.kwargs['pk'],
                                            user=self.request.user).exists())
        if not is_owner:
            watchlists = watchlists.filter(is_private=False)
        return watchlists.order_by('-timestamp')

    def get_context_data(self, **kwargs):
        """ add the watchlists and, for the owner, the edit form """
        context = super().get_context_data(**kwargs)
        context['watchlists'] = self.get_queryset()
        is_owner = (self.request.user.is_authenticated
                    and self.object.user_id == self.request.user.pk)
        context['is_owner'] = is_owner
        if is_owner:
            context['edit_form'] = EditProfileForm(instance=self.object)
        return context
    
    def post(self, request, *args, **kwargs):
        """ handle the embedded edit form's submission """
        self.object = self.get_object()
        form = EditProfileForm(request.POST, request.FILES, instance=self.object)
        if form.is_valid():
            profile = form.save(commit=False)
            profile.user.username = form.cleaned_data['username']
            profile.user.save()
            profile.save()
            return redirect('profile', pk=profile.pk)
        # invalid: re-render the profile page with the errors in the form
        context = self.get_context_data(edit_form=form)
        return self.render_to_response(context)

class ItemView(DetailView):
    """ detail view page for an item """
    model = Item
    template_name = 'project/item_detail.html'
    context_object_name = 'item'

    def get_context_data(self, **kwargs):
        """ provide item variants """
        context = super().get_context_data(**kwargs)

        context['variant_type'] = context['item'].get_possible_variant()
        context['variants'] = context['item'].get_variants()

        # get existing conditions and pass as a 2D bool array:
        condition_string = context['item'].get_possible_conditions()
        normal_conditions  = [char in condition_string for char in '01234']
        variant_conditions = [char in condition_string for char in '56789']
        context['condition_bools'] = [normal_conditions, variant_conditions]

        # TODO: only show public watchlists or privates you own
        context['watchlists'] = item.get_watchlists().filter(is_private=False)   # watchlists this item is in
        return context

class WatchlistFeed(ListView):
    """ a feed of public watchlists """
    model = Watchlist
    template_name = 'project/watchlist_feed.html'
    context_object_name = 'watchlists'
    paginate_by = 30

    def get_queryset(self):
        """ get the queryset of public Watchlists """
        watchlists = super().get_queryset()
        return watchlists.filter(is_private=False).order_by('-timestamp')

class SearchView(ListView):
    """ shows the search results for a query """
    model = Item
    template_name = 'project/search_results.html'

    def dispatch(self, request, *args, **kwargs):
        """ override dispatch to get the query from the request """
        if 'query' not in self.request.GET:
            return render(request, 'project/search.html')
        else: return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        """ override get_queryset to filter by query """
        query = self.request.GET.get('query')
        return Item.objects.filter(Q(name__icontains=query) | Q(subtype__icontains=query))

    def get_context_data(self, **kwargs):
        """ add the query and maching watchlists to the context """
        context = super().get_context_data(**kwargs)
        query = self.request.GET.get('query')
        context['watchlists'] = Watchlist.objects.filter(Q(name__icontains=query) & Q(is_private=False))
        return context

class CreateProfileView(CreateView):
    """ displays the form to create a new profile """
    form_class = CreateProfileForm
    model = Profile
    template_name = 'project/create_profile.html'

    def get_context_data(self, **kwargs):
        """ provide context for CreateProfileView """
        context = super().get_context_data(**kwargs)
        context['user_form'] = UserCreationForm()
        return context

    def form_valid(self, form):
        """ ensure that the create form is valid """
        # create and save the user
        user_form = UserCreationForm(self.request.POST)
        if user_form.is_valid():
            user = user_form.save()
        else:
            return self.form_invalid(form)
        # login the user
        login(self.request, user, backend='django.contrib.auth.backends.ModelBackend')

        # create and save the profile
        profile = form.save(commit=False)
        profile.user = user
        profile.save()

        return super().form_valid(form)

    def get_success_url(self):
        """ return the url to redirect to after form submission success """
        return reverse('profile', kwargs={'pk': Profile.objects.get(user=self.request.user).pk})

    def get_invalid_url(self):
        """ return the url to redirect to after form submission failure """
        return reverse('create_profile')

class EditProfileView(UpdateView):
    """ handles the POST from the embedded edit form; never renders its own page """
    form_class = EditProfileForm
    model = Profile
    login_required = True

    def get_object(self):
        """ only the owner can edit their profile """
        return Profile.objects.get(user=self.request.user)

    def form_valid(self, form):
        """ keep the user's username in sync with the profile's """
        profile = form.save(commit=False)
        profile.user.username = form.cleaned_data['username']
        profile.user.save()
        profile.save()
        return super().form_valid(form)

    def get_success_url(self):
        """ redirect back to the profile page after saving """
        return reverse('profile', kwargs={'pk': self.object.pk})

    def get(self, request, *args, **kwargs):
        """ if someone navigates here directly, send them back to the profile """
        return redirect('profile', pk=self.request.user.profile_id)

class CreateWatchlistView(CreateView):
    """ displays the form to create a new watchlist """
    login_required = True
    form_class = CreateWatchlistForm
    model = Watchlist
    template_name = 'project/create_watchlist.html'

    def form_valid(self, form):
        """ set the profile and save the watchlist """
        watchlist = form.save(commit=False)
        watchlist.profile = Profile.objects.get(user=self.request.user)
        watchlist.save()
        return super().form_valid(form)

    def get_success_url(self):
        """ return the url to redirect to after form submission success """
        return reverse('watchlist', kwargs={'pk': self.object.pk})

class EditWatchlistView(UpdateView):
    """ handles the POST from the embedded watchlist edit form """
    form_class = EditWatchlistForm
    model = Watchlist
    login_required = True

    def get_object(self):
        """ only the owner can edit their watchlist """
        return get_object_or_404(
            Watchlist.objects.filter(profile__user=self.request.user),
            pk=self.kwargs['pk'])

    def get(self, request, *args, **kwargs):
        """ if someone navigates here directly, send them back to the watchlist """
        return redirect('watchlist', pk=self.kwargs['pk'])

    def get_success_url(self):
        """ redirect back to the watchlist page after saving """
        return reverse('watchlist', kwargs={'pk': self.object.pk})

class DeleteWatchlistView(DeleteView):
    """ handles deleting the owner's watchlist """
    model = Watchlist
    login_required = True
    success_url = reverse_lazy('home')

    def get_object(self):
        """ only the owner can delete their watchlist """
        return get_object_or_404(
            Watchlist.objects.filter(profile__user=self.request.user),
            pk=self.kwargs['pk'])

def search_items(request):
    """
    return up to 10 item names matching the query, as JSON
    this is used when adding items to a watchlist
    """
    query = request.GET.get('query', '')
    items = Item.objects.none()
    if query:
        items = Item.objects.filter(
            Q(name__icontains=query) | Q(subtype__icontains=query)).order_by('name')[:10]
    return JsonResponse([{'pk': i.pk, 'name': str(i)} for i in items], safe=False)

@login_required
def add_item_to_watchlist(request, pk):
    """ add an item to the owner's watchlist from the search bar, then
        redirect back to the same page of the watchlist """
    watchlist = get_object_or_404(
        Watchlist.objects.filter(profile__user=request.user), pk=pk)
    item_id = request.POST.get('item', '')
    if item_id.isdigit():
        item = get_object_or_404(Item, pk=int(item_id))
        watchlist.add_item(item)
    page = request.POST.get('page', '')
    location = reverse('watchlist', kwargs={'pk': pk})
    if page.isdigit():
        location += '?page=' + page
    return redirect(location)

@login_required
def remove_item(request, pk, item_pk):
    """ remove an item from the owner's watchlist, then redirect back
        to the same page of the watchlist """
    watchlist = get_object_or_404(
        Watchlist.objects.filter(profile__user=request.user), pk=pk)
    item = get_object_or_404(Item, pk=item_pk)
    watchlist.remove_item(item)
    page = request.POST.get('page', '')
    location = reverse('watchlist', kwargs={'pk': pk})
    if page.isdigit():
        location += '?page=' + page
    return redirect(location)

@login_required
def toggle_like(request, pk):
    """ toggle the current user's like on a watchlist, then redirect back """
    watchlist = get_object_or_404(Watchlist, pk=pk)
    profile = request.user.project_profile.first()
    if profile is None:
        return redirect('watchlist', pk=pk)
    like = Like.objects.filter(profile=profile, watchlist=watchlist).first()
    if like:
        like.delete()
    else:
        Like.objects.create(profile=profile, watchlist=watchlist)
    page = request.POST.get('page', '')
    location = reverse('watchlist', kwargs={'pk': pk})
    if page.isdigit():
        location += '?page=' + page
    return redirect(location)

@login_required
def post_comment(request, pk):
    """ add a comment to a watchlist, then redirect back """
    watchlist = get_object_or_404(Watchlist, pk=pk)
    profile = request.user.project_profile.first()
    if profile is None:
        return redirect('watchlist', pk=pk)
    text = request.POST.get('text', '').strip()
    if text:
        Comment.objects.create(profile=profile, watchlist=watchlist, text=text)
    page = request.POST.get('page', '')
    location = reverse('watchlist', kwargs={'pk': pk})
    if page.isdigit():
        location += '?page=' + page
    return redirect(location)