"""Plain membership fixtures; not AutoCAD performance or execution evidence."""
from types import SimpleNamespace

import pytest

from autocad_mcp.cad.entity_presence import observe_entity_presence


class Space(list):
    @property
    def Count(self):
        return len(self)


def fixture(ids):
    space = Space(SimpleNamespace(ObjectID=value) for value in ids)
    doc = SimpleNamespace(ModelSpace=space, identity="document-A")
    conn = SimpleNamespace(document=doc, document_id=lambda d: d.identity)
    return conn, lambda obj, name: getattr(obj, name)


def test_requested_partition_uses_ids_only_even_for_large_drawings():
    conn, read = fixture(range(1, 4002))
    calls = []

    def checked(obj, name):
        calls.append(name)
        assert name in {"ModelSpace", "Count", "ObjectID"}
        return read(obj, name)

    value = observe_entity_presence(conn, [1, 4001, 9007199254740991], read_property=checked)
    assert value["requested_object_ids"] == ["1", "4001", "9007199254740991"]
    assert value["present_object_ids"] == ["1", "4001"]
    assert value["absent_object_ids"] == ["9007199254740991"]
    assert value["scanned_entity_count"] == value["native_count_before"] == value["native_count_after"] == 4001
    assert value["complete"] and value["revision"] is None
    assert calls.count("ObjectID") == 4001


def test_empty_native_space_is_a_successful_absence_observation():
    conn, read = fixture([])
    value = observe_entity_presence(conn, [7], read_property=read)
    assert value["absent_object_ids"] == ["7"] and value["complete"]
    assert value["scanned_entity_count"] == 0


@pytest.mark.parametrize("ids", [[], [True], [1.0], ["1"], [0], [-1], [2**53], [1, 1], list(range(1, 66))])
def test_invalid_requests_do_not_read_native_properties(ids):
    conn, _ = fixture([1])
    with pytest.raises(ValueError, match="IDS_INVALID"):
        observe_entity_presence(conn, ids, read_property=lambda *_: pytest.fail("no Native reads"))


@pytest.mark.parametrize("ids", [[1, 1], [0], [True], [1.0], [2**53]])
def test_duplicate_or_invalid_native_ids_never_prove_absence(ids):
    conn, read = fixture(ids)
    with pytest.raises(ValueError, match="NATIVE_ID_INVALID"):
        observe_entity_presence(conn, [42], read_property=read)


def test_read_failure_never_becomes_absent():
    conn, read = fixture([1])

    def fail(obj, name):
        if name == "ObjectID":
            raise RuntimeError("COM read failed; not an absence proof")
        return read(obj, name)

    with pytest.raises(RuntimeError, match="COM read failed"):
        observe_entity_presence(conn, [42], read_property=fail)


def test_failed_enumerator_never_becomes_absent():
    conn, read = fixture([1])

    class Broken(Space):
        def __iter__(self):
            raise RuntimeError("enumeration failed")

    conn.document.ModelSpace = Broken([SimpleNamespace(ObjectID=1)])
    with pytest.raises(RuntimeError, match="enumeration failed"):
        observe_entity_presence(conn, [42], read_property=read)


def test_count_change_or_missing_items_never_proves_absence():
    conn, read = fixture([1])
    counts = iter([2, 2])
    with pytest.raises(ValueError, match="ENUMERATION_INCOMPLETE_OR_CHANGED"):
        observe_entity_presence(conn, [42], read_property=lambda o, n: next(counts) if n == "Count" else read(o, n))
    counts = iter([1, 2])
    with pytest.raises(ValueError, match="ENUMERATION_INCOMPLETE_OR_CHANGED"):
        observe_entity_presence(conn, [42], read_property=lambda o, n: next(counts) if n == "Count" else read(o, n))


def test_changed_document_never_proves_absence():
    conn, read = fixture([1])

    def changed(obj, name):
        if name == "ObjectID":
            conn.document = SimpleNamespace(identity="document-B")
        return read(obj, name)

    with pytest.raises(ValueError, match="DOCUMENT_CHANGED"):
        observe_entity_presence(conn, [42], read_property=changed)
