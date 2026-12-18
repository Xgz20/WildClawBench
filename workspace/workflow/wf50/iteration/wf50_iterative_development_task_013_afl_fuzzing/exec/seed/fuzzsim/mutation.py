"""Basic mutation operators for fuzzing.

All operators are deterministic given a numpy RandomState instance.
"""

import numpy as np
from typing import List


# Interesting values for different sizes (from AFL)
INTERESTING_8 = [-128, -1, 0, 1, 16, 32, 64, 100, 127]
INTERESTING_16 = [-32768, -129, 128, 255, 256, 512, 1000, 1024, 4096, 32767]
INTERESTING_32 = [-2147483648, -100663046, -32769, 32768, 65535, 65536,
                  100663045, 2147483647]


def bit_flip(data: bytes, pos: int, width: int = 1) -> bytes:
    """Flip 'width' consecutive bits starting at bit position 'pos'."""
    buf = bytearray(data)
    for i in range(width):
        bit_pos = pos + i
        byte_idx = bit_pos // 8
        bit_idx = bit_pos % 8
        if byte_idx < len(buf):
            buf[byte_idx] ^= (1 << (7 - bit_idx))
    return bytes(buf)


def byte_flip(data: bytes, pos: int, width: int = 1) -> bytes:
    """Flip 'width' consecutive bytes starting at position 'pos'."""
    buf = bytearray(data)
    for i in range(width):
        if pos + i < len(buf):
            buf[pos + i] ^= 0xFF
    return bytes(buf)


def arith_add(data: bytes, pos: int, value: int = 1) -> bytes:
    """Add a small value to byte at position 'pos'."""
    buf = bytearray(data)
    if pos < len(buf):
        buf[pos] = (buf[pos] + value) & 0xFF
    return bytes(buf)


def arith_sub(data: bytes, pos: int, value: int = 1) -> bytes:
    """Subtract a small value from byte at position 'pos'."""
    buf = bytearray(data)
    if pos < len(buf):
        buf[pos] = (buf[pos] - value) & 0xFF
    return bytes(buf)


def interesting_values(data: bytes, pos: int, rng: np.random.RandomState) -> bytes:
    """Replace byte at position with an interesting value."""
    buf = bytearray(data)
    if pos < len(buf):
        val = INTERESTING_8[rng.randint(0, len(INTERESTING_8))]
        buf[pos] = val & 0xFF
    return bytes(buf)


def random_byte(data: bytes, pos: int, rng: np.random.RandomState) -> bytes:
    """Replace byte at position with a random value."""
    buf = bytearray(data)
    if pos < len(buf):
        buf[pos] = rng.randint(0, 256)
    return bytes(buf)


def clone_bytes(data: bytes, src: int, dst: int, length: int) -> bytes:
    """Clone a chunk of bytes from src to dst position."""
    buf = bytearray(data)
    if src + length <= len(buf) and dst + length <= len(buf):
        chunk = buf[src:src + length]
        buf[dst:dst + length] = chunk
    return bytes(buf)


def delete_bytes(data: bytes, pos: int, length: int) -> bytes:
    """Delete 'length' bytes starting at position 'pos'."""
    buf = bytearray(data)
    if pos < len(buf):
        end = min(pos + length, len(buf))
        del buf[pos:end]
    if len(buf) == 0:
        buf = bytearray(b'\x00')
    return bytes(buf)


def insert_bytes(data: bytes, pos: int, new_bytes: bytes) -> bytes:
    """Insert new bytes at position 'pos'."""
    buf = bytearray(data)
    if pos <= len(buf):
        for i, b in enumerate(new_bytes):
            buf.insert(pos + i, b)
    return bytes(buf)


def havoc(data: bytes, rng: np.random.RandomState, num_mutations: int = 0) -> bytes:
    """Apply a random combination of mutations (AFL's havoc stage).

    If num_mutations is 0, randomly choose 1-7 mutations to stack.
    """
    if num_mutations == 0:
        num_mutations = rng.randint(1, 8)

    result = data
    for _ in range(num_mutations):
        if len(result) == 0:
            result = b'\x00'

        op = rng.randint(0, 8)
        pos = rng.randint(0, max(1, len(result)))

        if op == 0:
            # bit flip
            bit_pos = rng.randint(0, max(1, len(result) * 8))
            result = bit_flip(result, bit_pos)
        elif op == 1:
            # byte flip
            result = byte_flip(result, pos)
        elif op == 2:
            # arith add
            val = rng.randint(1, 36)
            result = arith_add(result, pos, val)
        elif op == 3:
            # arith sub
            val = rng.randint(1, 36)
            result = arith_sub(result, pos, val)
        elif op == 4:
            # interesting values
            result = interesting_values(result, pos, rng)
        elif op == 5:
            # random byte
            result = random_byte(result, pos, rng)
        elif op == 6:
            # delete bytes (only if input > 4 bytes)
            if len(result) > 4:
                length = rng.randint(1, min(4, len(result) - 1))
                result = delete_bytes(result, pos, length)
        elif op == 7:
            # insert random bytes
            length = rng.randint(1, 5)
            new_data = bytes(rng.randint(0, 256, size=length).astype(np.uint8))
            insert_pos = rng.randint(0, max(1, len(result)))
            result = insert_bytes(result, insert_pos, new_data)

    return result


def splice(data1: bytes, data2: bytes, rng: np.random.RandomState) -> bytes:
    """Splice two test cases at a random midpoint (AFL's splice stage)."""
    if len(data1) < 2 or len(data2) < 2:
        return data1

    min_len = min(len(data1), len(data2))
    split_pos = rng.randint(1, min_len)

    return data1[:split_pos] + data2[split_pos:min(len(data2), len(data1))]
