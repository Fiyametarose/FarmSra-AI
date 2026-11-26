from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('diagnoses', '0006_diagnosiscase_inference_image_sha256')]
    operations = [migrations.AddField(
        model_name='casefollowup', name='condition',
        field=models.CharField(blank=True, default='', max_length=12,
            choices=[('improving', 'Improving'), ('unchanged', 'No change'), ('worsening', 'Getting worse')]),
    )]
