class SenderQuerysetMixin:
    def get_queryset(self):
        return super().get_queryset().filter(sender=self.request.user)