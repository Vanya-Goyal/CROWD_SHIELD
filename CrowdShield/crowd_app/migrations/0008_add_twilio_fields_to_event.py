# Generated manually to add Twilio SMS fields to Event model

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('crowd_app', '0007_add_threshold_to_event'),
    ]

    operations = [
        migrations.AddField(
            model_name='event',
            name='enable_sms_alerts',
            field=models.BooleanField(default=False, help_text='Enable SMS alerts via Twilio'),
        ),
        migrations.AddField(
            model_name='event',
            name='twilio_sid',
            field=models.CharField(blank=True, max_length=100, help_text='Twilio Account SID'),
        ),
        migrations.AddField(
            model_name='event',
            name='twilio_auth_token',
            field=models.CharField(blank=True, max_length=100, help_text='Twilio Auth Token'),
        ),
        migrations.AddField(
            model_name='event',
            name='twilio_from_number',
            field=models.CharField(blank=True, max_length=20, help_text='Twilio phone number (e.g., +1234567890)'),
        ),
        migrations.AddField(
            model_name='event',
            name='twilio_to_number',
            field=models.CharField(blank=True, max_length=20, help_text='Recipient phone number for alerts (e.g., +1234567890)'),
        ),
    ]

