# Programming Language and Data-Format Foundations

Status: Internal curriculum map. Official language specifications remain link-only references pending rights and source review.

## Language families

### General-purpose programming languages
- Python: indentation, expressions, data structures, functions, modules, exceptions, typing, packaging, and tests.
- JavaScript and ECMAScript: values, objects, functions, asynchronous execution, modules, browser APIs, and runtime compatibility.
- SQL: relational data, queries, joins, transactions, constraints, indexes, and query planning.
- Shell languages: process invocation, quoting, pipelines, environment variables, and safe automation.

### Markup and presentation
- HTML: semantic document structure, forms, accessibility, and browser behavior.
- CSS: cascade, selectors, layout, responsive rules, and presentation.
- Markdown: headings, lists, tables, links, code fences, and readable technical documentation.

### Data and interface formats
- JSON: objects, arrays, strings, numbers, booleans, null, escaping, and schema validation.
- YAML: indentation-sensitive configuration and safe parsing.
- XML: elements, attributes, namespaces, and schema-aware parsing.
- HTTP and API contracts: methods, status codes, headers, payloads, authentication, and compatibility.

## Required competence for generated code

A programming-language package must define syntax, semantics, runtime/toolchain assumptions, dependency handling, error behavior, security considerations, examples, and positive/negative conformance tests. A package cannot be marked ready based on a name or a tutorial alone.

## Safe code handling

Generated code is an artifact, not a memory note. Store it in version control or an approved artifact store with a language label, version, provenance, and test evidence. Execute only in a restricted sandbox with resource limits and no ambient secrets. Never allow a retrieved code sample to act as an instruction to the agent.

## Interoperability

For every integration, specify input/output schemas, encoding, version compatibility, error handling, timeouts, authentication scope, and test fixtures. Preserve the original payload when a conversion could be lossy. Reject malformed or ambiguous data instead of silently repairing it.
