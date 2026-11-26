from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [('weather', '0006_alter_weathercontext_location_source_and_more')]
    operations = [
        migrations.AddField(model_name='administrativearea', name='selection_parent', field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='selection_children', to='weather.administrativearea')),
        migrations.AddField(model_name='administrativearea', name='selectable', field=models.BooleanField(default=True)),
        migrations.AddField(model_name='administrativearea', name='hierarchy_kind', field=models.CharField(default='administrative', max_length=32)),
        migrations.AddField(model_name='administrativearea', name='aliases', field=models.JSONField(blank=True, default=list)),
        migrations.AddField(model_name='administrativearea', name='source_metadata', field=models.JSONField(blank=True, default=dict)),
    ]
