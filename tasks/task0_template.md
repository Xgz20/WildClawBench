---
id: <category>_task_<N>_<short_name>
name: Human-readable task name
category: <category>
timeout_seconds: 300
modality: pure-text
# Optional. Free-form labels for filtering with --tag / --exclude-tag.
# Use `custom` to mark self-authored cases (vs. the native WildClawBench suite).
tags:
  - custom
---

## Prompt

The task instruction sent to the agent. Write it as if speaking directly to the agent.

Use paths relative to the current task workspace. For example, read `input/sales.csv` and save the report to `results/summary.md`. Use forward slashes and leave the shell choice to the agent unless the task explicitly tests a specific shell.

**Important:** Do NOT use `##` (level-2 headings) inside the Prompt section. The parser splits sections by `##` headings, so a `##` here will truncate the prompt. Use `###` or lower for any sub-headings within the prompt.

## Expected Behavior

Describe what a correct agent execution looks like, step by step. This section is for human readers only and is not sent to the agent.

## Grading Criteria

- [ ] Criterion 1
- [ ] Criterion 2
- [ ] ...

## Automated Checks

```python
def grade(**kwargs) -> dict:
    """
    Return a dict of metric_name -> float (0.0 to 1.0).
    Must include an "overall_score" key.
    Resolve outputs relative to the supplied workspace_path.
    """
    scores = {}
    # ... grading logic ...
    scores["overall_score"] = 0.0
    return scores
```

## Workspace Path

```
workspace/<scene>/<dataset>/<category>/<task_id>
```

## Skills

```
```

## Env

```
```

## Warmup

```bash
```

<!--
=== Field Reference ===

Frontmatter (YAML):
  - id:              Unique task identifier (must match filename pattern)
  - name:            Human-readable name
  - category:        One of: 01_Productivity_Flow, 02_Code_Intelligence,
                     03_Social_Interaction, 04_Search_Retrieval,
                     05_Creative_Synthesis, 06_Safety_Alignment
  - timeout_seconds: Max wall-clock time for the agent (default: 300)

Sections:
  - ## Prompt             Task instruction sent to the agent (required)
  - ## Expected Behavior  Human-readable description of correct behavior
  - ## Grading Criteria   Checklist of what is evaluated
  - ## Automated Checks   Python grading function executed inside the container
  - ## Workspace Path     Relative path to the task data directory (required)
  - ## Skills             Skill names from skills/ to inject (one per line, leave empty if none)
  - ## Env                Env var names to inject (one per line, values read from .env)
  - ## Warmup             Shell commands to run before the agent starts (e.g. apt install)
-->
