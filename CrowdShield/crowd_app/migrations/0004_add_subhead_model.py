# Generated manually to add Subhead model

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('crowd_app', '0003_add_formsubmission_fields'),
    ]

    operations = [
        migrations.CreateModel(
            name='Subhead',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200)),
                ('email', models.EmailField(max_length=254)),
                ('area', models.CharField(help_text='Area assigned to this subhead', max_length=500)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('is_active', models.BooleanField(default=True)),
                ('sub_superadmin', models.ForeignKey(limit_choices_to={'role': 'sub_superadmin'}, on_delete=django.db.models.deletion.CASCADE, related_name='subheads', to='crowd_app.userprofile')),
            ],
            options={
                'unique_together': {('sub_superadmin', 'email')},
                'ordering': ['-created_at'],
            },
        ),
    ]

