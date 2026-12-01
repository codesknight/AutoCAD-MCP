"""Read-only requested-ID membership. No COM exception ever proves absence."""


def observe_entity_presence(connection, object_ids, *, read_property=None):
    if (
        type(object_ids) is not list
        or not 1 <= len(object_ids) <= 64
        or any(type(value) is not int or not 0 < value <= 2**53 - 1 for value in object_ids)
        or len(set(object_ids)) != len(object_ids)
    ):
        raise ValueError("ENTITY_PRESENCE_IDS_INVALID")
    if read_property is None:
        from autocad_mcp.cad.capture import prop

        read_property = prop
    document = connection.document
    identity = connection.document_id(document)
    space = read_property(document, "ModelSpace")
    before = read_property(space, "Count")
    if type(before) is not int or before < 0:
        raise ValueError("ENTITY_PRESENCE_COUNT_INVALID")
    seen = set()
    # A successful complete native enumeration is the absence witness. Do not
    # convert ObjectIdToObject/COM/not-found errors into an absent result.
    for entity in space:
        value = read_property(entity, "ObjectID")
        if type(value) is not int or not 0 < value <= 2**53 - 1 or value in seen:
            raise ValueError("ENTITY_PRESENCE_NATIVE_ID_INVALID")
        seen.add(value)
    after = read_property(read_property(document, "ModelSpace"), "Count")
    if type(after) is not int or before != after or len(seen) != before:
        raise ValueError("ENTITY_PRESENCE_ENUMERATION_INCOMPLETE_OR_CHANGED")
    if connection.document_id(connection.document) != identity:
        raise ValueError("ENTITY_PRESENCE_DOCUMENT_CHANGED")
    return {
        "contract": "autocad-entity-presence/1",
        "method": "complete-model-space-id-enumeration/1",
        "document_id": identity,
        "scope": "model_space",
        "requested_object_ids": [str(value) for value in object_ids],
        "present_object_ids": [str(value) for value in object_ids if value in seen],
        "absent_object_ids": [str(value) for value in object_ids if value not in seen],
        "complete": True,
        "scanned_entity_count": len(seen),
        "native_count_before": before,
        "native_count_after": after,
        "revision": None,
        "revision_mode": "unsupported",
    }
