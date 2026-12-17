#!/usr/bin/env python3
"""
Patch alpha, Gamma, epsilon_AB in a copy of in.equil.txt.

Convention reminder: alpha here is the corpus storage convention (paper α × 100).
The template's `epsilon_AA equal "1.00 + v_alpha/100"` divides it back, so passing
alpha=-0.5 in the input script reproduces physical α=−0.005.

Usage:
    edit_in_equil.py --in templates/in.equil.txt --out equil_0/in.equil.txt \
        --alpha -0.5 --Gamma 0.4 --epsilon-AB 0.5 --data data_pure_2.txt
"""
import argparse
import re
from pathlib import Path


def patch(text, key, value):
    pattern = rf"(variable\s+{re.escape(key)}\s+equal\s+)([+-]?\d+(?:\.\d+)?)"
    new_text, n = re.subn(pattern, lambda m: f"{m.group(1)}{value}", text, count=1)
    if n == 0:
        raise ValueError(f"could not find `variable {key} equal ...` line")
    return new_text


def patch_data_file(text, data_file):
    pattern = r'("read_data\s+)([^"]+)(")'
    new_text, n = re.subn(pattern, lambda m: f"{m.group(1)}{data_file}{m.group(3)}", text, count=1)
    if n == 0:
        raise ValueError("could not find read_data line in template")
    return new_text


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--in", dest="src", required=True, type=Path)
    p.add_argument("--out", dest="dst", required=True, type=Path)
    p.add_argument("--alpha", type=float, help="corpus-convention alpha (= paper α × 100)")
    p.add_argument("--Gamma", type=float)
    p.add_argument("--epsilon-AB", dest="eps_AB", type=float)
    p.add_argument("--data", help="filename for read_data (e.g. data_pure_2.txt)")
    args = p.parse_args()

    text = args.src.read_text()
    if args.alpha is not None:
        text = patch(text, "alpha", args.alpha)
    if args.Gamma is not None:
        text = patch(text, "Gamma", args.Gamma)
    if args.eps_AB is not None:
        text = patch(text, "epsilon_AB", args.eps_AB)
    if args.data is not None:
        text = patch_data_file(text, args.data)

    args.dst.parent.mkdir(parents=True, exist_ok=True)
    args.dst.write_text(text)
    print(f"wrote {args.dst}")


if __name__ == "__main__":
    main()
