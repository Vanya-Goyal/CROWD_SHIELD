# Generated manually to add missing fields to FormSubmission

from django.db import migrations, models
import django.core.validators


class Migration(migrations.Migration):

    dependencies = [
        ('crowd_app', '0002_admincredential_adminassignment_credential'),
    ]

    operations = [
        migrations.AddField(
            model_name='formsubmission',
            name='event_name',
            field=models.CharField(default='', max_length=200),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='formsubmission',
            name='event_date',
            field=models.DateField(default='2024-01-01'),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='formsubmission',
            name='population',
            field=models.IntegerField(default=1, validators=[django.core.validators.MinValueValidator(1)], help_text='Expected population'),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='formsubmission',
            name='location',
            field=models.CharField(default='', max_length=500),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='formsubmission',
            name='organizer_name',
            field=models.CharField(default='', max_length=200),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='formsubmission',
            name='email',
            field=models.EmailField(default='temp@example.com', max_length=254),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='formsubmission',
            name='phone',
            field=models.CharField(default='', max_length=20),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='formsubmission',
            name='additional_info',
            field=models.TextField(blank=True),
        ),
    ]

