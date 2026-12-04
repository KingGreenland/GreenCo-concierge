# Piggyback Connectivity Manager

## Purpose
A policy engine for using multiple **authorized and explicitly enabled** network links to keep the GreenCo Concierge connected when one path is weak or congested.

## Current implementation
- Accepts Wi-Fi, Ethernet and cellular link telemetry from a future platform-specific adapter.
- Excludes links that are disabled or not authorized by the device/account owner.
- Scores supplied signal strength, latency and packet loss.
- Allocates throughput within each declared owner limit and an optional overall cap.
- Excludes metered links unless the user opts in.
- Plans ordered, uniquely identified data chunks across links in proportion to allocated capacity. Chunks carry offsets for reassembly by a future authenticated transport.
- Reports status without scanning, probing, joining or attempting to access networks.

## Required transport integration
The present module is a tested scheduling/policy layer, not a Wi-Fi scanner, VPN, modem controller, or live multipath transport. A production adapter must use documented OS APIs and user-authorized credentials; establish authenticated encrypted sessions to GreenCo-controlled endpoints; attach chunk IDs, offsets, integrity hashes and acknowledgements; retry missing chunks; reassemble in order; and close failed paths safely. The server must authenticate the member/device and enforce quotas.

## Congestion and owner policy
Use only published/explicit owner limits and locally observed quality indicators. Reduce offered load when latency or loss rises, respect any captive-portal, network-owner, carrier, workplace or ISP terms, and stop sending when authorization is withdrawn. Do not evade detection, disguise traffic, bypass throttling, crack passwords, or consume a third party's bandwidth without permission. The user may set a global data budget and disable metered links.

## Product status
Implemented as a standalone Python policy module with automated unit tests on the development branch. Platform-specific discovery, OS permission UX, live encrypted multipath transport, server-side aggregation, and device-level deployment remain future integration work. It is not yet active on the public Render service.
