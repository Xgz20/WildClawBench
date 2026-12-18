"""Deterministic test workloads for gem5 simulation framework.

Provides instruction traces and memory access patterns for benchmarking:
- hello_trace: Simple program (~50 instructions)
- matrix_multiply_trace: 4x4 matrix multiply (~200 instructions)
- dma_workload: DMA transfer descriptors
- gemm_ir_blocks: Simplified LLVM IR basic blocks for GEMM
"""

import random


def _make_hello_trace():
    """Generate a simple 'hello world' style instruction trace.

    Mix of arithmetic, memory, and branch operations representing
    a simple program initialization and string output loop.
    """
    trace = []
    # Program setup: stack frame
    trace.append({"opcode": "add", "src": ["sp", "imm"], "dst": "fp", "addr": None, "taken": None})
    trace.append({"opcode": "store", "src": ["ra", "fp"], "dst": None, "addr": 0x7FFF00, "taken": None})
    trace.append({"opcode": "add", "src": ["r0", "imm"], "dst": "r1", "addr": None, "taken": None})

    # Load string address
    trace.append({"opcode": "load", "src": ["gp"], "dst": "r2", "addr": 0x100000, "taken": None})
    trace.append({"opcode": "add", "src": ["r2", "imm"], "dst": "r3", "addr": None, "taken": None})

    # String output loop (13 characters "Hello, World!")
    base_addr = 0x100010
    for i in range(13):
        # Load character
        trace.append({"opcode": "load", "src": ["r3"], "dst": "r4", "addr": base_addr + i, "taken": None})
        # Store to output device
        trace.append({"opcode": "store", "src": ["r4", "r5"], "dst": None, "addr": 0xFF0000, "taken": None})
        # Increment pointer and check
        trace.append({"opcode": "add", "src": ["r3", "imm"], "dst": "r3", "addr": None, "taken": None})
        # Branch back (taken for all but last iteration)
        taken = (i < 12)
        trace.append({"opcode": "branch", "src": ["r3", "r6"], "dst": None, "addr": None, "taken": taken})

    # Cleanup and return
    trace.append({"opcode": "load", "src": ["fp"], "dst": "ra", "addr": 0x7FFF00, "taken": None})
    trace.append({"opcode": "add", "src": ["fp", "imm"], "dst": "sp", "addr": None, "taken": None})
    trace.append({"opcode": "branch", "src": ["ra"], "dst": None, "addr": None, "taken": True})

    return trace


def _make_matrix_multiply_trace():
    """Generate a 4x4 matrix multiply instruction trace.

    C[i][j] += A[i][k] * B[k][j] for 4x4 matrices.
    Uses deterministic memory addresses.
    """
    trace = []
    N = 4
    # Base addresses
    A_BASE = 0x200000
    B_BASE = 0x200100
    C_BASE = 0x200200

    # Prologue
    trace.append({"opcode": "add", "src": ["sp", "imm"], "dst": "fp", "addr": None, "taken": None})
    trace.append({"opcode": "store", "src": ["ra", "fp"], "dst": None, "addr": 0x7FFF00, "taken": None})

    # Triple nested loop
    for i in range(N):
        for j in range(N):
            # Load C[i][j] = 0 (initial)
            c_addr = C_BASE + (i * N + j) * 4
            trace.append({"opcode": "load", "src": ["r0"], "dst": "r10", "addr": c_addr, "taken": None})

            for k in range(N):
                # Load A[i][k]
                a_addr = A_BASE + (i * N + k) * 4
                trace.append({"opcode": "load", "src": ["r1"], "dst": "r11", "addr": a_addr, "taken": None})
                # Load B[k][j]
                b_addr = B_BASE + (k * N + j) * 4
                trace.append({"opcode": "load", "src": ["r2"], "dst": "r12", "addr": b_addr, "taken": None})
                # Multiply
                trace.append({"opcode": "mul", "src": ["r11", "r12"], "dst": "r13", "addr": None, "taken": None})
                # Accumulate
                trace.append({"opcode": "add", "src": ["r10", "r13"], "dst": "r10", "addr": None, "taken": None})
                # Inner loop branch (taken except last k)
                taken = (k < N - 1)
                trace.append({"opcode": "branch", "src": ["r7", "r8"], "dst": None, "addr": None, "taken": taken})

            # Store C[i][j]
            trace.append({"opcode": "store", "src": ["r10", "r3"], "dst": None, "addr": c_addr, "taken": None})
            # j-loop branch
            taken = (j < N - 1)
            trace.append({"opcode": "branch", "src": ["r7", "r8"], "dst": None, "addr": None, "taken": taken})

        # i-loop branch
        taken = (i < N - 1)
        trace.append({"opcode": "branch", "src": ["r7", "r8"], "dst": None, "addr": None, "taken": taken})

    # Epilogue
    trace.append({"opcode": "load", "src": ["fp"], "dst": "ra", "addr": 0x7FFF00, "taken": None})
    trace.append({"opcode": "branch", "src": ["ra"], "dst": None, "addr": None, "taken": True})

    return trace


