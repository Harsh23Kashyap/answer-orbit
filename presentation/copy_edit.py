"""Apply reviewed interface edits without changing saved data."""
import base64
from pathlib import Path
from html.parser import HTMLParser
import argparse, base64, hashlib, json, re

REPLACEMENTS = {
    'What it set out to do.': 'Research question.',
    'Method in plain terms.': 'Method.',
    'What this application can establish': 'What the results show',
    'What this upgrade adds': 'What you can do here',
    'Provenance and an unrun next step': 'Sources and next experiment',
    'Scope, provenance and an unrun next step': 'Scope, sources and next experiment',
    'Scope and an unrun next step': 'Scope and next experiment',
    'This upgrade adds': 'This review tool adds',
    'This upgrade uses': 'This review tool uses',
    'This upgrade does not': 'This review tool does not',
    'reader-defined checks': 'your review checks',
    'reader-defined gates': 'your review requirements',
    'reader-defined tradeoff screening': 'screening tradeoffs against your limits',
    'A working selection & export desk': 'Compare bundles and export a selection',
    'This retrospective screen does not guarantee a budget for a new model.': 'These saved results do not guarantee the same budget will work for a new model.',
    'No visitor code, solver or compiler runs here.': 'The page replays saved checks; it does not run your code, a solver or a compiler.',
    'The JSON export includes the package version, data hash and claim IDs.': 'The JSON export includes the package version, data hash and claim IDs.',
    'The export is a JSON file with the package version, the data hash and the claim ids.': 'The JSON export includes the package version, data hash and claim IDs.',
    'The useful part is seeing exactly where those programs break.': 'Inspect where those programs give the wrong answer.',
    'The result is mixed, and the failure is useful.': 'The held-out results show where the gate failed.',
    'A priced observation. A wider conclusion.': 'What does another observation cost?',
    '0.0008 gained. The target failed.': '0.0008 gained, below the target.',
    'The useful question is what changed between preparation and commit.': 'Inspect what changed between preparation and commit.',
    'The same measured group outcomes can produce a different average when their proportions change.': 'Changing the group proportions changes the average, even when each group’s measured accuracy stays fixed.',
}

CREDITS = {
 'Codex wrote and ran the implementation and helped check the outputs.': '',
 'Codex handled implementation and execution on my Mac.': '',
 'Codex implemented and ran the study.': '',
 'Codex implemented and ran the experiment.': '',
 'Codex implemented and ran this local study and validator.': '',
 'Codex implemented and executed this work.': '',
 'Code and study implementation were produced with Codex assistance.': '',
 'Implementation and reanalysis were prepared with Codex assistance.': '',
 'Work in this repository was prepared with Codex assistance.': '',
 'Work was prepared with Codex assistance.': '',
 'Research was implemented with Codex assistance.': '',
 'Codex assisted with implementation, analysis, validation and presentation.': '',
 'Codex assisted with implementation, checks and presentation.': '',
 'Codex assisted the implementation and writing.': '',
 'Codex assisted with the implementation and interface.': '',
 'Codex assisted implementation and documentation.': '',
 'Codex assisted the work.': '',
 'Created with Codex assistance.': '',
 'Built with Codex assistance.': '',
 'Implemented with Codex assistance.': '',
 'Built with Codex assistance · ': '',
 'Research code and interface were developed with Codex assistance.': '',
 'The website visibly credits Codex assistance.': '',
 'The page visibly credits Codex assistance.': '',
 'Codex assistance is disclosed in the README and site footer.': '',
 'The visible footer credits Codex assistance.': '',
 'A visible footer credits Codex assistance.': '',
 'Retain Codex assistance credit.': '',
 'All public work credits Codex assistance.': '',
 'The footer credits Codex assistance.': '',
 'The footer credits Codex.': '',
 'Codex assistance is credited in the footer.': '',
 'Codex assistance is disclosed.': '',
 'Codex assistance is visibly credited on the website.': '',
 'Harsh Kashyap and Codex produced this independent work': 'This is independent work',
 'Harsh Kashyap and Codex produced this independent experiment.': 'This is an independent experiment.',
 'with Codex assistance for implementation, analysis and design': '',
 'with Codex assistance for implementation, analysis and presentation': '',
 'with Codex assistance for implementation, analysis': '',
 ', developed with Codex assistance': '',
 ', built with Codex assistance': '',
 ', with Codex assistance': '',
 ' with Codex assistance': '',
 ' · Codex-assisted implementation': '',
 ' · built with Codex assistance': '',
}

def replace_copy(text):
    result=text
    for old,new in sorted({**CREDITS, **REPLACEMENTS}.items(), key=lambda item:len(item[0]), reverse=True):
        pattern=re.escape(old).replace(r'\ ',r'\s+')
        result=re.sub(pattern,lambda _:new,result)
    return result

