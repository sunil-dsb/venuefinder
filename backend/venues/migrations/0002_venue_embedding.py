from django.db import migrations
from pgvector.django import VectorExtension, VectorField


class Migration(migrations.Migration):

    dependencies = [
        ("venues", "0001_initial"),
    ]

    operations = [
        VectorExtension(),
        migrations.AddField(
            model_name="venue",
            name="embedding",
            field=VectorField(dimensions=1536, null=True, blank=True),
        ),
    ]
