# Week 1 — Process Mining Concepts Checklist

Use this checklist to review or fill in definitions as you learn. Mark each item as understood with a checkmark.

---

## Core Event Log Concepts

### Event Log
- **Definition:** A structured collection of records that capture what happened in a process. Each record represents one event (an action taken at a specific time for a specific case).
- **Status:** [ ] Reviewed

### Case ID
- **Definition:** A unique identifier that groups all events belonging to the same process instance (e.g., one loan application, one order, one patient visit).
- **Status:** [ ] Reviewed

### Activity
- **Definition:** The name of the process step or action recorded in an event (e.g., "A_Create Application", "W_Handle Leads").
- **Status:** [ ] Reviewed

### Timestamp
- **Definition:** The date and time when an event occurred. Used to order events within a case and measure durations.
- **Status:** [ ] Reviewed

### Resource
- **Definition:** The person, system, or role that executed the activity (e.g., "User_123", "System", "Risk Analyst").
- **Status:** [ ] Reviewed

---

## Process Structure Concepts

### Trace
- **Definition:** The ordered sequence of activities for a single case. For example: [Create Application → Validate → Approve → Close].
- **Status:** [ ] Reviewed

### Variant
- **Definition:** A unique trace pattern. Multiple cases may follow the same sequence of activities — that sequence is a variant. Some variants are common; many are rare.
- **Status:** [ ] Reviewed

---

## Performance Metrics

### Throughput Time
- **Definition:** The total elapsed time from the first event to the last event of a case. Also called cycle time or lead time.
- **Status:** [ ] Reviewed

### Waiting Time
- **Definition:** The idle time between two consecutive activities in a case — time when no work is being done but the case is not closed.
- **Status:** [ ] Reviewed

### Bottleneck
- **Definition:** A step or resource in the process that causes disproportionate delays. Cases queue up waiting for this step.
- **Status:** [ ] Reviewed

---

## Quality and Conformance Concepts

### Rework Loop
- **Definition:** When a case revisits an earlier activity, indicating that a step had to be repeated (e.g., resubmit a form, re-check a document). A sign of inefficiency or error.
- **Status:** [ ] Reviewed

---

## Process Mining Techniques

### Process Discovery
- **Definition:** Automatically learning a process model (e.g., DFG, Petri net) from the event log without a predefined model. Shows what actually happens.
- **Status:** [ ] Reviewed

### Conformance Checking
- **Definition:** Comparing the discovered or actual process against a reference model to identify deviations, skipped steps, or unauthorized paths.
- **Status:** [ ] Reviewed

### Process Enhancement
- **Definition:** Enriching an existing process model with performance data (e.g., adding waiting times, frequencies, or resource info to a Petri net).
- **Status:** [ ] Reviewed

---

*Last updated: Week 1 setup*
