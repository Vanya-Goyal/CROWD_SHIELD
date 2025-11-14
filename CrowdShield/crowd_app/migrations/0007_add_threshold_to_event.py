# Generated manually to add threshold field to Event model

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('crowd_app', '0006_crowdanalytics'),
    ]

    operations = [
        migrations.AddField(
            model_name='event',
            name='threshold',
            field=models.IntegerField(default=150, help_text='Alert threshold for crowd count'),
        ),
    ]

