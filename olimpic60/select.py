"""The selector that chose the 60 OLiMPiC samples in samples.txt.

Lifted verbatim from Sheetly's evaluation harness. It is deterministic: sort the
dataset's own sample ids, then take them round-robin, one system per score. With
n=60 that is exactly one full round, so every sample is the first system of its
score. Run it against the dataset's samples.test.txt to regenerate samples.txt.

    python3 select.py <path-to>/olimpic-1.0-scanned 60
"""
import sys
from pathlib import Path

DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")


def stratified_samples(split: str, n: int) -> list:
    """Deterministic round-robin over scores: one system per score per round."""
    ids = sorted((DATA / f"samples.{split}.txt").read_text().split())
    by_score: dict = {}
    for sample in ids:
        by_score.setdefault(sample.split("/")[1], []).append(sample)
    for systems in by_score.values():
        systems.sort()
    picked: list = []
    round_index = 0
    while len(picked) < n:
        added = False
        for score in sorted(by_score):
            systems = by_score[score]
            if round_index < len(systems):
                picked.append(systems[round_index])
                added = True
                if len(picked) >= n:
                    break
        if not added:
            break  # fewer than n samples exist
        round_index += 1
    return picked



if __name__ == "__main__":
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    for s in stratified_samples("test", n):
        print(s)
