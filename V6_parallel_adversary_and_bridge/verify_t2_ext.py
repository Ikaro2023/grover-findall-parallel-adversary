#!/usr/bin/env python3
"""Lean 4.35.0 5-checker verification driver for T2QuantumExt.FindAllRelCostBridge.

Strictly read-only with respect to <local_build_path> and
<local_build_path>
Every Lean/Rust checker invocation is single-threaded and mutex-wrapped via run_lean_locked.py.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

BASE_CAMPAIGN = Path(__file__).resolve().parent
T2_ROOT = BASE_CAMPAIGN / "T2_quantum_findall_lb"
LOCK_WRAPPER = BASE_CAMPAIGN / "run_lean_locked.py"

SCRATCH = Path(__file__).resolve().parent
QROOT = SCRATCH / "quantum_lean_breakthrough_20261125"
V4350_TC = QROOT / ".elan" / "toolchains" / "leanprover--lean4---v4.35.0"
V4350_BIN = V4350_TC / "bin"
QREPO = QROOT / "work_repo"
QBASELIB = QREPO / ".lake" / "build" / "lib" / "lean"
QPKGS = sorted((QREPO / ".lake" / "packages").glob("*/.lake/build/lib/lean"))
P1_LEAN = Path(__file__).resolve().parent

sys.path.insert(0, str(BASE_CAMPAIGN / "T1_audit_closure"))
from verify_p1_lean5_fixed import (  # noqa: E402
    PERMITTED_AXIOMS,
    parse_print_axioms,
    static_source_audit,
)

WORK_QUANTUM = Path(__file__).resolve().parent
MOD = "T2QuantumExt.FindAllRelCostBridge"
SRC = WORK_QUANTUM / "T2QuantumExt" / "FindAllRelCostBridge.lean"
OUT_OLEAN = WORK_QUANTUM / "T2QuantumExt" / "FindAllRelCostBridge.olean"
RECEIPT_DIR = WORK_QUANTUM / "receipts" / "FindAllRelCostBridge"
TARGETS = [
    "T2QuantumExt.FindAllRelCostBridge.program_eq_frozen",
    "T2QuantumExt.FindAllRelCostBridge.frozen_groverFindAll_fiber_asymptotic_rel_cost",
    "T2QuantumExt.FindAllRelCostBridge.frozen_groverFindAll_johnson_asymptotic_rel_cost",
    "T2QuantumExt.FindAllRelCostBridge.frozen_groverFindAll_cell_1024_512_fiber",
    "T2QuantumExt.FindAllRelCostBridge.frozen_groverFindAll_cell_1024_512_rel_cost_bridge",
    "T2QuantumExt.FindAllRelCostBridge.frozen_groverFindAll_cell_1024_512_lower",
]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_locked(cmd: list[str], cwd: Path, env: dict, out_path: Path, err_path: Path, timeout: int = 3600) -> tuple[int, float]:
    full_cmd = [sys.executable, "-B", str(LOCK_WRAPPER), *cmd]
    env2 = dict(env)
    env2["LEAN_NUM_THREADS"] = "1"
    env2["RAYON_NUM_THREADS"] = "1"
    env2["OMP_NUM_THREADS"] = "1"
    env2["PYTHONDONTWRITEBYTECODE"] = "1"
    t0 = time.monotonic()
    with out_path.open("wb") as so, err_path.open("wb") as se:
        proc = subprocess.run(full_cmd, cwd=str(cwd), env=env2, stdout=so, stderr=se, timeout=timeout)
    return proc.returncode, round(time.monotonic() - t0, 3)


def has_warnings_or_errors(out_txt: str, err_txt: str) -> list[str]:
    issues = []
    for line in (out_txt + "\n" + err_txt).splitlines():
        if re.search(r":\d+:\d+:\s*(warning|error):", line):
            issues.append(line.strip())
    return issues


def main() -> int:
    RECEIPT_DIR.mkdir(parents=True, exist_ok=True)

    lean_paths = [
        WORK_QUANTUM,
        T2_ROOT,
        P1_LEAN,
        QBASELIB,
        *QPKGS,
        QREPO,
        V4350_TC / "lib" / "lean",
    ]
    env = dict(os.environ)
    env["ELAN_HOME"] = str(QROOT / ".elan")
    env["LEAN_SYSROOT"] = str(V4350_TC)
    env["LEAN_PATH"] = os.pathsep.join(str(p) for p in lean_paths if p.exists())
    env["PATH"] = str(V4350_BIN) + os.pathsep + env.get("PATH", "")

    audit = static_source_audit(SRC)
    print(f"Static audit clean={audit['clean']}, lines={audit['source_lines']}, sha256={audit['source_sha256']}", flush=True)

    # Step 1: Fresh lean.exe -j 1
    lo, le = RECEIPT_DIR / "lean.out", RECEIPT_DIR / "lean.err"
    rc1, sec1 = run_locked(
        [str(V4350_BIN / "lean.exe"), "-j", "1", f"--root={WORK_QUANTUM}", "-o", str(OUT_OLEAN), str(SRC)],
        WORK_QUANTUM,
        env,
        lo,
        le,
    )
    out1 = lo.read_text(encoding="utf-8", errors="replace")
    err1 = le.read_text(encoding="utf-8", errors="replace")
    diags = has_warnings_or_errors(out1, err1)
    ax = parse_print_axioms(out1, expected_targets=TARGETS)
    print(f"1/5 lean: exit={rc1} ({sec1}s) diags={len(diags)} axioms={ax['parsed_count']}/{ax['expected_count']} clean={ax['clean']}", flush=True)
    if diags:
        print("  DIAGS:", "\n  ".join(diags), flush=True)
    if rc1 != 0:
        print(out1, flush=True)
        print(err1, flush=True)
        return 1

    # Step 2: leanchecker.exe
    lco, lce = RECEIPT_DIR / "leanchecker.out", RECEIPT_DIR / "leanchecker.err"
    rc2, sec2 = run_locked([str(V4350_BIN / "leanchecker.exe"), MOD], WORK_QUANTUM, env, lco, lce)
    print(f"2/5 leanchecker: exit={rc2} ({sec2}s)", flush=True)

    # Step 3: leanexport.exe (.ndjson)
    exp_path = RECEIPT_DIR / "FindAllRelCostBridge.ndjson"
    exp_err = RECEIPT_DIR / "leanexport.err"
    rc3, sec3 = run_locked([str(V4350_BIN / "leanexport.exe"), MOD, "--", *TARGETS], WORK_QUANTUM, env, exp_path, exp_err)
    exp_bytes = exp_path.stat().st_size if exp_path.exists() else 0
    exp_sha = sha256_file(exp_path) if (rc3 == 0 and exp_path.exists()) else None
    print(f"3/5 leanexport: exit={rc3} ({sec3}s) bytes={exp_bytes:,}", flush=True)

    cl_ok = cr_ok = nan_ok = False
    cl_rec = cr_rec = nan_rec = None
    if rc3 == 0 and exp_path.exists():
        # Step 4: con-leche --verified --jobs=1
        clo, cle = RECEIPT_DIR / "con_leche.out", RECEIPT_DIR / "con_leche.err"
        rc4, sec4 = run_locked([str(V4350_BIN / "con-leche.exe"), "--verified", "--jobs=1", str(exp_path)], RECEIPT_DIR, env, clo, cle)
        cl_t = clo.read_text(encoding="utf-8", errors="replace")
        m_cl = re.search(r"con-leche: accepted (\d+) declarations \(--verified\)", cl_t)
        cl_ok = rc4 == 0 and bool(m_cl)
        cl_rec = {"exit": rc4, "sec": sec4, "accepted": int(m_cl.group(1)) if m_cl else None, "stdout": cl_t[-800:], "stderr": cle.read_text(encoding="utf-8", errors="replace")[-800:]}
        print(f"4/5 con-leche --verified: exit={rc4} ({sec4}s) accepted={cl_rec['accepted']}", flush=True)

        # Step 5: con-ron --verified --jobs=1
        cro, cre = RECEIPT_DIR / "con_ron.out", RECEIPT_DIR / "con_ron.err"
        rc5, sec5 = run_locked([str(V4350_BIN / "con-ron.exe"), "--verified", "--jobs=1", str(exp_path)], RECEIPT_DIR, env, cro, cre)
        cr_t = cro.read_text(encoding="utf-8", errors="replace")
        m_cr = re.search(r"con-ron: accepted (\d+) declarations \(--verified\)", cr_t)
        cr_ok = rc5 == 0 and bool(m_cr)
        cr_rec = {"exit": rc5, "sec": sec5, "accepted": int(m_cr.group(1)) if m_cr else None, "stdout": cr_t[-800:], "stderr": cre.read_text(encoding="utf-8", errors="replace")[-800:]}
        print(f"5/5 con-ron --verified: exit={rc5} ({sec5}s) accepted={cr_rec['accepted']}", flush=True)

        # Step 6: nanoda_bin
        nan_cfg = RECEIPT_DIR / "nanoda_config.json"
        nan_cfg.write_text(
            json.dumps(
                {
                    "export_file_path": str(exp_path),
                    "use_stdin": False,
                    "permitted_axioms": PERMITTED_AXIOMS,
                    "unpermitted_axiom_hard_error": True,
                    "nat_extension": True,
                    "string_extension": True,
                    "pp_declars": TARGETS,
                    "pp_to_stdout": True,
                    "print_success_message": True,
                },
                indent=2,
            ) + "\n",
            encoding="utf-8",
        )
        no, ne = RECEIPT_DIR / "nanoda.out", RECEIPT_DIR / "nanoda.err"
        rc6, sec6 = run_locked([str(V4350_BIN / "nanoda_bin.exe"), str(nan_cfg)], RECEIPT_DIR, env, no, ne)
        nt = no.read_text(encoding="utf-8", errors="replace")
        m_nan = re.search(r"Checked (\d+) declarations with no(?: typechecker)? errors", nt)
        ax_seen = sorted({a.rstrip(".") for a in re.findall(r"^axiom ([^\s{:]+)", nt, re.MULTILINE)})
        unperm = [a for a in ax_seen if a not in PERMITTED_AXIOMS]
        nan_ok = rc6 == 0 and bool(m_nan) and len(unperm) == 0 and len(ax_seen) > 0
        nan_rec = {
            "exit": rc6,
            "sec": sec6,
            "checked": int(m_nan.group(1)) if m_nan else None,
            "axioms_printed": ax_seen,
            "unpermitted": unperm,
            "stderr": ne.read_text(encoding="utf-8", errors="replace")[-800:],
        }
        print(f"6/5 nanoda_bin: exit={rc6} ({sec6}s) checked={nan_rec['checked']} axioms={ax_seen} unperm={unperm}", flush=True)

        if cl_ok and cr_ok and nan_ok and exp_path.exists():
            exp_path.unlink()

    all_ok = bool(
        audit["clean"]
        and rc1 == 0
        and len(diags) == 0
        and ax["clean"]
        and ax["all_targets_accounted"]
        and rc2 == 0
        and rc3 == 0
        and cl_ok
        and cr_ok
        and nan_ok
    )
    receipt = {
        "schema": "t2_ext_5checker_v1",
        "module": MOD,
        "toolchain": "4.35.0",
        "closes_audit_finding": "T2-m1 (Claude Wave 3B)",
        "source_path": str(SRC),
        "source_sha256": audit["source_sha256"],
        "source_lines": audit["source_lines"],
        "exported_targets": TARGETS,
        "permitted_axioms": PERMITTED_AXIOMS,
        "static_audit": audit,
        "lean": {
            "exit": rc1,
            "sec": sec1,
            "warning_or_error_lines": diags,
            "axiom_audit": ax,
            "olean_sha256": sha256_file(OUT_OLEAN) if OUT_OLEAN.exists() else None,
            "olean_bytes": OUT_OLEAN.stat().st_size if OUT_OLEAN.exists() else 0,
            "stderr": err1[-1500:],
        },
        "leanchecker": {
            "exit": rc2,
            "sec": sec2,
            "stdout": lco.read_text(encoding="utf-8", errors="replace")[-800:],
            "stderr": lce.read_text(encoding="utf-8", errors="replace")[-800:],
        },
        "export": {
            "exit": rc3,
            "sec": sec3,
            "bytes": exp_bytes,
            "sha256": exp_sha,
            "stderr": exp_err.read_text(encoding="utf-8", errors="replace")[-800:],
        },
        "con_leche_verified": cl_rec,
        "con_ron_verified": cr_rec,
        "nanoda_bin": nan_rec,
        "all_five_passed": all_ok,
        "utc_end": datetime.now(timezone.utc).isoformat(),
    }
    out_json = WORK_QUANTUM / "receipts" / "T2QuantumExt_FindAllRelCostBridge_5CHECK.json"
    out_json.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(f"==> ALL_FIVE_PASSED={all_ok} (receipt: {out_json})", flush=True)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
