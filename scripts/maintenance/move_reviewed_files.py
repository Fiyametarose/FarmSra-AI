"""Apply an explicit reviewed move plan; dry-run by default, no Git operations."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[2]


def fingerprint(path):
    digest=hashlib.sha256();count=0;size=0
    paths=[path] if path.is_file() else sorted(p for p in path.rglob('*') if p.is_file())
    for item in paths:
        if item.is_symlink():raise ValueError('Symlinks are not relocation candidates.')
        relative='' if path.is_file() else item.relative_to(path).as_posix()
        data=item.read_bytes();digest.update(relative.encode());digest.update(hashlib.sha256(data).digest())
        count+=1;size+=len(data)
    return {'sha256':digest.hexdigest(),'files':count,'bytes':size}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan',type=Path,required=True)
    parser.add_argument('--archive-root',type=Path,required=True)
    parser.add_argument('--log',type=Path,required=True)
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args();archive=args.archive_root.resolve()
    if archive==ROOT or archive.is_relative_to(ROOT):parser.error('Archive must be outside the project.')
    changes=json.loads(args.plan.read_text(encoding='utf-8'));records=[]
    # Validate the full batch before its first mutation.
    resolved=[]
    for change in changes:
        source=(ROOT/change['source']).resolve()
        destination_root=archive if change['kind']=='archive' else ROOT
        destination=(destination_root/change['destination']).resolve()
        if source==ROOT or not source.is_relative_to(ROOT) or destination==destination_root or not destination.is_relative_to(destination_root):raise ValueError('Move leaves its explicitly approved roots.')
        if source.is_relative_to(ROOT/'.git') or any(source.is_relative_to(ROOT/folder) for folder in ('media','chroma_db','model_artifacts','knowledge_assets','locale','config','static')):raise ValueError('Protected application/data storage cannot be moved.')
        if not source.exists() or destination.exists():raise ValueError('Source missing or destination already exists: '+change['source'])
        resolved.append((change,source,destination))
    if not args.apply:
        print(json.dumps({'reviewed_moves':len(resolved),'mode':'dry-run'}));return
    args.log.parent.mkdir(parents=True,exist_ok=True)
    for change,source,destination in resolved:
        before=fingerprint(source)
        destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.move(str(source),str(destination))
        after=fingerprint(destination)
        if before!=after:
            if not source.exists():shutil.move(str(destination),str(source))
            raise RuntimeError('Move fingerprint mismatch; reverted this move only: '+change['source'])
        records.append({**change,'resolved_destination':str(destination),**after})
        args.log.write_text(json.dumps(records,indent=2),encoding='utf-8')
    print(json.dumps({'moves':len(records),'files_preserved':sum(row['files'] for row in records),'log':str(args.log)},indent=2))


if __name__=='__main__':main()
