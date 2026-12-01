"""Native selected-entity WMF evidence, with no entity edits or pixel/WCS claim."""
import math
import hashlib
import tempfile
import time
import traceback
from pathlib import Path
from uuid import uuid4

import pythoncom
from win32com.client import VARIANT

from .capture import CADCaptureError, method, plain, prop, put, retry_read
from .checkpoint import digest, entity_snapshot
from .execution import native_action
from .geometry import to_variant_double_array, to_variant_point
from .query import _entity_summary


def export_entities(connection, file_path, timeout, wait_file, request_id,
                    entity_ids, world_window):
    evidence = dict(contract="autocad-entity-capture/1", request_id=request_id,
                    file_path=file_path, document=None, layout="Model", format="WMF",
                    stage="preflight", capture_mutations_started=False,
                    mutation_uncertain=False, restoration_verified=False,
                    cleanup_verified=False, before=None, after=None, actions=[],
                    restoration_errors=[], error=None, pixel_to_world=None,
                    mapping_mode="isolated native selection, not a pixel-to-WCS transform",
                    requested_entity_ids=entity_ids, selected_entities=[],
                    world_window=world_window, entity_writes=0, file_bytes=None, file_sha256=None)
    app = doc = selection = display = viewport = None
    original = None
    original_view = None
    selection_name = "_MCP_ENTITY_" + uuid4().hex
    export_started = False

    def ready():
        if doc is not None:
            if not connection._same(connection._native_identity(prop(app, "ActiveDocument")),
                                    connection._native_identity(doc)):
                raise RuntimeError("CAD_ENTITY_CAPTURE_DOCUMENT_CHANGED")
            for attempt in range(40):
                if prop(method(app, "GetAcadState")(), "IsQuiescent"):
                    break
                pythoncom.PumpWaitingMessages()
                time.sleep(0.1)
            else:
                raise RuntimeError("CAD_ENTITY_CAPTURE_NOT_QUIESCENT")

    def mutate(name, action):
        ready()
        record = dict(name=name, acknowledged=False)
        evidence["capture_mutations_started"] = True
        evidence["actions"].append(record)
        try:
            result = native_action(name, action)
            record["acknowledged"] = True
            return result
        except Exception:
            evidence["mutation_uncertain"] = True
            raise

    def names():
        sets = prop(doc, "SelectionSets")
        return sorted(prop(method(sets, "Item")(i), "Name") for i in range(prop(sets, "Count")))

    def view_state():
        vp = prop(doc, "ActiveViewport")
        return dict(center=prop(vp, "Center"), height=prop(vp, "Height"),
                    width=prop(vp, "Width"), direction=prop(vp, "Direction"),
                    target=prop(vp, "Target"), twist=method(doc, "GetVariable")("VIEWTWIST"))

    def observe():
        return dict(view={key: plain(value) for key, value in view_state().items()},
                    graphics_background=plain(prop(display, "GraphicsWinModelBackgrndColor")),
                    selections=names(), model_space_count=prop(prop(doc, "ModelSpace"), "Count"),
                    target_fingerprint=digest([entity_snapshot(e) for e in entities]))

    try:
        if (not isinstance(entity_ids, list) or not 1 <= len(entity_ids) <= 64
                or any(type(x) is not int or x <= 0 for x in entity_ids)
                or len(set(entity_ids)) != len(entity_ids)):
            raise ValueError("CAD_ENTITY_CAPTURE_IDS_INVALID")
        if (not isinstance(world_window, list) or len(world_window) != 4
                or any(type(x) not in (int, float) or not math.isfinite(x) or abs(x) > 1e9
                       for x in world_window)
                or world_window[0] >= world_window[2] or world_window[1] >= world_window[3]):
            raise ValueError("CAD_ENTITY_CAPTURE_WINDOW_INVALID")
        if not file_path:
            directory = Path(tempfile.gettempdir()) / "autocad_mcp_exports"
            directory.mkdir(exist_ok=True)
            file_path = str(directory / (uuid4().hex + ".wmf"))
            evidence["file_path"] = file_path
        path = Path(file_path)
        if path.suffix.lower() != ".wmf" or path.exists() or not path.parent.is_dir():
            raise ValueError("CAD_ENTITY_CAPTURE_NEW_WMF_PATH_REQUIRED")
        app, doc = connection.app, connection.document
        ready()
        if not prop(prop(doc, "ActiveLayout"), "ModelType"):
            raise ValueError("CAD_ENTITY_CAPTURE_MODEL_REQUIRED")
        evidence["document"] = prop(doc, "Name")
        display = prop(prop(app, "Preferences"), "Display")
        viewport = prop(doc, "ActiveViewport")
        original_view = view_state()
        if (len(original_view["direction"]) != 3
                or any(abs(a-b) > 1e-8 for a, b in zip(original_view["direction"], [0, 0, 1]))
                or abs(math.remainder(float(original_view["twist"]), math.tau)) > 1e-8):
            raise ValueError("CAD_ENTITY_CAPTURE_TOP_VIEW_REQUIRED")
        space_id = prop(prop(doc, "ModelSpace"), "ObjectID")
        entities = [method(doc, "ObjectIdToObject")(value) for value in entity_ids]
        for entity in entities:
            if prop(entity, "OwnerID") != space_id:
                raise ValueError("CAD_ENTITY_CAPTURE_MODEL_OWNER_REQUIRED")
            box = _entity_summary(entity).get("bounding_box")
            if not box:
                raise ValueError("CAD_ENTITY_CAPTURE_BOUNDS_REQUIRED")
            low, high = box["min"], box["max"]
            if (abs(low[2]) > 1e-6 or abs(high[2]) > 1e-6
                    or low[0] < world_window[0]-1e-6 or low[1] < world_window[1]-1e-6
                    or high[0] > world_window[2]+1e-6 or high[1] > world_window[3]+1e-6):
                raise ValueError("CAD_ENTITY_CAPTURE_BOUNDS_OUTSIDE_WINDOW")
        rows = [entity_snapshot(e) for e in entities]
        if [int(row["object_id"]) for row in rows] != entity_ids:
            raise ValueError("CAD_ENTITY_CAPTURE_ID_MISMATCH")
        evidence["selected_entities"] = [dict(object_id=row["object_id"],
            handle=row["handle"], type=row["type"], native_sha256=digest(row)) for row in rows]
        evidence["saved_flag_before"] = bool(prop(doc, "Saved"))
        evidence["before"] = observe()
        if selection_name in evidence["before"]["selections"]:
            raise ValueError("CAD_ENTITY_CAPTURE_SELECTION_EXISTS")
        translate = method(prop(doc, "Utility"), "TranslateCoordinates")
        x0, y0, x1, y1 = world_window
        corners = [retry_read(lambda x=x, y=y: translate(to_variant_point(x, y, 0), 0, 2, False))
                   for x in (x0, x1) for y in (y0, y1)]
        left, right = min(p[0] for p in corners), max(p[0] for p in corners)
        bottom, top = min(p[1] for p in corners), max(p[1] for p in corners)
        if (not all(type(original_view[k]) in (int, float)
                    and math.isfinite(original_view[k]) and original_view[k] > 0
                    for k in ("width", "height"))
                or any(len(point) != 3 or any(not math.isfinite(v) for v in point)
                       for point in corners)):
            raise ValueError("CAD_ENTITY_CAPTURE_VIEW_INVALID")
        aspect = original_view["width"] / original_view["height"]
        height = max(top-bottom, (right-left)/aspect)
        center = [(left+right)/2, (bottom+top)/2]
        # Resolve all mutator DISPIDs before the first transient UI mutation.
        add_selection = method(prop(doc, "SelectionSets"), "Add")
        export = method(doc, "Export")
        evidence["stage"] = "select"
        selection = mutate("selection_add", lambda: add_selection(selection_name))
        values = VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH,
                         tuple(getattr(e, "_oleobj_", e) for e in entities))
        mutate("selection_items", lambda: method(selection, "AddItems")(values))
        if (prop(selection, "Count") != len(entity_ids)
                or {str(prop(method(selection, "Item")(i), "ObjectID"))
                    for i in range(prop(selection, "Count"))} != {str(x) for x in entity_ids}):
            raise RuntimeError("CAD_ENTITY_CAPTURE_SELECTION_MISMATCH")
        evidence["stage"] = "configure"
        mutate("set_view_center", lambda: put(viewport, "Center", to_variant_double_array(center)))
        mutate("set_view_height", lambda: put(viewport, "Height", height))
        mutate("set_view_width", lambda: put(viewport, "Width", height*aspect))
        mutate("apply_capture_view", lambda: put(doc, "ActiveViewport", getattr(viewport, "_oleobj_", viewport)))
        mutate("graphics_background", lambda: put(display, "GraphicsWinModelBackgrndColor", 16777215))
        method(doc, "Regen")(1)
        ready()
        evidence["capture_view"] = {key: plain(value) for key, value in view_state().items()}
        actual = evidence["capture_view"]
        if (any(abs(a-b) > 1e-7 for a, b in zip(actual["center"], center))
                or actual["height"] < top-bottom-1e-7
                or actual["width"] < right-left-1e-7):
            raise RuntimeError("CAD_ENTITY_CAPTURE_VIEW_NOT_APPLIED")
        evidence["target_view_verified"] = True
        evidence["stage"] = "export"
        export_started = True
        mutate("export_selection_wmf", lambda: export(str(path.with_suffix("")), "WMF", selection))
        evidence["stage"] = "artifact"
        wait_file(file_path, timeout)
        if not 0 < path.stat().st_size <= 64*1024*1024:
            raise ValueError("CAD_ENTITY_CAPTURE_FILE_SIZE_INVALID")
        raw = path.read_bytes()
        evidence["file_bytes"] = len(raw)
        evidence["file_sha256"] = hashlib.sha256(raw).hexdigest()
    except Exception as error:
        original = error
        evidence["error"] = dict(type=type(error).__name__, message=str(error),
                                 hresult=getattr(error, "hresult", None), traceback=traceback.format_exc())
    finally:
        def recover(name, action):
            try:
                mutate(name, action)
            except Exception as error:
                evidence["restoration_errors"].append(dict(action=name, error=str(error)))
        if evidence["before"] is not None and evidence["capture_mutations_started"]:
            # Only the privately created selection is deleted; never erase objects.
            if selection is not None:
                recover("selection_delete", lambda: method(selection, "Delete")())
            for name, key, convert in (("Center", "center", to_variant_double_array),
                                       ("Height", "height", lambda v: v),
                                       ("Width", "width", lambda v: v)):
                recover("restore_view_"+key,
                        lambda n=name, k=key, c=convert: put(viewport, n, c(original_view[k])))
            recover("restore_active_view", lambda: put(doc, "ActiveViewport", getattr(viewport, "_oleobj_", viewport)))
            recover("restore_graphics_background", lambda: put(display,
                "GraphicsWinModelBackgrndColor", evidence["before"]["graphics_background"]))
            try:
                ready()
                evidence["after"] = observe()
                evidence["saved_flag_after"] = bool(prop(doc, "Saved"))
                evidence["cleanup_verified"] = (evidence["after"]["selections"]
                                                  == evidence["before"]["selections"])
                evidence["restoration_verified"] = (evidence["after"] == evidence["before"]
                    and not evidence["mutation_uncertain"] and not evidence["restoration_errors"])
            except Exception as error:
                evidence["restoration_errors"].append(dict(action="verify_restore", error=str(error)))
        elif not evidence["capture_mutations_started"]:
            evidence["after"] = evidence["before"]
            evidence["restoration_verified"] = evidence["cleanup_verified"] = True
    if original or not evidence["restoration_verified"] or not export_started:
        raise CADCaptureError(evidence) from original
    evidence["stage"] = "complete"
    return {"result": file_path, "capture": evidence} if request_id else file_path
