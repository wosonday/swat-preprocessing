"""SWAT+ usersoil layout and table formatting."""

from __future__ import annotations

import pandas as pd

from ..qa import QACheck

__all__ = ["USERSOIL_COLUMNS", "format_usersoil"]

# SWAT+ usersoil layout (152 columns), identical to the SWAT+ Editor example usersoil.csv.
_LAYER_FIELDS = ("SOL_Z", "SOL_BD", "SOL_AWC", "SOL_K", "SOL_CBN", "CLAY", "SILT", "SAND",
                 "ROCK", "SOL_ALB", "USLE_K", "SOL_EC")
USERSOIL_COLUMNS: list[str] = (
    ["OBJECTID", "MUID", "SEQN", "SNAM", "S5ID", "CMPPCT", "NLAYERS", "HYDGRP", "SOL_ZMX",
     "ANION_EXCL", "SOL_CRK", "TEXTURE"]
    + [f"{f}{i}" for i in range(1, 11) for f in _LAYER_FIELDS]
    + [f"SOL_CAL{i}" for i in range(1, 11)]
    + [f"SOL_PH{i}" for i in range(1, 11)]
)
_TEXT_COLS = {"SNAM", "HYDGRP", "TEXTURE"}
_INT_COLS = {"OBJECTID", "MUID", "SEQN", "S5ID", "NLAYERS"}
_DEFAULTS = {"ANION_EXCL": 0.5, "SOL_CRK": 0.5}  # SWAT defaults, as in the SWAT+ example


def _build_usersoil_frame(df: pd.DataFrame, key_col: str):
    lower = {str(c).strip().lower(): c for c in df.columns}
    cols: dict[str, pd.Series | float | str] = {}
    defaulted: list[str] = []
    for col in USERSOIL_COLUMNS:
        src = lower.get(col.lower())
        if src is None:
            defaulted.append(col)
            if col == "SNAM":
                cols[col] = df[key_col].astype(str)
            else:
                cols[col] = "" if col in _TEXT_COLS else _DEFAULTS.get(col, 0)
        elif col in _TEXT_COLS:
            cols[col] = df[src].fillna("").astype(str).str.strip()
        else:
            cols[col] = pd.to_numeric(df[src], errors="coerce").fillna(0)
        if col in _INT_COLS:
            cols[col] = cols[col].astype(int) if isinstance(cols[col], pd.Series) else int(cols[col])
    out = pd.DataFrame(cols, index=df.index)
    blank = out["SNAM"].eq("")
    out.loc[blank, "SNAM"] = df.loc[blank, key_col].astype(str)
    return out, defaulted


def _deduplicate_usersoil_rows(out: pd.DataFrame):
    # Same data repeated (e.g. one HWSD component listed twice) -> keep a single row.
    content = [c for c in out.columns if c != "OBJECTID"]
    gid = out.groupby(content, sort=False).ngroup()
    first = ~gid.duplicated()
    merged = int((~first).sum())
    uniq = out[first].copy()
    # QSWAT+/SWAT+ key on SNAM, so conflicting data needs distinct names.
    k = uniq.groupby("SNAM").cumcount()
    renamed = int((k > 0).sum())
    uniq.loc[k > 0, "SNAM"] = uniq.loc[k > 0, "SNAM"] + "_" + (k[k > 0] + 1).astype(str)
    snam = gid.map(dict(zip(gid[first], uniq["SNAM"], strict=False)))
    if not uniq["OBJECTID"].is_unique or (uniq["OBJECTID"] == 0).all():
        uniq["OBJECTID"] = range(1, len(uniq) + 1)
    return uniq.reset_index(drop=True), snam, merged, renamed


def _append_usersoil_qa(df, key_col, qa, uniq, defaulted, merged, renamed):
    dropped = [str(c) for c in df.columns if str(c).strip().lower() not in
               {c.lower() for c in USERSOIL_COLUMNS}]
    msg = f"usersoil.csv: {len(uniq)} soil(s) x {len(USERSOIL_COLUMNS)} columns (SWAT+ layout)"
    if dropped:
        msg += f"; columns outside the layout not written: {', '.join(dropped[:8])}" \
               + (" ..." if len(dropped) > 8 else "")
    qa.append(QACheck(name="usersoil_formatted", status="pass", message=msg,
                      context={"rows": len(uniq), "dropped": dropped, "defaulted": defaulted}))
    if "SNAM" in defaulted:
        qa.append(QACheck(
            name="usersoil_snam_generated", status="warn",
            message=f"the soil table has no SNAM column; SNAM was set to the value of "
                    f"'{key_col}' (soil_vlookup.csv uses the same names)"))
    if merged:
        qa.append(QACheck(
            name="usersoil_duplicates_merged", status="pass",
            message=f"{merged} row(s) with identical data and SNAM merged into one in usersoil.csv",
            context={"count": merged}))
    if renamed:
        qa.append(QACheck(
            name="usersoil_snam_renamed", status="warn",
            message=f"{renamed} row(s) share a SNAM with different data; renamed with a suffix "
                    "(Name_2, Name_3, ...) so SNAM is unique",
            context={"count": renamed}))


def format_usersoil(
    table: pd.DataFrame, key_col: str, qa: list[QACheck]
) -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    """Return the SWAT+ layout table, input raster codes and matching final SNAMs.

    The 152-column table has one row per distinct soil, unique SNAMs and no
    key column. Input-row names keep soil_vlookup.csv aligned with usersoil.csv.
    """
    df = table.copy()
    ids = pd.to_numeric(df[key_col], errors="coerce")
    out, defaulted = _build_usersoil_frame(df, key_col)
    uniq, snam, merged, renamed = _deduplicate_usersoil_rows(out)
    _append_usersoil_qa(df, key_col, qa, uniq, defaulted, merged, renamed)
    return uniq, ids, snam
