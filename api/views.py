from django.db import transaction
from django.db.models import Q
from django.views.generic import TemplateView
from rest_framework import generics, permissions

from api.permissions import IsOwnerOrReadOnly
from api.serializers import MatchSerializer, PostSerializer
from matches.dispatch import run_matching
from matches.models import Match
from posts.models import Post

# Create your views here.
class ApiDocsView(TemplateView):
    template_name = 'api/docs.html'

class PostListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = PostSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        queryset = (
            Post.objects.filter(status=Post.Status.OPEN)
            .select_related('owner', 'category', 'area')
            .prefetch_related('tags')
        )
        params = self.request.query_params
        if params.get('kind'):
            queryset = queryset.filter(kind=params['kind'])
        if params.get('category'):
            queryset = queryset.filter(category__slug=params['category'])
        if params.get('area', '').isdigit():
            queryset = queryset.filter(area_id=params['area'])
        if params.get('q'):
            queryset = queryset.filter(
                Q(title__icontains=params['q']) | Q(description__icontains=params['q'])
            )
        return queryset

    def perform_create(self, serializer):
        post = serializer.save(owner=self.request.user)
        transaction.on_commit(lambda: run_matching(post.pk))

class PostDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PostSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]

    def get_queryset(self):
        return (
            Post.objects.exclude(status=Post.Status.HIDDEN)
            .select_related('owner', 'category', 'area')
            .prefetch_related('tags')
        )

class MyMatchesAPIView(generics.ListAPIView):
    serializer_class = MatchSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Match.objects.for_user(self.request.user)