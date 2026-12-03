# Plant Automation and Market Manufacturing — Beta Design

## Purpose
Plant Automation is a company-level, opt-in capability for matching real customer demand with a participating plant's voluntarily declared equipment and available capacity. GreenCo coordinates the opportunity, technical intake, quote preparation, material forecast and approval workflow. A plant can receive qualified work without independently sourcing every customer.

## Settings menu
The company settings menu will expose **Plant Automation**, OFF by default. Enabling it requires a company administrator and separately enables opportunity matching. The setting is an opt-in to receive candidate production opportunities and prepare plans—not permission to buy materials, accept orders, schedule machines or control equipment.

## Plant onboarding and equipment discovery
- The company owner authorizes each site and connection scope.
- Initial equipment records are owner-supplied: machine type, manufacturer/model, processes, materials, working envelope, tolerances, available shifts, capacity, maintenance status, accepted file formats and restrictions.
- A future connector may enumerate only explicitly approved endpoints and documented read-only interfaces. No broad network scans, credential guessing or access to unrelated devices.
- Network data is treated as untrusted until reconciled with the plant's owner and current equipment documentation.
- Wiring diagrams, operating manuals and machine specifications are referenced through owner-approved HTTPS/vendor sources or authorized uploads. File type, source and SHA-256 integrity are recorded. Executable firmware, PLC project downloads, controller backups and safety-system configuration are outside this beta.

## Market production workflow
1. Concierge finds or receives a genuine customer requirement and creates a traceable demand record.
2. Creator Agent decomposes the product into process, material, geometry, tolerance, inspection and documentation requirements.
3. Capability matching compares the requirement with plants that opted in and their declared capacity/availability.
4. The plant receives a candidate job with estimated process plan, quote inputs, delivery assumptions and missing information.
5. Plant accepts or declines and provides/approves the quote. Customer terms and IP permissions are resolved before work is released.
6. Creator Agent produces a material forecast and procurement options early enough to protect lead time.
7. Each purchase request requires the authorized company's approval; orders are not placed automatically.
8. Only after plant and customer approvals can a future production scheduler propose a slot. Machine dispatch remains a separate future safety-reviewed integration.

## Random / market-based production toggle
The requested toggle is implemented conceptually as demand-driven opportunity matching, not arbitrary random jobs. When enabled, the service can surface suitable market orders against spare capacity. It must not invent production, speculate by consuming stock, manufacture without a buyer, or create machine jobs without plant acceptance. If no real demand matches, no production task is generated.

## Permission boundaries
- Default: OFF for every company.
- Company administrator controls enrollment and can turn it OFF at any time.
- Plant-level opt-in and equipment-specific authorization are required.
- Concierge may prepare candidate matches and material forecasts.
- Human approval required for order acceptance, quotes, customer commitments, IP release and material purchases.
- No automatic purchasing, machine dispatch, PLC writes, program downloads, start/stop/reset commands or safety-controller access in this beta.
- Future OT integration must be separately designed with network segmentation, least privilege, signed audit trails, vendor-supported read-only interfaces, independent controls-engineering review, machine risk assessment and commissioning.

## Learning and evolution
Each project should retain a versioned record of requirements, accepted/rejected matches, estimate-vs-actual cycle times, material variance, quality outcomes, downtime causes and human corrections. Company-specific records remain tenant-isolated. Cross-company learning is opt-in and limited to anonymous aggregate signals; no plant drawings, customer identifiers, source code, credentials or proprietary process data are pooled by default.

## Implementation status
This branch adds validation and planning contracts plus tests. It does not yet provide persistent company settings, a settings-menu UI, live network discovery, document retrieval, marketplace listings, demand ingestion, ERP/MES connectors, quotes, procurement, production scheduling or machine control. Those integrations must be implemented and tested separately before the toggle is exposed in a production account.
