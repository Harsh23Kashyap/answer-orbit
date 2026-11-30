"""Verify unchanged compiled evidence and all240 licensed case payloads."""
import json
from build_upgrade import ROOT,OUT,digest,originals
seals=originals();manifest=json.loads((OUT/'release-manifest.json').read_text())
assert {str(p.relative_to(OUT)) for p in OUT.rglob('*') if p.is_file()}==set(manifest)|{'release-manifest.json'}
for name,sha in manifest.items():
    assert digest(OUT/name)==sha,name
for name in seals['files']:
    if name.startswith('website/dist/') and not name.endswith('/.nojekyll'):
        assert digest(ROOT/name)==digest(OUT/'original'/name.removeprefix('website/dist/'))
index=json.loads((OUT/'review-index.json').read_text());assert len(index['cases'])==240 and len(index['case_sha256'])==240
for item in index['cases']:
    p=OUT/'original/cases'/item['file'];assert digest(p)==index['case_sha256'][item['file']];d=json.loads(p.read_text());assert d['id']==item['id'] and len(d['records'])==24 and 'CC BY-SA 4.0' in d['data_license']
assert digest(OUT/'orbit-logic.mjs')==digest(ROOT/'website/logic.mjs')==digest(ROOT/'ui-src/orbit-logic.mjs')
print(json.dumps({'pass':True,'baseline_unchanged':len(seals['files']),'runtime_files':len(manifest)+1,'exact_cases':240,'exact_orders':5760,'licensed_attribution_retained':True}))
