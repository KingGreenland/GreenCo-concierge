"""Background task entrypoint for scanning quarantined project attachments.

Deploy only as an isolated worker after a private ClamAV service is provisioned.
No worker or scanner is activated by this module itself.
"""
import json

import file_scanner
import project_files
import project_artifacts


def _scan_store(store, *, id_field, deferred_status, limit):
    """Share the fail-closed scan loop while preserving each store lifecycle."""
    scanner = file_scanner.capability_status()
    if not scanner["configured"]:
        return {"status": "scanner_not_configured", "claimed": 0, "clean": 0,
                "rejected": 0, "deferred": 0}

    batch = store.claim_scan_batch(limit)
    counts = {"status": "completed", "claimed": len(batch), "clean": 0,
              "rejected": 0, "deferred": 0}
    for index, item in enumerate(batch):
        result = file_scanner.scan_bytes(item["content"])
        verdict = result.get("status")
        if verdict == "clean":
            store.record_scan_result(
                item[id_field], "clean", scanner_version="ClamAV INSTREAM",
            )
            counts["clean"] += 1
        elif verdict == "rejected":
            store.record_scan_result(
                item[id_field], "rejected", scanner_version="ClamAV INSTREAM",
                error_summary="Malware signature detected",
            )
            counts["rejected"] += 1
        else:
            detail = result.get("detail", "Scanner unavailable; retry later")
            store.record_scan_result(
                item[id_field], deferred_status,
                scanner_version="ClamAV INSTREAM", error_summary=detail,
            )
            counts["deferred"] += 1
            # Stop scanning after the first unavailable/error result.
            for remaining in batch[index + 1:]:
                store.record_scan_result(
                    remaining[id_field], deferred_status,
                    scanner_version="ClamAV INSTREAM",
                    error_summary="Scanner unavailable; retry later",
                )
                counts["deferred"] += 1
            counts["status"] = "scanner_unavailable"
            break
    return counts


def scan_pending_files(limit=10):
    """Scan quarantined project attachments."""
    return _scan_store(
        project_files, id_field="file_id", deferred_status="quarantined", limit=limit,
    )


def scan_pending_artifacts(limit=10):
    """Scan versioned project artifacts using the same private ClamAV client."""
    return _scan_store(
        project_artifacts, id_field="artifact_id", deferred_status="unscanned", limit=limit,
    )


if __name__ == "__main__":
    print(json.dumps({"attachments": scan_pending_files(), "artifacts": scan_pending_artifacts()}))
