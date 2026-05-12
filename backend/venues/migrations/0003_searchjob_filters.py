from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("venues", "0002_venue_embedding"),
    ]

    operations = [
        migrations.AddField(
            model_name="searchjob",
            name="filters",
            field=models.JSONField(default=dict),
        ),
    ]
