"""Extract interface gettext literals without requiring GNU gettext on Windows.

Uses Django's own template preprocessing, including blocktrans/plural messages.
Only reads source/catalogs unless --output is explicitly provided.
"""
import argparse
import ast
import json
from pathlib import Path
import re

import polib
from django.utils.translation import templatize

ROOT = Path(__file__).resolve().parents[2]
APPS = ('advisory', 'crops', 'diagnoses', 'expert_reviews', 'notifications', 'users', 'weather', 'templates')
LITERAL = r'''(?:[uU])?(?:'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*")'''
CALL = re.compile(r'\b(gettext|ngettext|pgettext|npgettext)\(\s*(' + LITERAL + r')(?:\s*,\s*(' + LITERAL + r'))?(?:\s*,\s*(' + LITERAL + r'))?')


def source_messages(root=ROOT):
    messages = {}

    def record(name, args, path, line):
        context = args.pop(0) if name in ('pgettext', 'npgettext') else None
        if not args:
            return
        key = (context, args[0])
        entry = messages.setdefault(key, {'context': context, 'msgid': args[0], 'plural': '', 'references': []})
        if name in ('ngettext', 'npgettext') and len(args) > 1:
            entry['plural'] = args[1]
        entry['references'].append((path.relative_to(root).as_posix(), str(line)))

    for folder in APPS:
        for path in sorted((root / folder).rglob('*')):
            if not path.is_file() or any(part in {'tests', 'migrations', 'management', '__pycache__'} for part in path.parts) or path.name.startswith('test'):
                continue
            text = path.read_text(encoding='utf-8-sig') if path.suffix in ('.py', '.html') else ''
            if path.suffix == '.py':
                for node in ast.walk(ast.parse(text)):
                    if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
                        continue
                    name = node.func.id
                    if name not in ('_', 'gettext', 'gettext_noop', 'gettext_lazy', 'lazy_', 'ngettext', 'ngettext_lazy', 'pgettext', 'pgettext_lazy', 'npgettext'):
                        continue
                    args = []
                    for arg in node.args:
                        if not isinstance(arg, ast.Constant) or not isinstance(arg.value, str):
                            break
                        args.append(arg.value)
                    if args:
                        record({'_': 'gettext', 'lazy_': 'gettext', 'gettext_noop': 'gettext'}.get(name, name.replace('_lazy', '')), args, path, node.lineno)
            elif path.suffix == '.html':
                processed = templatize(text, origin=str(path))
                for match in CALL.finditer(processed):
                    args = [ast.literal_eval(value) for value in match.groups()[1:] if value is not None]
                    record(match[1], args, path, processed.count('\n', 0, match.start()) + 1)
                # Django filter defaults such as default:_("Registered farm")
                # are translated at runtime but omitted by templatize.
                for match in re.finditer(r'_\(\s*(' + LITERAL + r')\s*\)', text):
                    record('gettext', [ast.literal_eval(match[1])], path, text.count('\n', 0, match.start()) + 1)
    return sorted(messages.values(), key=lambda entry: (entry['context'] or '', entry['msgid']))


def audit(root=ROOT):
    messages = source_messages(root)
    result = {'source_messages': len(messages), 'languages': {}}
    for language in ('sw', 'am'):
        po = polib.pofile(str(root / 'locale' / language / 'LC_MESSAGES' / 'django.po'))
        missing = []
        for message in messages:
            entry = po.find(message['msgid'], msgctxt=message['context'])
            if not entry or not entry.translated() or entry.msgid_plural != message['plural']:
                missing.append(message)
        result['languages'][language] = {'missing': missing}
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = audit()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=True, indent=2))