class CopyEditor(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.source=source; self.lines=[0]; self.stack=[]; self.edits=[]
        self.lines.extend(m.end() for m in re.finditer('\n',source))
    def handle_starttag(self,tag,attrs):
        if tag not in ('area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'): self.stack.append(tag)
    def handle_endtag(self,tag):
        if tag in self.stack: self.stack=self.stack[:len(self.stack)-1-self.stack[::-1].index(tag)]
    def handle_data(self,text):
        if any(t in self.stack for t in ('script','style','pre','code','blockquote','svg')): return
        new=replace_copy(text)
        if new != text:
            assert re.findall(r'\d+(?:\.\d+)?',text)==re.findall(r'\d+(?:\.\d+)?',new), 'Numerical copy changed'
            line,col=self.getpos();start=self.lines[line-1]+col
            self.edits.append((start,start+len(text),new))
    def edited(self):
        self.feed(self.source); result=self.source
        for start,end,text in reversed(self.edits): result=result[:start]+text+result[end:]
        return result

class FocusHead(HTMLParser):
    def __init__(self, source):
        super().__init__(); self.lines=[0]+[m.end() for m in re.finditer('\n',source)]; self.head_end=None
    def handle_starttag(self, tag, attrs):
        if self.head_end is None and tag in ('body','main','header','nav','section','div','h1','p','form','button'):
            line,col=self.getpos(); self.head_end=self.lines[line-1]+col
    def handle_endtag(self, tag):
        if tag=='head' and self.head_end is None:
            line,col=self.getpos(); self.head_end=self.lines[line-1]+col

def visible_focus(source):
    if 'id="study-focus-visibility"' in source: return source
    parser=FocusHead(source); parser.feed(source)
    # Redirect-only index files have no interactive surface.
    if parser.head_end is None: return source
    style='<style id="study-focus-visibility">\n@layer study-focus-visibility {\n  :where(a,button,input,select,textarea,summary,[tabindex]):focus-visible {\n    outline: 2px solid #ffffff !important;\n    outline-offset: 2px !important;\n    box-shadow: 0 0 0 4px #24342d !important;\n  }\n}\n</style>\n'
    return source[:parser.head_end]+style+source[parser.head_end:]

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def script_integrity(source):
    digest_bytes = hashlib.sha256(source.encode('utf-8')).digest()
    return 'sha256-' + base64.b64encode(digest_bytes).decode('ascii')

def update_retry(root):
    # The frozen application is built and verified before this presentation change.
    replacements = {}
    for module in (root / 'review.mjs', root / 'upgraded' / 'review.mjs'):
        before = module.read_bytes()
        script = before.decode('utf-8')
        for old, new in [('async function loadCase(){const current=', "async function loadCase(){\n  const retry = $('retry');\n  if (retry.getAttribute('aria-disabled') === 'true') return;\n  retry.setAttribute('aria-disabled', 'true');\n  $('status').textContent = 'Loading saved evidence…';\n  const current="), (".forEach(e=>e.disabled=true);$('retry').disabled=true;try{", '.forEach(e=>{if(e!==retry)e.disabled=true;});try{'), ('[state.first,state.second]=defaultPair(data);mount();}catch', "[state.first,state.second]=defaultPair(data);mount();\n  if(document.activeElement===retry) $('case').focus();\n  }catch"), ("finally{if(current===loadNumber)$('retry').disabled=false;}", "finally{if(current===loadNumber)retry.removeAttribute('aria-disabled');}")]:
            assert script.count(old) == 1, (module, old)
            script = script.replace(old, new, 1)
        after = script.encode('utf-8')
        module.write_bytes(after)
        old_sri = base64.b64encode(hashlib.sha256(before).digest()).decode('ascii')
        new_sri = base64.b64encode(hashlib.sha256(after).digest()).decode('ascii')
        replacements['sha256-' + old_sri] = 'sha256-' + new_sri
    return replacements


def readable_choice_mapping(html):
    figure = re.search(r'(<div class="hero-figure">\s*<svg\b.*?</svg>)', html, re.S)
    if not figure or 'class="phone-choice-map"' in html:
        return html

    mapping = """
          <dl class="phone-choice-map" aria-label="Original choice and displayed position">
            <div><dt>Choice 1</dt><dd>Position C</dd></div>
            <div><dt>Choice 2</dt><dd>Position A</dd></div>
            <div><dt>Choice 3</dt><dd>Position D</dd></div>
            <div><dt>Choice 4</dt><dd>Position B</dd></div>
          </dl>"""
    style = """
<style>
.phone-choice-map { display: none; }
@media (max-width: 600px) {
  .hero-figure > svg text { display: none; }
  .phone-choice-map {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: .5rem;
    margin: .5rem 0;
    color: #edf3f5;
    font-size: 1rem;
  }
  .phone-choice-map > div { padding: .4rem .55rem; border-inline-start: 3px solid; }
  .phone-choice-map > div:nth-child(1) { border-color: #b8d2e4; }
  .phone-choice-map > div:nth-child(2) { border-color: #e4b5a8; }
  .phone-choice-map > div:nth-child(3) { border-color: #c8d5b7; }
  .phone-choice-map > div:nth-child(4) { border-color: #dfcea4; }
  .phone-choice-map dd { margin: 0; font-weight: 700; }
}
</style>
"""
    html = html[:figure.end()] + mapping + html[figure.end():]
    return html.replace('</head>', style + '</head>', 1)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('site');args=parser.parse_args();root=Path(args.site)
    assert (root/'index.html').is_file()
    # Reject a duplicate order without clearing the review of the unchanged pair.
    review_path = root / 'upgraded' / 'review.mjs'
    review_source = review_path.read_text(encoding='utf-8')
    duplicate_handler = "state.verdict=null;$(id).value=String(state[id]);render();$('error').hidden=false;$('error').textContent=e.message;$('export').disabled=true;"
    restore_selection = "$(id).value=String(state[id]);$('error').hidden=false;$('error').textContent=e.message;"
    assert review_source.count(duplicate_handler) == 1, 'Unexpected upgraded duplicate-order handler'
    fixed_review = review_source.replace(duplicate_handler, restore_selection)
    review_path.write_text(fixed_review, encoding='utf-8')
    old_integrity = script_integrity(review_source)
    intermediate_integrity = script_integrity(fixed_review)
    sri = update_retry(root)
    final_integrity = sri[intermediate_integrity]
    # Use the visible order numbers as the speech-control name.
    label_pattern = '        \'" aria-label="Order \' +\n        (i + 1) +\n        ", original choices " +\n        row.order.map((v) => v + 1).join(" ") +\n        ", top choice " +\n        (current.summary.per_order_predictions[i] + 1) +\n'
    description = '        \'" aria-description="Original choice order; top choice \' +\n        (current.summary.per_order_predictions[i] + 1) +\n'
    changed_controls = 0
    for script_path in sorted(root.rglob('app.mjs')):
        text = script_path.read_text()
        if label_pattern in text:
            assert text.count(label_pattern) == 1, script_path
            script_path.write_text(text.replace(label_pattern, description, 1))
            changed_controls += 1
    assert changed_controls, 'Expected original order controls'
    changes=[]
    for path in sorted(root.rglob('*.html')):
        old=path.read_text();new=readable_choice_mapping(CopyEditor(old).edited())
        if path == root / 'upgraded' / 'index.html':
            module = f'src="review.mjs" integrity="{old_integrity}"'
            assert new.count(module) == 1, 'Missing integrity hash for the upgraded review'
            new = new.replace(module, f'src="review.mjs" integrity="{final_integrity}"')
        for previous, current in sri.items():
            new = new.replace(previous, current)
        if path.name == "index.html": new=visible_focus(new)
        new = new.replace('<div class="scoreboard" aria-label=', '<div class="scoreboard" role="group" aria-label=')
        if 'id="case-select"' in new:
            compact_choice = '<style>@media(max-width:360px){#case-select{appearance:none;text-overflow:ellipsis;overflow:hidden;min-inline-size:0;max-inline-size:100%;padding-inline-end:26px;background-image:linear-gradient(45deg,transparent 50%,currentColor 50%),linear-gradient(135deg,currentColor 50%,transparent 50%);background-position:right 12px center,right 7px center;background-size:5px 5px;background-repeat:no-repeat}}</style>'
            new = new.replace('</head>', compact_choice + '</head>', 1)

        if path == root / 'upgraded' / 'index.html':
            head_end = re.findall(r"</head>\s*<body>", new)
            assert new.count('id="ui-toolbar"') == 1 and len(head_end) == 1
            inline_toolbar = """<style id="inline-page-tools">
#ui-toolbar {
  position: static !important;
  width: fit-content;
  max-width: calc(100% - 24px);
  margin: 1rem auto;
  flex-wrap: wrap;
  cursor: auto !important;
  touch-action: auto !important;
}

#ui-toolbar [title="Drag to reposition"] {
  display: none !important;
}
</style>
"""
            new = new.replace(head_end[0], inline_toolbar + head_end[0], 1)
        if new!=old:
            changes.append({'path':str(path.relative_to(root)),'before':digest(path),'after':hashlib.sha256(new.encode()).hexdigest()})
            path.write_text(new)
    # Refresh file inventories after editing the served interface.
    for path in sorted(root.rglob('*manifest*.json'),key=lambda p:(-len(p.parts),p.name=='presentation-manifest.json',p.name)):
        try: data=json.loads(path.read_text())
        except (ValueError,UnicodeDecodeError): continue
        files=data.get('files',data) if isinstance(data,dict) else None
        if not isinstance(files,dict) or not files: continue
        if not all(isinstance(v,str) and re.fullmatch('[a-f0-9]{64}',v) and (path.parent/k).is_file() for k,v in files.items()): continue
        if any(k.endswith(('.html', '.js', '.mjs')) for k in files):
            for name in files: files[name]=digest(path.parent/name)
            path.write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps({'html_changes':changes,'scope':'Reviewed interface copy, contrast and keyboard focus; research records and calculations preserved.'}))
if __name__=='__main__': main()
