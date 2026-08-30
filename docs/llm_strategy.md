# LLM Strategy — AI Process Intelligence MVP

## Overview

This document defines how Large Language Models (LLMs) will be used in this project, including data handling boundaries and output format requirements.

---

## Default Strategy: Hybrid LLM Approach

The default approach is to use LLMs only with **anonymized or aggregated KPI outputs** — not raw event log data.

**Workflow:**
1. Run Python scripts to compute process KPIs (e.g., average throughput time, top bottlenecks, variant frequencies).
2. Export structured summaries (JSON or tabular format) from EDA and process mining steps.
3. Pass only these structured summaries to the LLM for interpretation, narrative generation, or report drafting.

**Benefits:**
- No sensitive data exposure.
- LLM output is grounded in actual computed metrics, not hallucinated statistics.
- Easily auditable: input to LLM is always a small, human-readable summary.

---

## Local LLM (Optional — Not Required for Phase 1)

A local LLM (e.g., Ollama + Mistral or LLaMA) can be tested in later phases for:
- Offline narrative generation
- Sensitive environment deployments
- Reducing external API dependency

**Status:** Not required for Week 1 or Phase 1. Deferred to Phase 2+.

---

## Data Privacy Boundary

> **Raw sensitive company data must not be sent to external AI systems.**

For this MVP:
- The BPIC 2017 dataset is public and anonymized — external LLM use is acceptable for structured reporting experiments.
- If this project is later adapted for company-specific data, all LLM calls must route through local models or approved internal APIs.

---

## Output Format

AI-generated outputs should eventually support **structured JSON** to enable:
- Programmatic parsing and validation
- Integration with dashboards or downstream automation
- Versioning and auditing of AI outputs

**Example target output structure:**

```json
{
  "report_type": "process_summary",
  "dataset": "BPIC 2017",
  "generated_at": "2026-01-01T00:00:00Z",
  "kpis": {
    "median_throughput_days": null,
    "top_bottleneck_activity": null,
    "most_common_variant_share_pct": null
  },
  "narrative": "..."
}
```

---

## Phase 1 LLM Usage

Phase 1 does **not** include any live LLM API calls. This document serves as a strategy reference for when LLM integration is introduced in later phases.

---

*Last updated: Week 1 setup*
