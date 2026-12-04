"""Background task entrypoint for scanning quarantined project attachments.

Deploy only as an isolated worker after a private ClamAV service is provisioned.
No worker or scanner is activated by this module itself.
"""
import json

import clamd_scanner
import project_files


def scan_pending_files(limit=10):
    if not clamd_scanner.is_configured():
        return {"status": "scanner_not_configured", "claimed": 0, "clean": 0,
                "rejected": 0, "deferred": 0}
    batch = project_files.claim_scan_batch(limit)
    counts = {"status": "completed", "claimed": len(batch), "clean": 0,
              "rejected": 0, "deferred": 0}
    for index, item in enumerate(batch):
        try:
            clamd_scanner.scan_bytes(item["content"])
        except clamd_scanner.MalwareDetected:
            project_files.record_scan_result(
                item["file_id"], "rejected", scanner_version="ClamAV INSTREAM",
                error_summary="Malware signature detected",
            )
            counts["rejected"] += 1
        except clamd_scanner.ScannerUnavailable as exc:
            project_files.record_scan_result(
                item["file_id"], "quarantined", scanner_version="ClamAV INSTREAM",
                error_summary=str(exc),
            )
            counts["deferred"] += 1
            # Release the remaining claimed files without calling an unavailable scanner.
            for remaining in batch[index + 1:]:
                project_files.record_scan_result(
                    remaining["file_id"], "quarantined", scanner_version="ClamAV INSTREAM",
                    error_summary="Scanner unavailable; retry later",
                )
                counts["deferred"] += 1
            counts["status"] = "scanner_unavailable"
            break
        except Exception:
            project_files.record_scan_result(
                item["file_id"], "quarantined", scanner_version="ClamAV INSTREAM",
                error_summary="Unexpected scan failure; retry later",
            )
            counts["deferred"] += 1
        else:
            project_files.record_scan_result(
                item["file_id"], "clean", scanner_version="ClamAV INSTREAM",
            )
            counts["clean"] += 1
    return counts


if __name__ == "__main__":
    print(json.dumps(scan_pending_files()))
