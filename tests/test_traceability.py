import ast
import json
import re
from pathlib import Path
import yaml

ROOT=Path(__file__).resolve().parents[1]


def test_NFR05_all_48_AC_have_existing_runnable_tests():
    mapping=json.loads((ROOT/'docs/traceability.json').read_text(encoding='utf-8'))
    assert len(mapping)==12 and sum(len(acs) for acs in mapping.values())==48
    for sid,acs in mapping.items():
        story=ROOT/f'_bmad-output/planning-artifacts/stories/{sid}.md'
        assert story.exists()
        for ac,tests in acs.items():
            assert '### '+ac in story.read_text(encoding='utf-8')
            for nodeid in tests:
                file,name=nodeid.split('::')
                tree=ast.parse((ROOT/file).read_text(encoding='utf-8'))
                assert any(isinstance(n,ast.FunctionDef) and n.name==name for n in tree.body)


def test_NFR05_all_FR_and_NFR_in_traceability():
    prd=(ROOT/'_bmad-output/planning-artifacts/PRD.md').read_text(encoding='utf-8')
    epics=(ROOT/'_bmad-output/planning-artifacts/epics.md').read_text(encoding='utf-8')
    for fid in set(re.findall(r'FR-\d{2}',prd)):assert fid in epics
    trace=(ROOT/'docs/traceability.md').read_text(encoding='utf-8')
    for i in range(1,6):assert f'NFR-0{i}' in trace


def test_no_unverified_story_marked_done():
    data=yaml.safe_load((ROOT/'_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8'))
    for story in data['stories'].values():
        if story['status']=='done':
            assert all(story['evidence'].values())
