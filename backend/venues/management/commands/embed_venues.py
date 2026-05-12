from django.core.management.base import BaseCommand
from venues.models import Venue
from venues.tasks import get_embedding
import openai

class Command(BaseCommand):
    help = "Generate and store embeddings for all venues that don't have one yet."

    def handle(self, *args, **kwargs):
        venues = Venue.objects.filter(embedding=None)
        count = venues.count()
        if count == 0:
            self.stdout.write(self.style.SUCCESS("All venues already have embeddings."))
            return
            
        self.stdout.write(f"Embedding {count} venues...")
        
        try:
            for venue in venues:
                venue.embedding = get_embedding(venue.embedding_text())
                venue.save(update_fields=["embedding"])
                self.stdout.write(f"  ✓ {venue.name}")
            self.stdout.write(self.style.SUCCESS(f"Done. {count} venues embedded."))
        except openai.OpenAIError as e:
            self.stderr.write(self.style.ERROR(f"\nOpenAI Error during embedding: {e}"))
            self.stderr.write(self.style.WARNING("Backend will continue to start, but AI search features will fail until a valid OPENAI_API_KEY is provided."))
