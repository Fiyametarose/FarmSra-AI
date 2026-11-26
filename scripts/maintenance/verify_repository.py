"""Read-only path/storage fingerprint for before/after organization checks."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
    import django
    django.setup()
    from django.core.management import get_commands
    from django.template.loader import get_template
    from django.contrib.staticfiles import finders
    from django.db import connection,transaction
    result={'commands':get_commands(),'templates':[],'template_errors':[],'static_references':{},'persistent_files':{},'database':{}}
    template_paths=list((ROOT/'templates').rglob('*.html'))
    for app in ('advisory','crops','diagnoses','expert_reviews','notifications','users','weather'):
        template_paths.extend((ROOT/app/'templates').rglob('*.html'))
    for path in sorted(template_paths):
        relative=path.as_posix().split('/templates/',1)[1]
        try:get_template(relative);result['templates'].append(relative)
        except Exception as exc:result['template_errors'].append({'template':relative,'type':type(exc).__name__})
        for item in re.findall(r'''{%\s*static\s+['"]([^'"]+)['"]''',path.read_text(encoding='utf-8')):
            found=finders.find(item)
            result['static_references'][item]=bool(found)
    for folder in ('model_artifacts','knowledge_assets','media','chroma_db','locale'):
        for path in sorted((ROOT/folder).rglob('*')):
            if path.is_file():result['persistent_files'][path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    # Never write row contents or credentials into reports. Transaction is read-only.
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute('SET TRANSACTION READ ONLY')
            for table in connection.introspection.table_names(cursor):
                cursor.execute('SELECT * FROM '+connection.ops.quote_name(table))
                rows=cursor.fetchall()
                encoded=sorted(json.dumps(row,default=str,ensure_ascii=True,separators=(',',':')) for row in rows)
                result['database'][table]={'rows':len(rows),'sha256':hashlib.sha256('\n'.join(encoded).encode()).hexdigest()}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2,sort_keys=True),encoding='utf-8')
    print(json.dumps({'commands':len(result['commands']),'templates':len(result['templates']),
        'template_errors':result['template_errors'],'missing_static':[key for key,found in result['static_references'].items() if not found],
        'persistent_files_fingerprinted':len(result['persistent_files']),'database_tables':len(result['database'])},indent=2))


if __name__=='__main__':main()
