# Optional observed ModelSpace ID presence

`query_entity_presence(object_ids)` is an optional readonly operation behind `execute_observed_operation`, advertised in execution capabilities. It is not an additional public MCP tool. The input is 1–64 distinct positive JavaScript-safe integer IDs; strings, booleans and floats are rejected before Native access.

The COM adapter enumerates the entire current ModelSpace and reads only ObjectID. Count before and after must equal the number of unique scanned IDs, and document identity must remain unchanged. It returns `autocad-entity-presence/1`, method `complete-model-space-id-enumeration/1`, document identity, explicit ModelSpace scope, requested/present/absent canonical decimal strings, completion and counts. Any getter, enumeration, duplicate-ID, count or identity error fails the operation. A failed COM lookup never proves absence.

Revision is null/unsupported. This is not an atomic database snapshot, an O(1) lookup, a PaperSpace proof or a substitute for strict Native geometry, batch, visual or saved/reopened file verification. Only the requested-ID partition is returned; the complete drawing cache must not be refreshed from that response.

Cader requires the successful delete ACK with complete exact affected identity before using this observation. Older services retain full-query readback. Malformed or failed advertised observations must not trigger a silent fallback or replay of the delete. Same-owner recovery can independently query a reliable full snapshot.
