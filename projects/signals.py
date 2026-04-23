from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Project


@receiver(post_save, sender=Project)
def add_owner_to_participants(sender, instance, **kwargs):
    if instance.owner_id:
        instance.participants.add(instance.owner)
