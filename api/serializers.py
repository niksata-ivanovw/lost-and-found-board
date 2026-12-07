from rest_framework import serializers

from matches.models import Match
from posts.models import Post

class PostSerializer(serializers.ModelSerializer):
    owner = serializers.CharField(
        source='owner.username',
        read_only=True
    )
    category_name = serializers.CharField(
        source='category.name',
        read_only=True
    )
    area_name = serializers.StringRelatedField(
        source='area',
        read_only=True
    )

    class Meta:
        model = Post
        fields = [
            'id', 'kind', 'title', 'description', 'event_date', 'status', 'reward', 'category', 'category_name',
            'area', 'area_name', 'tags', 'owner', 'created_at'
        ]
        read_only_fields = [
            'status', 'created_at'
        ]

    def validate_kind(self, value):
        if self.instance and value != self.instance.kind:
            raise serializers.ValidationError('The type of a post cannot be changed.')
        return value

    def validate(self, attrs):
        kind = attrs.get('kind', getattr(self.instance, 'kind', None))
        reward = attrs.get('reward', getattr(self.instance, 'reward', None))
        if reward is not None and kind != Post.Kind.LOST:
            raise serializers.ValidationError({'reward': 'Only lost items can have a reward.'})
        return attrs

class MatchSerializer(serializers.ModelSerializer):
    lost_title = serializers.CharField(
        source='lost_post.title',
        read_only=True
    )
    found_title = serializers.CharField(
        source='found_post.title',
        read_only=True
    )

    class Meta:
        model = Match
        fields = ['id', 'lost_post', 'lost_title', 'found_post', 'found_title', 'score', 'status', 'created_at']
        read_only_fields = fields