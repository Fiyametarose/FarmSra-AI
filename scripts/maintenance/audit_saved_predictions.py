import os
import sys
import json
from pathlib import Path
from collections import Counter
REPOSITORY_ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(REPOSITORY_ROOT))
os.chdir(REPOSITORY_ROOT)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from diagnoses.models import DiagnosisCase
from diagnoses.inference import predict

records = []
for case in DiagnosisCase.objects.order_by('created_at'):
    item = {'case_id':str(case.pk), 'reference':case.reference, 'crop':case.crop,
            'image':case.image.name, 'stored_class':case.predicted_class, 'status':case.status,
            'stored_model':case.model_identifier}
    try:
        result = predict(case.crop, case.image.path)
        item.update(actual_image_sha256=result.image_sha256, fresh_class=result.class_name,
                    fresh_confidence=result.confidence, model=result.model_identifier,
                    matches_stored=(result.class_name == case.predicted_class) if case.predicted_class else None)
        print(case.reference, case.crop, result.class_name, 'same_as_stored='+str(item['matches_stored']), flush=True)
    except Exception as exc:
        item.update(error_type=type(exc).__name__, error=str(exc)[:200])
        print(case.reference, type(exc).__name__, flush=True)
    records.append(item)
summary = {'cases':len(records), 'independent_predictions':sum('fresh_class' in r for r in records),
           'matches_stored':sum(r.get('matches_stored') is True for r in records),
           'completed_mismatches':sum(r.get('matches_stored') is False for r in records),
           'unclassified_images_replayed':sum('fresh_class' in r and r.get('matches_stored') is None for r in records),
           'failures':sum('error_type' in r for r in records),
           'distinct_image_hashes':len({r['actual_image_sha256'] for r in records if 'actual_image_sha256' in r}),
           'duplicate_image_groups':[{ 'sha256':key, 'count':count} for key,count in Counter(r['actual_image_sha256'] for r in records if 'actual_image_sha256' in r).items() if count>1]}
output=Path('.artifacts/reports/predictions/actual_image_prediction_audit.json')
output.parent.mkdir(parents=True,exist_ok=True)
output.write_text(json.dumps({'summary':summary,'cases':records},indent=2),encoding='utf-8')
print(json.dumps(summary), flush=True)
