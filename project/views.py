# File: views.py
# Author: Grace Desrochers (gracedes@bu.edu), 12/8/2026
# Descriptions: defines the views for the site

from django.shortcuts import render
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView

from .models import *
from .constants import *

import plotly
import plotly.graph_objs as go

class WatchlistView(ListView):
    """ a list view showing items in a watchlist """
    model = Item
    template_name = 'project/watchlist.html'
    context_object_name = 'items'
    paginate_by = 100

    def get_context_data(self, **kwargs):
        """ get information about the Watchlist """
        context = super().get_context_data(**kwargs)
        context['watchlist'] = Watchlist.object.get(pk=self.kwargs['pk')
        context['owner'] = context['watchlist'].profile
        return context
    
    def get_queryset(self):
        """ get the queryset of Items in this Watchlist """
        # return all items in this watchlist's ManyToMany field:
        return Watchlist.object.get(pk=self.kwargs['pk').items.all()
