"""Background task entrypoint for scanning quarantined project attachments.

Deploy only as an isolated worker after a private ClamAV service is provisioned.
No worker or scanner is activated by this module itself.
"""
import json

import file_scanner
import project_files


def scan_pending_files(limit=10):
    scanner = file_scanner.capability_status()
    if not scanner["configured"]:
        return {"status": "scanner_not_configured", "claimed": 0, "clean": 0,
                "rejected": 0, "deferred": 0}
    batch = project_files.claim_scan_batch(limit)
    counts = {"status": "completed", "claimed": len(batch), "clean": 0,
              "rejected": 0, "deferred": 0}
    for index, item in enumerate(batch):
        result = file_scanner.scan_bytes(item["content"])
        verdict = result.get("status")
        if verdict == "clean":
            project_files.record_scan_result(
                item["file_id"], "clean", scanner_version="ClamAV INSTREAM",
            )
            counts["clean"] += 1
        elif verdict == "rejected":
            project_files.record_scan_result(
                item["file_id"], "rejected", scanner_version="ClamAV INSTREAM",
                error_summary="Malware signature detected",
            )
            counts["rejected"] += 1
        else:
            detail = result.get("detail", "Scanner unavailable; retry later")
            project_files.record_scan_result(
                item["file_id"], "quarantined", scanner_version="ClamAV INSTREAM",
                error_summary=detail,
            )
            counts["deferred"] += 1
            # Release the remaining claimed files without repeatedly calling an unavailable scanner.
            for remaining in batch[index + 1:]:
                project_files.record_scan_result(
                    remaining["file_id"], "quarantined", scanner_version="ClamAV INSTREAM",
                    error_summary="Scanner unavailable; retry later",
                )
                counts["deferred"] += 1
            counts["status"] = "scanner_unavailable"
            break
    return counts


if __name__ == "__main__":
    print(json.dumps(scan_pending_files()))
