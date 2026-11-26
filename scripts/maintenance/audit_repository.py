"""Read-only repository inventory. Reports paths/metadata, never configuration values."""
import argparse
import ast
import collections
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
APPS={'advisory','crops','diagnoses','expert_reviews','notifications','users','weather'}


def category(path):
    parts=Path(path).parts;top=parts[0];name=parts[-1]
    if top=='.git':return 'version_control_metadata'
    if '__pycache__' in parts or name.endswith(('.pyc','.pyo')) or name=='ModuleAnalysisCache':return 'runtime_cache'
    if name=='.env' or (name.startswith('.env.') and name!='.env.example') or name=='.django-secret':return 'private_runtime_configuration'
    if top in ('media','chroma_db','staticfiles'):return 'persistent_runtime_data' if top!='staticfiles' else 'generated_static_output'
    if top=='model_artifacts' or top=='knowledge_assets':return 'required_ml_rag_assets'
    if top=='.vscode':return 'local_ide_configuration'
    if '.backup' in name or '.bak' in name or '.before' in name:return 'temporary_backup'
    if top=='.artifacts':return 'generated_test_evidence'
    if path.startswith('docs/implementation/'):
        if len(parts)>3:return 'generated_browser_artifact'
        if name.endswith('.py'):
            if name.startswith('run_'):return 'historical_test_runner'
            if name.startswith('browser_'):return 'browser_automation_utility'
            if name.startswith(('fix_','patch_','update_','rewrite_','refine_','translate_','build_','finalize_')):return 'one_time_implementation_script'
            return 'historical_diagnostic_utility'
        if name.endswith('.zip') or name.startswith(('hdx-','ethiopia-source')):return 'downloaded_geographic_reference'
        return 'generated_test_evidence'
    if top=='docs':return 'technical_documentation' if name.endswith('.md') else 'reference_design_asset'
    if name.endswith(('.py','.js')) and (name.startswith('test_') or name=='tests.py' or 'tests' in parts):return 'automated_test'
    if 'migrations' in parts or top=='config' or name in ('manage.py','compose.yaml','requirements.txt','.gitignore','.env.example'):return 'django_configuration_and_migrations'
    if top in APPS or top in ('templates','static','locale'):return 'active_application_source_and_assets'
    if name.startswith(('fix_','patch_','update_')) and name.endswith('.py'):return 'one_time_implementation_script'
    if top=='scripts' or name=='compile_po.py':return 'reusable_development_script'
    if name.endswith('.md'):return 'technical_documentation'
    return 'unknown_requires_review'


def git_paths(*args):
    return set(subprocess.check_output(['git',*args],cwd=ROOT).decode('utf-8').strip('\0').split('\0'))-{''}


def inventory():
    tracked=git_paths('ls-files','-z');ignored=git_paths('ls-files','--others','--ignored','--exclude-standard','-z')
    modified=git_paths('diff','--name-only','-z')|git_paths('diff','--cached','--name-only','-z')
    rows=[];links=[];errors=[];imports=[]
    for current,dirs,files in os.walk(ROOT,followlinks=False):
        for name in dirs[:]:
            p=Path(current,name)
            if p.is_symlink() or p.is_junction():links.append(p.relative_to(ROOT).as_posix());dirs.remove(name)
        for name in files:
            p=Path(current,name);relative=p.relative_to(ROOT).as_posix()
            kind=category(relative)
            try:
                size=p.stat().st_size
                row={'path':relative,'bytes':size,'category':kind,'git':'git_internal' if relative.startswith('.git/') else ('tracked_modified' if relative in modified else ('tracked' if relative in tracked else ('ignored' if relative in ignored else 'untracked')))}
                if relative.split('/')[0] not in ('.git','.artifacts') and kind not in ('private_runtime_configuration','generated_browser_artifact'):
                    row['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
                rows.append(row)
                if p.suffix=='.py' and relative.split('/')[0] in APPS|{'config','scripts'}:
                    try:
                        tree=ast.parse(p.read_text(encoding='utf-8-sig'))
                        for node in ast.walk(tree):
                            if isinstance(node,ast.ImportFrom):imports.append({'path':relative,'line':node.lineno,'module':'.'*node.level+(node.module or '')})
                            elif isinstance(node,ast.Import):imports.extend({'path':relative,'line':node.lineno,'module':alias.name} for alias in node.names)
                    except (SyntaxError,UnicodeError) as exc:errors.append({'path':relative,'type':type(exc).__name__,'line':getattr(exc,'lineno',None)})
            except OSError as exc:errors.append({'path':relative,'type':type(exc).__name__})
    return {'files':rows,'summary':dict(collections.Counter(row['category'] for row in rows)),
            'git_states':dict(collections.Counter(row['git'] for row in rows)), 'links_not_followed':links,'errors':errors,'python_imports':imports}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'.artifacts/repository_review/inventory.json')
    args=parser.parse_args();result=inventory();args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({'total_files':len(result['files']),'categories':result['summary'],'git_states':result['git_states'],'errors':result['errors'],'report':str(args.output)},indent=2))


if __name__=='__main__':main()
