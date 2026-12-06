# Networking, IP Configuration, and Network Administration

**Domain:** networking, system administration, security, connectivity  
**Audience:** beginner through advanced network operators  
**Status:** GreenCo-authored technical baseline. Live changes require an approved diagram, change window, and rollback plan.

## 1. Network model

A network connects endpoints through links, switches, routers, wireless access points, firewalls, and service gateways. Use TCP/IP to reason about link, internet, transport, and application behavior. The OSI model is useful troubleshooting vocabulary, not a requirement that every implementation maps neatly to seven boxes.

Packet paths depend on interface configuration, route selection, neighbor discovery, routing policy, firewall rules, NAT, DNS, transport state, and application behavior. Diagnose one layer at a time and record evidence.

## 2. IPv4 addressing and CIDR

IPv4 addresses are 32-bit values, conventionally written as four decimal octets. A CIDR prefix such as /24 specifies how many leading bits identify the network. Remaining bits are available for addresses, subject to subnet conventions and environment.

For an IPv4 prefix /p, address count is 2^(32-p). Do not assume every address is assignable to a host; traditional subnets reserve network and broadcast addresses, while point-to-point and provider environments may differ. Independently verify network, prefix, mask, usable range, gateway, and overlap.

Private IPv4 ranges include 10.0.0.0/8, 172.16.0.0/12, and 192.168.0.0/16. These are not globally routable public addresses. Other special-purpose ranges exist; consult IANA rather than treating all non-public-looking ranges as interchangeable. Avoid overlapping CIDRs between offices, cloud networks, VPNs, customer networks, and partners.

## 3. IPv6

IPv6 uses 128-bit addresses and supports global unicast, unique-local, link-local, multicast, and anycast addressing. IPv6 has no broadcast. Neighbor Discovery replaces several IPv4 ARP functions. Address configuration may use SLAAC, DHCPv6, or both according to design.

Use canonical compressed notation, preserve prefix length, and distinguish link-local addresses (which often require interface scope) from global addresses. Do not disable IPv6 merely to hide a connectivity issue; diagnose DNS, routing, firewall, and application behavior for both protocol families.

## 4. DHCP and address management

DHCP supplies configuration such as IP address, subnet/prefix, gateway, DNS servers, lease duration, and other options. Plan non-overlapping dynamic pools, static reservations, excluded ranges, lease times, failover, and rogue-server protection.

An IPAM record should include address/prefix and family; allocation status and purpose; environment/site/VLAN/subnet and owner; gateway and DNS policy; DHCP scope/reservation; device or service identity; allocation and expiry dates; change ticket; and last verification.

Never assign a static address inside an active dynamic pool without reservation or exclusion. Detect duplicate addresses and stale reservations before expanding a subnet.

## 5. DNS

DNS translates names to records. Understand authoritative and recursive roles, zones, delegation, TTL, caching, A/AAAA, CNAME, MX, TXT, SRV, NS, SOA, PTR, and DNSSEC. Changes may not appear immediately because resolvers cache data for TTL and may use negative caching.

A domain change plan verifies registrar, authoritative nameservers, zone ownership, DNSSEC state, current records, target values, TTL, certificate validation, rollback values, and propagation checks. Do not delete old records until replacement is verified. Treat the authoritative zone/provider as source of truth, not a single public lookup.

## 6. Routing, switching, VLANs, and NAT

A host selects a route using prefix specificity, then metrics and policy rules. A default route is used when no more-specific route applies. Routes may be static or learned dynamically. OSPF and BGP require specialist design and careful policy controls.

VLANs create logical Layer-2 segments. Inter-VLAN traffic requires routing and firewall policy. NAT translates addresses/ports; it is not a substitute for authentication or firewalling. Document ingress/egress paths, trust zones, NAT rules, and why each rule exists.

## 7. Firewalls and network security

Use default-deny for inbound exposure where feasible and allow only required source, destination, protocol, and port. Separate management, application, database, guest, industrial/OT, and customer networks. Apply egress controls to sensitive workloads. Review each rule for owner, business purpose, scope, expiry, and last use.

Do not expose databases, admin consoles, SSH, remote desktop, or internal control protocols directly to the public internet without documented architecture. Prefer private networking, VPN, identity-aware access, and just-in-time administration. Segment industrial control and robotics networks from office and public web systems; use brokered interfaces where appropriate.

TLS protects transport but does not prove a peer is trustworthy by itself. Validate certificates, hostnames, trust chains, and protocol versions. Do not invent custom cryptographic protocols.

## 8. Network change workflow

Identify authorized owner and exact device/service; capture current configuration and restorable backup; draw current/target topology; identify affected routes/dependencies; validate address plan and overlapping CIDRs; model firewall/routing changes; test in lab/non-production; schedule and communicate; apply a small reversible change; verify addressing, DNS, route, firewall, TLS, and expected/denied paths; record final configuration and results.

Never make broad firewall or routing changes based solely on “internet access denied.” Confirm whether fault is DNS, routing, ACL, proxy, TLS, origin policy, application authorization, or provider egress.

## 9. Troubleshooting sequence

Check link/interface and VLAN; assigned address/prefix/gateway/DHCP lease; local route and neighbor state; DNS resolver and authoritative answer; approved destination reachability; listening socket/port/firewall/NAT/TLS; HTTP host header/reverse proxy/application logs/authorization; provider allowlists, egress, service state, regional incident, and quotas.

Use packet captures only when authorized, minimize personal data, protect capture files, and delete under retention policy.

## 10. GreenCo network inventory

For every network/service record: environment, purpose, owner, CIDR, address family, VLAN/subnet, gateway, DNS, DHCP scope, route table reference, NAT reference, firewall policy reference, ingress/egress exposure, VPN/private-link reference, certificate owner, monitoring, backup/export path, last test, change record, and review date. Keep sensitive topology and security rules access-controlled.

## 11. Authoritative references

- IETF RFC Editor: https://www.rfc-editor.org/
- IPv4 specification RFC 791: https://www.rfc-editor.org/info/rfc791
- IPv6 specification RFC 8200 and updates: https://www.rfc-editor.org/info/rfc8200
- IANA number registries: https://www.iana.org/numbers/registries
- IANA protocol registries: https://www.iana.org/protocols
- ARIN: https://www.arin.net/
- ICANN: https://www.icann.org/
- NIST Secure DNS Deployment Guide SP 800-81 Rev. 3: https://csrc.nist.gov/pubs/sp/800/81/r3/final
- Ubuntu Server networking: https://ubuntu.com/server/docs/

**Reference handling:** RFCs may be updated or obsoleted. Check RFC Editor status and linked updates before using an RFC as current operational guidance. IANA registries are authoritative for protocol number assignments.