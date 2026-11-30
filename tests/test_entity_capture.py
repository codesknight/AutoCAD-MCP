"""Deterministic COM fixtures; no AutoCAD or real WMF rendering evidence."""
from types import SimpleNamespace
from pathlib import Path
import pytest
from autocad_mcp.cad import entity_capture as capture
from autocad_mcp.cad.capture import CADCaptureError


def fixture(tmp_path, monkeypatch, *, export_error=False, altered=False, cleanup_noop=False,
            view_noop=False):
    calls = []
    entities = {i: SimpleNamespace(ObjectID=i, OwnerID=99, marker='original') for i in [1, 2]}
    viewport = SimpleNamespace(Center=(0., 0.), Height=10., Width=20.,
                               Direction=(0., 0., 1.), Target=(0., 0., 0.))
    sets = {'user-selection': SimpleNamespace(Name='user-selection')}
    class Selection:
        def __init__(self, name):
            self.Name, self.items = name, []
        @property
        def Count(self):
            return len(self.items)
        def AddItems(self, items):
            calls.append('add_items')
            self.items.extend(items)
        def Item(self, index):
            return self.items[index]
        def Delete(self):
            calls.append('delete_selection')
            if not cleanup_noop:
                del sets[self.Name]
    class Selections:
        @property
        def Count(self):
            return len(sets)
        def Item(self, index):
            return list(sets.values())[index]
        def Add(self, name):
            calls.append('add_selection')
            result = Selection(name)
            sets[name] = result
            return result
    def export(path, extension, selected):
        calls.append('export')
        assert extension == 'WMF' and selected.Count == 1
        if export_error:
            raise RuntimeError('Fixture lost export acknowledgement')
        if altered:
            entities[1].marker = 'changed'
        Path(path+'.wmf').write_bytes(b'fixture-not-a-real-metafile')
    doc = SimpleNamespace(Name='fixture.dwg', Saved=True, ActiveViewport=viewport,
                          ActiveLayout=SimpleNamespace(ModelType=True), SelectionSets=Selections(),
                          ModelSpace=SimpleNamespace(ObjectID=99, Count=2),
                          ObjectIdToObject=lambda value: entities[value],
                          GetVariable=lambda _: 0., Export=export, Regen=lambda _: None,
                          Utility=SimpleNamespace(TranslateCoordinates=lambda p, *_: p.value))
    app = SimpleNamespace(ActiveDocument=doc, GetAcadState=lambda: SimpleNamespace(IsQuiescent=True),
                          Preferences=SimpleNamespace(Display=SimpleNamespace(GraphicsWinModelBackgrndColor=0)))
    connection = SimpleNamespace(app=app, document=doc, _native_identity=id,
                                 _same=lambda a, b: a == b)
    monkeypatch.setattr(capture, 'VARIANT', lambda _type, value: value)
    monkeypatch.setattr(capture, 'entity_snapshot', lambda e: dict(object_id=str(e.ObjectID),
        handle=str(e.ObjectID), type='fixture', fields={'marker': e.marker}))
    monkeypatch.setattr(capture, '_entity_summary', lambda _: {
        'bounding_box': {'min': [2., 2., 0.], 'max': [4., 4., 0.]}})
    def put(obj, name, value):
        if view_noop and obj is viewport and name in {'Center', 'Height', 'Width'}:
            return
        setattr(obj, name, getattr(value, 'value', value))
    monkeypatch.setattr(capture, 'put', put)
    def run(ids=None, window=None, path=None):
        return capture.export_entities(connection, str(path or tmp_path/'target.wmf'), 1,
            lambda p, _: Path(p).is_file() or pytest.fail('Missing fixture artifact'), 'fixture-capture',
            [1] if ids is None else ids, [1., 1., 5., 5.] if window is None else window)
    return SimpleNamespace(run=run, calls=calls, entities=entities, doc=doc, app=app, sets=sets)


def test_selected_capture_restores_view_and_only_deletes_its_private_selection(tmp_path, monkeypatch):
    f = fixture(tmp_path, monkeypatch)
    value = f.run()['capture']
    assert value['contract'] == 'autocad-entity-capture/1'
    assert value['before'] == value['after']
    assert value['restoration_verified'] and value['cleanup_verified']
    assert value['target_view_verified'] and not value['mutation_uncertain']
    assert value['entity_writes'] == 0 and len(value['selected_entities']) == 1
    assert list(f.sets) == ['user-selection'] and f.calls.count('export') == 1


@pytest.mark.parametrize('ids', [[], [1, 1], [True], [0], [-1], list(range(1, 66))])
def test_bad_selection_is_rejected_before_any_native_ui_mutation(tmp_path, monkeypatch, ids):
    f = fixture(tmp_path, monkeypatch)
    with pytest.raises(CADCaptureError) as info:
        f.run(ids=ids)
    assert not info.value.evidence['capture_mutations_started']
    assert info.value.evidence['restoration_verified'] and not f.calls


@pytest.mark.parametrize('case', ['outside', 'plane', 'foreign', 'extension', 'unsupported'])
def test_scope_or_format_rejection_never_creates_a_selection(tmp_path, monkeypatch, case):
    f = fixture(tmp_path, monkeypatch)
    if case == 'foreign':
        f.entities[1].OwnerID = 999
    if case == 'plane':
        f.doc.ActiveViewport.Direction = [0, 1, 0]
    if case == 'unsupported':
        monkeypatch.setattr(capture, 'entity_snapshot', lambda _: (_ for _ in ()).throw(ValueError('Unsupported entity')))
    with pytest.raises(CADCaptureError) as info:
        f.run(window=[0, 0, 1, 1] if case == 'outside' else None,
              path=tmp_path/'wrong.png' if case == 'extension' else None)
    assert not info.value.evidence['capture_mutations_started'] and not f.calls


def test_export_unknown_is_never_retried_or_downgraded_after_matching_restore(tmp_path, monkeypatch):
    f = fixture(tmp_path, monkeypatch, export_error=True)
    with pytest.raises(CADCaptureError) as info:
        f.run()
    e = info.value.evidence
    assert e['mutation_uncertain'] and not e['restoration_verified']
    assert e['cleanup_verified'] and e['before'] == e['after']
    assert f.calls.count('export') == 1 and f.calls.count('delete_selection') == 1


@pytest.mark.parametrize('case', ['geometry', 'cleanup'])
def test_postflight_mismatch_cannot_claim_restoration(tmp_path, monkeypatch, case):
    f = fixture(tmp_path, monkeypatch, altered=case == 'geometry', cleanup_noop=case == 'cleanup')
    with pytest.raises(CADCaptureError) as info:
        f.run()
    assert not info.value.evidence['restoration_verified']
    assert not info.value.evidence['mutation_uncertain']
    assert info.value.evidence['before'] != info.value.evidence['after']


def test_acknowledged_noop_view_is_detected_before_export(tmp_path, monkeypatch):
    f = fixture(tmp_path, monkeypatch, view_noop=True)
    with pytest.raises(CADCaptureError) as info:
        f.run()
    assert info.value.evidence['error']['message'] == 'CAD_ENTITY_CAPTURE_VIEW_NOT_APPLIED'
    assert info.value.evidence['restoration_verified']
    assert not info.value.evidence['mutation_uncertain'] and 'export' not in f.calls
