# gem5 Architecture Simulation Framework

A minimal Python-based simulation framework that captures key concepts from gem5 architecture research papers.

## Structure

- `sim_engine.py` - Event-driven simulation engine (EventQueue, Event, SimObject, Port, Stats)
- `workloads.py` - Deterministic test workloads (instruction traces, DMA descriptors, LLVM IR)
- `run.sh` - Experiment runner (populated by each paper's implementation)

## Usage

```bash
bash run.sh
```

Output format: `EXPERIMENT_NAME: VALUE` (one per line, numeric values)
