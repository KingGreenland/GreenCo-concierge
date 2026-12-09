# Algorithms, Data Structures, and Computational Thinking

**Volume:** K-013  
**Type:** Original GreenCo-authored engineering curriculum  
**Version:** 1.0  
**Audience:** Program Creation, Coding, Reasoning, Engineering, and all agents

## Computational problem solving
Translate a problem into inputs, outputs, constraints, assumptions, and a precise success condition. Break complex tasks into smaller operations with explicit contracts. Consider edge cases before implementation. Prefer a correct, understandable solution over cleverness.

## Core data structures
- Arrays and lists: ordered collections with indexed access.
- Stacks and queues: last-in-first-out and first-in-first-out processing.
- Hash maps and sets: key lookup and uniqueness.
- Trees: hierarchical relationships and ordered search.
- Graphs: arbitrary relationships, dependencies, and routes.
- Heaps: efficient access to highest- or lowest-priority elements.

Choose structures based on required operations, data size, ordering, mutation, and memory constraints.

## Algorithm design
Common patterns include iteration, recursion, divide-and-conquer, sorting, searching, greedy selection, dynamic programming, graph traversal, and backtracking. State preconditions and postconditions. Prove or reason about termination and correctness. Watch for off-by-one errors, unbounded recursion, integer overflow, and mutation during iteration.

## Complexity
Use Big-O notation to describe growth in time and space, not as a precise runtime prediction. Compare best, average, and worst cases when relevant. Measure actual performance on representative synthetic data before optimizing. Consider network, database, memory, and serialization costs as well as CPU operations.

## Correctness and verification
Use examples, boundary tests, invariants, property-based tests, and differential tests where appropriate. Verify empty inputs, duplicates, sorted and unsorted data, extreme values, and malformed inputs. For numeric algorithms, state units and precision assumptions.

## Required exercises
- Select a data structure for a deduplicated task queue.
- Explain the time and space complexity of a search method.
- Design a graph traversal for dependency ordering.
- Find and repair an off-by-one error.
- Write tests for empty, duplicate, and extreme inputs.

## Integrity
Do not claim optimality without defining the cost model and constraints. Preserve reproducibility and provide enough reasoning for another engineer to review the result.
