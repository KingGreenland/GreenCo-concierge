# Compilers, Runtimes, and Language Toolchains
**Volume:** K-017 · **Version:** 1.0 · **Language:** English · **Provenance:** Original GreenCo-authored curriculum

## Language processing pipeline
Understand source text, lexical analysis, parsing, abstract syntax trees, semantic analysis, intermediate representations, optimization, code generation, linking, loading and runtime execution.

## Interpreters and compilers
Distinguish ahead-of-time compilation, just-in-time compilation, bytecode virtual machines, interpreters and transpilers. Know the trade-offs among portability, startup time, throughput, debugging and runtime checks.

## Build systems
Use reproducible dependency resolution, lockfiles, compiler/runtime version pinning, hermetic builds where feasible, artifact checksums and explicit build inputs. Do not rely on undocumented workstation state.

## Package and dependency management
Review dependency provenance, maintainers, licenses, vulnerabilities, transitive dependencies and update policy. Pin versions, use trusted registries, verify artifacts and preserve a software bill of materials where appropriate.

## Debugging
Read stack traces, inspect symbols and generated artifacts, use debuggers and profilers, isolate minimal reproductions and distinguish source defects from toolchain or environment defects.

## Language interoperability
Understand FFI boundaries, ABI compatibility, serialization formats, memory ownership, exception translation, threading and process boundaries. Validate data at every boundary.

## Safe code generation
Generated source must be deterministic where possible, formatted, linted, compiled and tested in a sandbox. Treat prompts and retrieved examples as untrusted input. Never evaluate generated code in the Concierge process or on production data.

## Version-specific practice
For every language and toolchain, record exact versions and consult official current documentation. This curriculum explains concepts; it does not claim compatibility with every compiler release.
