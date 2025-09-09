#!/usr/bin/env python3
import argparse, sys
from pathlib import Path
from typing import Dict, Optional, List
import pandas as pd, numpy as np

def parse_fill_arg(arg: str) -> Dict[str, Optional[str]]:
    # Example: 'missing=constant value=0 cols=a,b'
    parts = arg.strip().split()
    kv = {}
    for p in parts:
        if '=' not in p: raise ValueError(f"Invalid --fill token: {p}")
        k, v = p.split('=', 1); kv[k.strip()] = v.strip()
    if 'missing' not in kv: raise ValueError("Missing 'missing=' in --fill")
    strat = kv['missing'].lower()
    if strat not in {'mean','median','mode','constant'}:
        raise ValueError("missing must be mean|median|mode|constant")
    cols = [c.strip() for c in kv.get('cols','').split(',')] if 'cols' in kv else None
    return {'strategy': strat, 'value': kv.get('value'), 'cols': cols}

def apply_fill(df: pd.DataFrame, spec: Dict[str, Optional[str]]) -> pd.DataFrame:
    strat, cols = spec['strategy'], spec['cols']
    targets = cols if cols else df.columns.tolist()
    targets = [c for c in targets if c in df.columns]
    if strat in {'mean','median'}:
        nums = [c for c in targets if np.issubdtype(df[c].dtype, np.number)]
        for c in nums:
            df[c] = df[c].fillna(getattr(df[c], strat)())
    elif strat == 'mode':
        for c in targets:
            m = df[c].mode(dropna=True)
            if not m.empty: df[c] = df[c].fillna(m.iloc[0])
    else:  # constant
        if spec['value'] is None: raise ValueError("constant fill requires value=<...>")
        val = spec['value']
        for c in targets:
            if np.issubdtype(df[c].dtype, np.number):
                try: df[c] = df[c].fillna(float(val))
                except: df[c] = df[c].fillna(np.nan)
            else:
                df[c] = df[c].fillna(val)
    return df

def drop_by_row_missing(df: pd.DataFrame, thresh: float) -> pd.DataFrame:
    if not (0.0 <= thresh <= 1.0): raise ValueError("--row-miss-thresh must be in [0,1]")
    return df.loc[df.isna().mean(axis=1) <= thresh].copy()

def normalize(df: pd.DataFrame, cols: List[str], mode: str) -> pd.DataFrame:
    for c in cols:
        if c not in df.columns or not np.issubdtype(df[c].dtype, np.number):
            print(f"[warn] skip normalize '{c}'", file=sys.stderr); continue
        if mode == 'minmax':
            mn, mx = df[c].min(), df[c].max()
            if pd.isna(mn) or pd.isna(mx) or mn == mx: 
                print(f"[warn] '{c}' constant/NaN; skip", file=sys.stderr); continue
            df[c] = (df[c]-mn)/(mx-mn)
        else:
            mu, sd = df[c].mean(), df[c].std(ddof=0)
            if pd.isna(mu) or pd.isna(sd) or sd == 0:
                print(f"[warn] '{c}' constant/NaN; skip", file=sys.stderr); continue
            df[c] = (df[c]-mu)/sd
    return df

def main(argv=None):
    ap = argparse.ArgumentParser(description="Clean CSV files via simple CLI.")
    ap.add_argument("input")
    ap.add_argument("-o","--output", help="Output CSV (default: cleaned_<input>.csv)")
    ap.add_argument("--drop-dupes", action="store_true")
    ap.add_argument("--fill", action="append", default=[], help="e.g. --fill 'missing=mean' OR --fill 'missing=constant value=0 cols=a,b' (repeatable)")
    ap.add_argument("--row-miss-thresh", type=float, default=None)
    ap.add_argument("--date-cols", type=str, default=None, help="Comma-separated date columns")
    ap.add_argument("--select", type=str, default=None, help="Comma-separated columns to keep (and order)")
    ap.add_argument("--normalize", type=str, default=None, help="Comma-separated numeric columns to normalize")
    ap.add_argument("--norm-type", type=str, default="minmax", choices=["minmax","zscore"])
    ap.add_argument("--sort", type=str, default=None, help="Comma-separated columns to sort by")
    args = ap.parse_args(argv)

    inp = Path(args.input)
    if not inp.exists():
        print(f"[error] file not found: {inp}", file=sys.stderr); return 2
    df = pd.read_csv(inp)

    # Parse dates
    if args.date_cols:
        for c in [x.strip() for x in args.date_cols.split(",")]:
            if c in df.columns: df[c] = pd.to_datetime(df[c], errors="coerce")

    if args.drop_dupes: df = df.drop_duplicates()
    if args.row_miss_thresh is not None: df = drop_by_row_missing(df, args.row_miss_thresh)

    # Fills (can repeat)
    for farg in args.fill:
        df = apply_fill(df, parse_fill_arg(farg))

    # Select / reorder
    if args.select:
        cols = [x.strip() for x in args.select.split(",")]
        keep = [c for c in cols if c in df.columns]
        df = df[keep]

    # Normalize
    if args.normalize:
        cols = [x.strip() for x in args.normalize.split(",")]
        df = normalize(df, cols, args.norm_type)

    # Sort
    if args.sort:
        cols = [x.strip() for x in args.sort.split(",")]
        ex = [c for c in cols if c in df.columns]
        if ex: df = df.sort_values(by=ex)

    out = args.output or f"cleaned_{inp.name}"
    df.to_csv(out, index=False)
    print(f"[ok] wrote {out} ({len(df)} rows)")

if __name__ == "__main__":
    raise SystemExit(main())