def _make_dma_workload():
    """Generate DMA transfer descriptors for accelerator benchmarking.

    Represents a stencil2d-like kernel:
    - Input: 8x8 matrix (256 bytes)
    - Filter: 3x3 (36 bytes)
    - Output: 6x6 matrix (144 bytes)
    """
    workload = {
        "name": "stencil2d",
        "input_addr": 0x300000,
        "input_size": 256,       # 8x8 * 4 bytes
        "filter_addr": 0x300100,
        "filter_size": 36,       # 3x3 * 4 bytes
        "output_addr": 0x300200,
        "output_size": 144,      # 6x6 * 4 bytes
        "compute_ops": 324,      # 6*6*3*3 = 324 multiply-accumulate operations
        "input_rows": 8,
        "input_cols": 8,
        "filter_rows": 3,
        "filter_cols": 3,
        "output_rows": 6,
        "output_cols": 6,
    }
    return workload


def _make_gemm_ir_blocks():
    """Generate simplified LLVM IR basic blocks for GEMM.

    Represents a 4x4 matrix multiply in SSA form:
    - BB0: entry (loop setup)
    - BB1: outer loop header (i)
    - BB2: middle loop header (j)
    - BB3: inner loop body (k - the compute kernel)
    - BB4: inner loop exit (store result)
    - BB5: exit

    Each instruction: {op, dst, srcs, type}
    Types: alu, mul, mem_load, mem_store, branch, phi
    """
    blocks = []

    # BB0: Entry
    bb0 = {
        "name": "entry",
        "instructions": [
            {"op": "add", "dst": "%base_a", "srcs": [], "type": "alu"},
            {"op": "add", "dst": "%base_b", "srcs": [], "type": "alu"},
            {"op": "add", "dst": "%base_c", "srcs": [], "type": "alu"},
            {"op": "add", "dst": "%n", "srcs": [], "type": "alu"},
            {"op": "br", "dst": None, "srcs": [], "type": "branch"},
        ],
        "successors": ["outer_header"],
    }
    blocks.append(bb0)

    # BB1: Outer loop header (i loop)
    bb1 = {
        "name": "outer_header",
        "instructions": [
            {"op": "phi", "dst": "%i", "srcs": ["%entry_zero", "%i_next"], "type": "phi"},
            {"op": "mul", "dst": "%i_offset", "srcs": ["%i", "%n"], "type": "mul"},
            {"op": "icmp", "dst": "%i_done", "srcs": ["%i", "%n"], "type": "alu"},
            {"op": "br", "dst": None, "srcs": ["%i_done"], "type": "branch"},
        ],
        "successors": ["middle_header", "exit"],
    }
    blocks.append(bb1)

    # BB2: Middle loop header (j loop)
    bb2 = {
        "name": "middle_header",
        "instructions": [
            {"op": "phi", "dst": "%j", "srcs": ["%outer_zero", "%j_next"], "type": "phi"},
            {"op": "add", "dst": "%c_idx", "srcs": ["%i_offset", "%j"], "type": "alu"},
            {"op": "add", "dst": "%acc_init", "srcs": [], "type": "alu"},
            {"op": "icmp", "dst": "%j_done", "srcs": ["%j", "%n"], "type": "alu"},
            {"op": "br", "dst": None, "srcs": ["%j_done"], "type": "branch"},
        ],
        "successors": ["inner_body", "outer_latch"],
    }
    blocks.append(bb2)

    # BB3: Inner loop body (k loop - compute kernel)
    bb3 = {
        "name": "inner_body",
        "instructions": [
            {"op": "phi", "dst": "%k", "srcs": ["%middle_zero", "%k_next"], "type": "phi"},
            {"op": "phi", "dst": "%acc", "srcs": ["%acc_init", "%acc_next"], "type": "phi"},
            {"op": "add", "dst": "%a_idx", "srcs": ["%i_offset", "%k"], "type": "alu"},
            {"op": "load", "dst": "%a_val", "srcs": ["%a_idx"], "type": "mem_load"},
            {"op": "mul", "dst": "%b_row_off", "srcs": ["%k", "%n"], "type": "mul"},
            {"op": "add", "dst": "%b_idx", "srcs": ["%b_row_off", "%j"], "type": "alu"},
            {"op": "load", "dst": "%b_val", "srcs": ["%b_idx"], "type": "mem_load"},
            {"op": "mul", "dst": "%prod", "srcs": ["%a_val", "%b_val"], "type": "mul"},
            {"op": "add", "dst": "%acc_next", "srcs": ["%acc", "%prod"], "type": "alu"},
            {"op": "add", "dst": "%k_next", "srcs": ["%k"], "type": "alu"},
            {"op": "icmp", "dst": "%k_done", "srcs": ["%k_next", "%n"], "type": "alu"},
            {"op": "br", "dst": None, "srcs": ["%k_done"], "type": "branch"},
        ],
        "successors": ["inner_exit", "inner_body"],
    }
    blocks.append(bb3)

    # BB4: Inner loop exit (store and loop back)
    bb4 = {
        "name": "inner_exit",
        "instructions": [
            {"op": "store", "dst": None, "srcs": ["%acc_next", "%c_idx"], "type": "mem_store"},
            {"op": "add", "dst": "%j_next", "srcs": ["%j"], "type": "alu"},
            {"op": "br", "dst": None, "srcs": [], "type": "branch"},
        ],
        "successors": ["middle_header"],
    }
    blocks.append(bb4)

    # BB5: Outer loop latch
    bb5 = {
        "name": "outer_latch",
        "instructions": [
            {"op": "add", "dst": "%i_next", "srcs": ["%i"], "type": "alu"},
            {"op": "br", "dst": None, "srcs": [], "type": "branch"},
        ],
        "successors": ["outer_header"],
    }
    blocks.append(bb5)

    # BB6: Exit
    bb6 = {
        "name": "exit",
        "instructions": [
            {"op": "ret", "dst": None, "srcs": [], "type": "branch"},
        ],
        "successors": [],
    }
    blocks.append(bb6)

    return blocks


# Pre-built workloads (deterministic)
hello_trace = _make_hello_trace()
matrix_multiply_trace = _make_matrix_multiply_trace()
dma_workload = _make_dma_workload()
gemm_ir_blocks = _make_gemm_ir_blocks()


if __name__ == "__main__":
    print(f"hello_trace: {len(hello_trace)} instructions")
    print(f"matrix_multiply_trace: {len(matrix_multiply_trace)} instructions")
    print(f"dma_workload: {dma_workload['name']} ({dma_workload['compute_ops']} ops)")
    print(f"gemm_ir_blocks: {len(gemm_ir_blocks)} basic blocks")

    # Verify determinism
    t1 = _make_hello_trace()
    t2 = _make_hello_trace()
    assert t1 == t2, "Traces must be deterministic"

    m1 = _make_matrix_multiply_trace()
    m2 = _make_matrix_multiply_trace()
    assert m1 == m2, "Traces must be deterministic"

    print("workloads self-test passed.")
