#!/usr/bin/env python3
"""Definitive analytical + numerical study of the non-decomposed parallel m-slot
Belovs-Yolcu Johnson adversary for GroverFindAll on J(N, k) under Zalka's
synchronous m-slot marking oracle O_{S,m}.

Upgraded with exact zero-duality-gap primal-dual optimality certificates in both
float64 and 256-bit FLINT/Arb interval arithmetic (`flint.ctx.threads = 1`),
including the exact [58, 444] interval-bridge certificate at (m, k) = (1024, 512)
and signed-gap full-matrix vs (a, b)-block cross-verification.
"""
from __future__ import annotations

import itertools
import json
import math
from pathlib import Path

import flint
import numpy as np
from scipy.linalg import eigh, eigh_tridiagonal, eigvalsh
from scipy.special import ellipk

flint.ctx.threads = 1
flint.ctx.prec = 256


# ---------------------------------------------------------------------------
# 1. Exact full-space Johnson adversary on C(N, k)
# ---------------------------------------------------------------------------

def build_johnson_adversary(N: int, k: int, gaps: np.ndarray | None = None):
    """Construct exact trace-zero symmetric Johnson-scheme matrix Gamma on C(N, k)
    with consecutive eigenvalue gaps g_r - g_{r+1} = gaps[r] (0 <= r < k).
    Default gaps: Belovs-Yolcu 1-slot saturated gaps d_r = (N-2r)/(2*sqrt((k-r)(N-k-r))).
    """
    subsets = list(itertools.combinations(range(N), k))
    M = len(subsets)
    masks = np.array([sum(1 << x for x in S) for S in subsets], dtype=np.int64)
    inter = np.zeros((M, M), dtype=np.int8)
    for i in range(M):
        tmp = masks[i] & masks
        c = np.zeros(M, dtype=np.int8)
        while np.any(tmp):
            c += (tmp & 1).astype(np.int8)
            tmp >>= 1
        inter[i] = c

    K = np.where(inter == k, float(k), np.where(inter == k - 1, 1.0, 0.0))
    lam = np.array([(k - r) * (N - k - r + 1) for r in range(k + 1)], dtype=np.float64)

    if gaps is None:
        gaps = np.array(
            [(N - 2 * r) / (2.0 * math.sqrt((k - r) * (N - k - r))) for r in range(k)],
            dtype=np.float64,
        )

    dims = np.array(
        [math.comb(N, r) - (math.comb(N, r - 1) if r > 0 else 0) for r in range(k + 1)],
        dtype=np.float64,
    )
    offsets = np.concatenate([[0.0], np.cumsum(gaps)])
    g0 = float(np.dot(dims, offsets) / math.comb(N, k))
    g = g0 - offsets

    evals, evecs = eigh(K)
    idx = np.argmin(np.abs(evals[:, None] - lam[None, :]), axis=1)
    assert np.max(np.abs(evals - lam[idx])) < 1e-9
    Gamma = (evecs * g[idx]) @ evecs.T
    assert np.max(np.abs(np.diag(Gamma))) < 1e-10
    assert np.max(np.abs(Gamma.sum(axis=1) - g0)) < 1e-10
    return Gamma, g, g0, masks


def exact_mslot_norm(Gamma: np.ndarray, masks: np.ndarray, s: int) -> float:
    """Exact operator norm ||2 (Gamma o Delta_A)||_op = ||Gamma - Sigma_A Gamma Sigma_A||_op
    for |A| = s (by S_N symmetry, depends only on s = |A|).
    """
    A_mask = (1 << s) - 1
    tmp = masks & A_mask
    parity = np.zeros(len(masks), dtype=np.int8)
    while np.any(tmp):
        parity ^= (tmp & 1).astype(np.int8)
        tmp >>= 1
    sign = np.where(parity == 0, 1.0, -1.0)
    M_A = Gamma - (sign[:, None] * Gamma * sign[None, :])
    return float(np.max(np.abs(eigvalsh(M_A))))


# ---------------------------------------------------------------------------
# 2. Exact finite-N (a, b)-isotypic block decomposition under S_A x S_{A^c}
# ---------------------------------------------------------------------------

def finite_N_ab_block_norm(N: int, k: int, s: int, a: int, b: int, gaps: np.ndarray) -> float:
    """Exact finite-N norm of M_A = Gamma - Sigma_A Gamma Sigma_A restricted to
    the (a, b)-isotypic block of S_A x S_{A^c}.
    """
    j_min = max(a, k - (N - s - b))
    j_max = min(s - a, k - b)
    if j_max <= j_min:
        return 0.0
    L_ab = j_max - j_min
    js = np.arange(j_min, j_max + 1, dtype=np.float64)
    diag_K = (js - a) * (s - a - js + 1) + (k - js - b) * (N - s - (k - js) - b + 1)
    js_off = js[:-1]
    off_K = np.sqrt(
        (js_off + 1 - a) * (s - a - js_off) * (k - js_off - b) * (N - s - (k - js_off) - b + 1)
    )
    K_ab = np.diag(diag_K) + np.diag(off_K, 1) + np.diag(off_K, -1)

    r_vals = np.arange(a + b, a + b + L_ab + 1, dtype=np.int64)
    lam = np.array([(k - r) * (N - k - r + 1) for r in r_vals], dtype=np.float64)
    offsets = np.concatenate([[0.0], np.cumsum(gaps[a + b : a + b + L_ab])])
    g_rel = -offsets

    evals, evecs = eigh(K_ab)
    idx = np.argmin(np.abs(evals[:, None] - lam[None, :]), axis=1)
    assert np.max(np.abs(evals - lam[idx])) < 1e-6 * max(1.0, float(np.max(np.abs(lam))))
    Gamma_ab = (evecs * g_rel[idx]) @ evecs.T
    sign = np.array([1.0 if int(j) % 2 == 0 else -1.0 for j in js])
    M_ab = Gamma_ab - (sign[:, None] * Gamma_ab * sign[None, :])
    return float(np.max(np.abs(eigvalsh(M_ab))))


def finite_N_max_norm_all_blocks(N: int, k: int, s: int, gaps: np.ndarray) -> tuple[float, tuple[int, int]]:
    best = 0.0
    best_ab = (0, 0)
    for a in range(min(s // 2, k) + 1):
        for b in range(min(k - a, (N - s) // 2) + 1):
            val = finite_N_ab_block_norm(N, k, s, a, b, gaps)
            if val > best:
                best = val
                best_ab = (a, b)
    return best, best_ab


def tridiag_norm(off: np.ndarray) -> float:
    if len(off) == 0:
        return 0.0
    n = len(off) + 1
    d = np.zeros(n, dtype=np.float64)
    w = eigh_tridiagonal(d, off, eigvals_only=True, select="i", select_range=(n - 1, n - 1))
    return float(abs(w[0]))


def tridiag_norm_and_vec(off: np.ndarray) -> tuple[float, np.ndarray]:
    if len(off) == 0:
        return 0.0, np.array([1.0])
    n = len(off) + 1
    d = np.zeros(n, dtype=np.float64)
    w, V = eigh_tridiagonal(d, off, select="i", select_range=(n - 1, n - 1))
    v = V[:, 0]
    if v[0] < 0:
        v = -v
    return float(w[0]), v


# ---------------------------------------------------------------------------
# 3. Exact Zero-Duality-Gap Primal-Dual Certificate for ALL k <= m/2
#    (Both Odd k Exact Dimerization and Even k Exact [L, R] Interval Bridge)
# ---------------------------------------------------------------------------

def _test_even_interval_float(alpha: np.ndarray, L: int, R: int):
    """Test whether the even-indexed tight interval [L, R] (L, R even, 0 <= L <= R <= k)
    yields a strictly feasible primal-dual optimality certificate with exact zero gap.
    Uses log-domain scaling for q_i to prevent float64 underflow/overflow on long intervals!
    """
    k = len(alpha)
    assert L % 2 == 0 and R % 2 == 0 and 0 <= L <= R <= k
    # Compute log(q_i) for i in [L, R] with log_q[0] = 0:
    # q_{i+1} = (alpha_i / 2)^2 / q_i  =>  log_q[j+1] = 2*log(alpha[L+j]/2) - log_q[j]
    n_int = R - L + 1
    log_q = np.zeros(n_int, dtype=np.float64)
    log_half_a = np.log(alpha[L:R] / 2.0)
    for j in range(n_int - 1):
        log_q[j + 1] = 2.0 * log_half_a[j] - log_q[j]
    # Note: for even j, q_{L+j} scales with t; for odd j, q_{L+j} scales with 1/t.
    # Shift log_q on even indices by -c_even and odd by -c_odd using logsumexp for stability:
    ev_logs = log_q[0::2]
    od_logs = log_q[1::2]
    m_ev = float(np.max(ev_logs))
    m_od = float(np.max(od_logs))
    log_sum_ev = m_ev + math.log(float(np.sum(np.exp(ev_logs - m_ev))))
    log_sum_od = m_od + math.log(float(np.sum(np.exp(od_logs - m_od))))
    log_t = 0.5 * (log_sum_od - log_sum_ev)

    u = np.zeros(k + 1, dtype=np.float64)
    # Exterior left dimers: (0,1), (2,3), ..., (L-2, L-1)
    for j in range(0, L, 2):
        u[j] = alpha[j] / 2.0
        u[j + 1] = alpha[j] / 2.0
    # Interior interval [L, R]:
    for j in range(n_int):
        if j % 2 == 0:
            u[L + j] = math.exp(log_q[j] + log_t)
        else:
            u[L + j] = math.exp(log_q[j] - log_t)
    # Exterior right dimers: (R+1, R+2), ..., (k-1, k)
    for j in range(R + 1, k, 2):
        u[j] = alpha[j] / 2.0
        u[j + 1] = alpha[j] / 2.0

    # Check seam feasibility:
    seam_L = (4.0 * u[L - 1] * u[L] / (alpha[L - 1] ** 2)) if L > 0 else float("inf")
    seam_R = (4.0 * u[R] * u[R + 1] / (alpha[R] ** 2)) if R < k else float("inf")
    if seam_L < 1.0 - 1e-13 or seam_R < 1.0 - 1e-13:
        return None

    # Compute interior multipliers lambda_i = u_i - lambda_{i-1} for i = L..R-1 (lambda_{L-1} = 0):
    lam = np.zeros(R - L, dtype=np.float64)
    prev = 0.0
    for j in range(R - L):
        cur = u[L + j] - prev
        lam[j] = cur
        prev = cur
    min_lam = float(np.min(lam)) if len(lam) > 0 else 1.0
    if min_lam <= 0.0:
        return None
    # Verify final balance u_R - lambda_{R-1} == 0:
    bal_err = abs(u[R] - prev)
    if bal_err > 1e-10 * max(1.0, float(np.sum(u))):
        return None

    # Construct exact primal y:
    y = np.zeros(k, dtype=np.float64)
    y[0:L:2] = 1.0
    for j in range(R - L):
        y[L + j] = lam[j] / math.sqrt(u[L + j] * u[L + j + 1])
    y[R + 1 : k : 2] = 1.0

    # Verify T(y) * sqrt(u) == sqrt(u) directly!
    w = np.sqrt(u)
    Tw = np.zeros_like(w)
    Tw[:-1] += y * w[1:]
    Tw[1:] += y * w[:-1]
    eig_res = float(np.max(np.abs(Tw - w)))

    primal = float(np.dot(alpha, y))
    dual = float(np.sum(u))
    min_dual_ratio = float(np.min(4.0 * u[:-1] * u[1:] / (alpha * alpha)))
    return {
        "L": L,
        "R": R,
        "u": u,
        "y": y,
        "lam": lam,
        "min_lam": min_lam,
        "seam_L": seam_L,
        "seam_R": seam_R,
        "eig_res": eig_res,
        "bal_err": bal_err,
        "primal": primal,
        "dual": dual,
        "min_dual_ratio": min_dual_ratio,
    }


def solve_exact_interval_certificate(m: int, k: int) -> dict:
    """Compute the EXACT zero-duality-gap primal-dual optimum of
        max_{y >= 0, ||T(y)||_op <= 1} sum_{r=0}^{k-1} alpha_r y_r
    for ANY 1 <= k <= m/2 (both odd and even k!).

    - For odd k: pure alternating dimerization y_r = 1_{r even} (exact zero gap).
    - For even k: finds the unique tight interval [L, R] (L, R even) such that
      exterior dimers + balanced interior recursion satisfy ALL KKT conditions
      (min interior lambda > 0, seam ratios >= 1, T(y)sqrt(u) = sqrt(u),
      exact zero duality gap).
    """
    assert k <= m // 2 or k == 1
    r_arr = np.arange(k, dtype=np.float64)
    spin_w = np.sqrt((r_arr + 1.0) * (m - r_arr))
    alpha = 1.0 / (2.0 * np.sqrt(k - r_arr) * spin_w)
    H = float(np.sum(1.0 / np.sqrt(np.arange(1, k + 1))))
    r_T2 = 2.0 / (math.pi * math.sqrt(m))
    ellip_asymp = float(ellipk(k / m) / (2.0 * math.sqrt(m)))

    if k % 2 == 1:
        y = np.array([1.0 if r % 2 == 0 else 0.0 for r in range(k)], dtype=np.float64)
        u = np.zeros(k + 1, dtype=np.float64)
        for j in range((k + 1) // 2):
            u[2 * j] = alpha[2 * j] / 2.0
            u[2 * j + 1] = alpha[2 * j] / 2.0
        w = np.sqrt(u)
        Tw = np.zeros_like(w)
        Tw[:-1] += y * w[1:]
        Tw[1:] += y * w[:-1]
        primal = float(np.dot(alpha, y))
        dual = float(np.sum(u))
        return {
            "m": m,
            "k": k,
            "mode": "exact_odd_dimer",
            "interval": None,
            "primal_abs_coeff": primal,
            "dual_abs_coeff": dual,
            "duality_gap": abs(dual - primal),
            "eig_res": float(np.max(np.abs(Tw - w))),
            "dual_feasible_min_ratio": float(np.min(4.0 * u[:-1] * u[1:] / (alpha * alpha))),
            "t_norm": tridiag_norm(y),
            "r_opt": primal / ((math.pi / 4.0) * H / math.sqrt(m)),
            "r_T2": r_T2,
            "gain_vs_T2": (primal / ((math.pi / 4.0) * H / math.sqrt(m))) / r_T2,
            "elliptic_K_limit_abs_coeff": ellip_asymp,
            "y": y,
            "u": u,
            "c": y / spin_w,
        }

    # Even k: find exact optimal tight interval [L, R] (L, R even, L < R) via fast directed search!
    # Start from the full interval [0, k] and greedily peel off any negative-lambda endpoints
    # (or tighten L upward / R downward until both seam ratios >= 1 and min_lam > 0)!
    L, R = 0, k
    found = None
    for _ in range(k + 20):
        # Compute log_q, u, lam on [L, R]
        n_int = R - L + 1
        log_q = np.zeros(n_int, dtype=np.float64)
        log_half_a = np.log(alpha[L:R] / 2.0)
        for j in range(n_int - 1):
            log_q[j + 1] = 2.0 * log_half_a[j] - log_q[j]
        ev_logs = log_q[0::2]
        od_logs = log_q[1::2]
        m_ev, m_od = float(np.max(ev_logs)), float(np.max(od_logs))
        log_t = 0.5 * (
            (m_od + math.log(float(np.sum(np.exp(od_logs - m_od)))))
            - (m_ev + math.log(float(np.sum(np.exp(ev_logs - m_ev)))))
        )
        u_int = np.array([math.exp(log_q[j] + log_t) if j % 2 == 0 else math.exp(log_q[j] - log_t) for j in range(n_int)])
        lam = np.zeros(R - L, dtype=np.float64)
        prev = 0.0
        for j in range(R - L):
            lam[j] = u_int[j] - prev
            prev = lam[j]
        seam_L = (4.0 * (alpha[L - 2] / 2.0) * u_int[0] / (alpha[L - 1] ** 2)) if L > 0 else float("inf")
        seam_R = (4.0 * u_int[-1] * (alpha[R + 1] / 2.0) / (alpha[R] ** 2)) if R < k else float("inf")
        if np.all(lam > 0) and seam_L >= 1.0 - 1e-13 and seam_R >= 1.0 - 1e-13:
            found = _test_even_interval_float(alpha, L, R)
            break
        # Adjust boundaries:
        if seam_L < 1.0 - 1e-13 and L >= 2:
            L -= 2
        elif seam_R < 1.0 - 1e-13 and R <= k - 2:
            R += 2
        else:
            # Find leftmost and rightmost negative lambda (which occur at odd j => cut after j+1 on left or before j on right)
            neg_idx = np.where(lam <= 0)[0]
            if len(neg_idx) > 0:
                left_neg = int(neg_idx[0])
                right_neg = int(neg_idx[-1])
                # Prefer peeling the side closest to its boundary
                dist_L = left_neg
                dist_R = (R - L - 1) - right_neg
                if dist_L <= dist_R and L + 2 < R:
                    L += 2
                elif R - 2 > L:
                    R -= 2
                else:
                    break
            else:
                break

    if found is None:
        # Exhaustive fallback over small neighborhood or all even pairs for small k
        for L_try in range(0, k, 2):
            for R_try in range(L_try + 2, k + 1, 2):
                cand = _test_even_interval_float(alpha, L_try, R_try)
                if cand is not None:
                    found = cand
                    break
            if found is not None:
                break
    assert found is not None, f"Failed to find exact interval certificate at (m={m}, k={k})"

    # Also compute best pure {0, 1} skipped-vertex matching for comparison
    best_match_val = -1.0
    best_match_p = 0
    for p in range(k // 2 + 1):
        val = float(np.sum(alpha[0 : 2 * p : 2]) + np.sum(alpha[2 * p + 1 : k : 2]))
        if val > best_match_val:
            best_match_val = val
            best_match_p = p

    primal = found["primal"]
    dual = found["dual"]
    r_opt = primal / ((math.pi / 4.0) * H / math.sqrt(m))
    return {
        "m": m,
        "k": k,
        "mode": f"exact_even_interval_[{found['L']},{found['R']}]",
        "interval": [found["L"], found["R"]],
        "primal_abs_coeff": primal,
        "dual_abs_coeff": dual,
        "duality_gap": abs(dual - primal),
        "eig_res": found["eig_res"],
        "min_interior_lambda": found["min_lam"],
        "seam_L_ratio": found["seam_L"],
        "seam_R_ratio": found["seam_R"],
        "dual_feasible_min_ratio": found["min_dual_ratio"],
        "t_norm": tridiag_norm(found["y"]),
        "r_opt": r_opt,
        "r_T2": r_T2,
        "gain_vs_T2": r_opt / r_T2,
        "elliptic_K_limit_abs_coeff": ellip_asymp,
        "pure_matching_skip_vertex": 2 * best_match_p,
        "pure_matching_abs_coeff": best_match_val,
        "pure_matching_r": best_match_val / ((math.pi / 4.0) * H / math.sqrt(m)),
        "matching_to_opt_ratio": best_match_val / primal,
        "y": found["y"],
        "u": found["u"],
        "c": found["y"] / spin_w,
    }


def certify_benchmark_arb_256(m: int = 1024, k: int = 512, L: int = 58, R: int = 444) -> dict:
    """256-bit FLINT/Arb rigorous interval certification of the exact primal-dual
    optimality certificate on [L, R] at (m, k) = (1024, 512) (flint.ctx.threads = 1).
    """
    flint.ctx.threads = 1
    flint.ctx.prec = 256
    arb = flint.arb

    alpha = [
        arb(1) / (arb(2) * (arb(k - r) * arb(r + 1) * arb(m - r)).sqrt())
        for r in range(k)
    ]
    H = sum((arb(1) / arb(j).sqrt() for j in range(1, k + 1)), arb(0))
    pi = arb.pi()
    gr0_hi = arb(69576278321986768) / arb(10**18)

    # Pure skipped-vertex matching (skip 216):
    match_abs = sum(alpha[0:216:2], arb(0)) + sum(alpha[217:k:2], arb(0))
    match_r = match_abs / ((pi / arb(4)) * H / arb(m).sqrt())
    match_speedup = gr0_hi / match_r

    # Exact [L, R] interval bridge in 256-bit Arb:
    q = [arb(0)] * (R - L + 1)
    q[0] = arb(1)
    for j in range(R - L):
        half_a = alpha[L + j] / arb(2)
        q[j + 1] = (half_a * half_a) / q[j]
    sum_ev = sum(q[0::2], arb(0))
    sum_od = sum(q[1::2], arb(0))
    t = (sum_od / sum_ev).sqrt()

    u = [arb(0)] * (k + 1)
    for j in range(0, L, 2):
        u[j] = alpha[j] / arb(2)
        u[j + 1] = alpha[j] / arb(2)
    for j in range(R - L + 1):
        u[L + j] = (t * q[j]) if (j % 2 == 0) else (q[j] / t)
    for j in range(R + 1, k, 2):
        u[j] = alpha[j] / arb(2)
        u[j + 1] = alpha[j] / arb(2)

    lam = [arb(0)] * (R - L)
    prev = arb(0)
    for j in range(R - L):
        lam[j] = u[L + j] - prev
        prev = lam[j]
        assert lam[j] > 0, f"Non-positive interior multiplier at {L+j}: {lam[j]}"
    # Final balance check u[R] - prev contains 0:
    bal_diff = u[R] - prev
    assert bal_diff.contains(0), f"Balance mismatch: {bal_diff}"

    min_lam = min(lam, key=lambda x: float(x.mid()))
    seam_L = arb(4) * u[L - 1] * u[L] / (alpha[L - 1] ** 2)
    seam_R = arb(4) * u[R] * u[R + 1] / (alpha[R] ** 2)
    assert seam_L > 1 and seam_R > 1

    # Verify ALL dual constraints 4 u_i u_{i+1} >= alpha_i^2:
    for i in range(k):
        if L <= i < R or (i < L and i % 2 == 0) or (i > R and i % 2 == 1):
            # Active equality constraint (ball contains 0)
            assert (arb(4) * u[i] * u[i + 1] - alpha[i] ** 2).contains(0)
        else:
            assert arb(4) * u[i] * u[i + 1] > alpha[i] ** 2

    y = [arb(0)] * k
    for j in range(0, L, 2):
        y[j] = arb(1)
    for j in range(R - L):
        y[L + j] = lam[j] / (u[L + j] * u[L + j + 1]).sqrt()
        assert y[L + j] > 0
    for j in range(R + 1, k, 2):
        y[j] = arb(1)

    # Verify T(y) sqrt(u) = sqrt(u) identically on every coordinate!
    w = [ui.sqrt() for ui in u]
    for i in range(k + 1):
        lhs = (y[i - 1] * w[i - 1] if i > 0 else arb(0)) + (y[i] * w[i + 1] if i < k else arb(0))
        assert (lhs - w[i]).contains(0), f"Eigenvector failure at {i}"

    primal = sum((alpha[i] * y[i] for i in range(k)), arb(0))
    dual = sum(u, arb(0))
    gap = dual - primal
    assert gap.contains(0)

    r_opt = primal / ((pi / arb(4)) * H / arb(m).sqrt())
    speedup_cap = gr0_hi / r_opt
    match_pct = arb(100) * match_abs / primal

    return {
        "precision_bits": flint.ctx.prec,
        "flint_version": flint.__version__,
        "interval": [L, R],
        "primal_abs_coeff_arb": primal.str(45),
        "dual_abs_coeff_arb": dual.str(45),
        "duality_gap_arb": gap.str(15),
        "duality_gap_contains_zero": True,
        "r_opt_arb": r_opt.str(40),
        "gr0_speedup_cap_arb": speedup_cap.str(30),
        "min_interior_lambda_arb": min_lam.str(20),
        "seam_L_ratio_arb": seam_L.str(20),
        "seam_R_ratio_arb": seam_R.str(20),
        "pure_matching_skip_vertex": 216,
        "pure_matching_abs_coeff_arb": match_abs.str(35),
        "pure_matching_r_arb": match_r.str(35),
        "pure_matching_speedup_cap_arb": match_speedup.str(25),
        "pure_matching_pct_of_opt_arb": match_pct.str(15),
        "all_512_dual_constraints_certified": True,
        "eigenvector_Ty_sqrt_u_eq_sqrt_u_certified": True,
    }


# ---------------------------------------------------------------------------
# 4. Regime III (k > m/2) — Multi-Block Feasible Lower Bounds
# ---------------------------------------------------------------------------

def solve_feasible_johnson_general(m: int, k: int) -> dict:
    """For k > m/2, compute a certified feasible lower bound via active-set
    subgradient search over all (0, b) blocks (b = 0..k-1) with exhaustive
    normalization over all b. (Feasible lower bound; no dual optimality claim.)
    """
    r_arr = np.arange(k, dtype=np.float64)
    obj_w = 0.5 / np.sqrt(k - r_arr)
    c_piece = np.array(
        [1.0 / math.sqrt((r + 1) * (m - r)) if r < m // 2 else 2.0 / m for r in range(k)],
        dtype=np.float64,
    )

    def eval_c_subset(c, b_list):
        max_n = 0.0
        worst_b = 0
        worst_v = None
        for b_idx in b_list:
            L = min(m, k - b_idx)
            sw = np.sqrt(np.arange(1, L + 1) * (m - np.arange(0, L)))
            off = c[b_idx : b_idx + L] * sw
            nrm, vec = tridiag_norm_and_vec(off)
            if nrm > max_n:
                max_n = nrm
                worst_b = b_idx
                worst_v = (vec, sw, L)
        return float(np.dot(obj_w, c)) / max_n, max_n, worst_b, worst_v

    all_b = list(range(k))
    stride = max(1, k // 24)
    active_b = sorted(set(list(range(0, k, stride)) + [0, max(0, k - m // 2), max(0, k - m), k - 1]))
    p_val, p_n, p_wb, _ = eval_c_subset(c_piece, all_b)
    best_val, best_c = p_val, c_piece / p_n
    if p_wb not in active_b:
        active_b.append(p_wb)
    u_val, u_n, u_wb, _ = eval_c_subset(np.ones(k), all_b)
    if u_val > best_val:
        best_val, best_c = u_val, np.ones(k) / u_n
    if u_wb not in active_b:
        active_b.append(u_wb)

    c = best_c.copy()
    for step_idx in range(120):
        b_set = all_b if (step_idx % 30 == 29) else active_b
        val, nrm, wb, (vec, sw, L) = eval_c_subset(c, b_set)
        if wb not in active_b:
            active_b.append(wb)
        if b_set is all_b and val > best_val:
            best_val = val
            best_c = c / nrm
        g_norm = np.zeros(k, dtype=np.float64)
        g_norm[wb : wb + L] = 2.0 * vec[:-1] * vec[1:] * sw
        grad = obj_w / float(np.dot(obj_w, c)) - g_norm / nrm
        lr = 0.25 / math.sqrt(step_idx + 4.0)
        c = c * np.exp(np.clip(lr * (c * grad) / (np.max(np.abs(c * grad)) + 1e-12), -0.3, 0.3))
        c /= float(np.dot(obj_w, c))

    final_val, final_n, final_wb, _ = eval_c_subset(best_c, all_b)
    cand_val, cand_n, cand_wb, _ = eval_c_subset(c, all_b)
    if cand_val > final_val:
        final_val, final_n, final_wb = cand_val, cand_n, cand_wb
    H = float(np.sum(1.0 / np.sqrt(np.arange(1, k + 1))))
    r_lb = final_val / ((math.pi / 4.0) * H / math.sqrt(m))
    r_T2 = 2.0 / (math.pi * math.sqrt(m))
    return {
        "m": m,
        "k": k,
        "abs_coeff": final_val,
        "r_feasible_lb": r_lb,
        "r_T2": r_T2,
        "gain_vs_T2": r_lb / r_T2,
        "worst_b": final_wb,
        "piecewise_abs_coeff": p_val,
    }


def main():
    results: dict = {}

    # ------------------------------------------------------------------
    # PART A: Exact full-matrix vs (a, b)-block checks (standard, signed, and optimal!)
    # ------------------------------------------------------------------
    print("=" * 84)
    print("PART A: EXACT FULL-MATRIX VERIFICATION (N = 6..16) — STANDARD, SIGNED & OPTIMAL")
    print("=" * 84)
    part_a_std = []
    for N, k in [(6, 2), (6, 3), (8, 2), (8, 3), (8, 4), (10, 2), (10, 3), (10, 4), (10, 5),
                 (12, 2), (12, 3), (12, 4), (12, 5), (14, 3), (14, 4), (16, 3)]:
        Gamma, _, g0, masks = build_johnson_adversary(N, k)
        gaps = np.array([(N - 2 * r) / (2.0 * math.sqrt((k - r) * (N - k - r))) for r in range(k)])
        for s in range(1, min(5, N - k + 1)):
            full_norm = exact_mslot_norm(Gamma, masks, s)
            blk_norm, best_ab = finite_N_max_norm_all_blocks(N, k, s, gaps)
            asymp = tridiag_norm(np.array([math.sqrt((j + 1) * (s - j)) for j in range(min(s, k))]))
            err = abs(full_norm - blk_norm)
            assert err < 1e-9
            part_a_std.append({
                "N": N, "k": k, "s": s, "dim": math.comb(N, k),
                "g0": round(g0, 8),
                "full_norm": round(full_norm, 10),
                "blk_err": float(f"{err:.2e}"),
                "max_block": list(best_ab),
                "asymp_spin_norm": round(asymp, 10),
                "gain_over_T2": round(s / full_norm, 6),
            })
    print(f"Standard-gap full vs (a,b)-block: {len(part_a_std)} cases, max err = {max(r['blk_err'] for r in part_a_std):.2e}")

    # Signed-gap check for EVERY s = 1..N at (N, k) = (6, 2), (6, 3), (8, 3)
    signed_max_err = 0.0
    signed_count = 0
    for N, k in [(6, 2), (6, 3), (8, 3)]:
        alt_gaps = np.array([((-1.0) ** r) * (r + 1.37) for r in range(k)], dtype=np.float64)
        Gamma_s, _, _, masks_s = build_johnson_adversary(N, k, gaps=alt_gaps)
        for s in range(1, N + 1):
            fn = exact_mslot_norm(Gamma_s, masks_s, s)
            bn, _ = finite_N_max_norm_all_blocks(N, k, s, alt_gaps)
            signed_max_err = max(signed_max_err, abs(fn - bn))
            signed_count += 1
    assert signed_max_err < 1e-12
    print(f"Signed-gap full vs (a,b)-block (all s=1..N): {signed_count} cases, max err = {signed_max_err:.2e}")
    results["part_a_signed_check"] = {"cases": signed_count, "max_err": float(f"{signed_max_err:.2e}")}

    # Exact finite-N full-matrix verification using the TRUE EXACT OPTIMAL c*!
    print("\n--- Testing EXACT OPTIMAL c* on EXACT FINITE-N FULL MATRICES ---")
    part_a_opt = []
    for N, k, m in [(10, 2, 4), (12, 2, 4), (14, 2, 4), (16, 2, 4),
                    (12, 3, 6), (14, 3, 6), (16, 3, 6),
                    (14, 4, 8), (16, 4, 8)]:
        sol = solve_exact_interval_certificate(m, k)
        c_star = sol["c"]
        d_1slot = np.array([(N - 2 * r) / (2.0 * math.sqrt((k - r) * (N - k - r))) for r in range(k)])
        gaps_opt = c_star * d_1slot
        Gamma_opt, _, g0_opt, masks = build_johnson_adversary(N, k, gaps=gaps_opt)
        max_full = 0.0
        worst_s = 1
        for s in range(1, m + 1):
            fn = exact_mslot_norm(Gamma_opt, masks, s)
            if fn > max_full:
                max_full = fn
                worst_s = s
        Gamma_std, _, g0_std, _ = build_johnson_adversary(N, k)
        std_max = max(exact_mslot_norm(Gamma_std, masks, s) for s in range(1, m + 1))
        lb_T2 = g0_std / m
        lb_std_nondecomp = g0_std / std_max
        lb_opt_exact = g0_opt / max_full
        row = {
            "N": N, "k": k, "m": m, "dim": math.comb(N, k),
            "opt_mode": sol["mode"],
            "max_full_norm_s1_to_m": round(max_full, 8),
            "worst_s": worst_s,
            "LB_T2_decomp": round(lb_T2, 6),
            "LB_std_nondecomp": round(lb_std_nondecomp, 6),
            "LB_opt_parallel_exact": round(lb_opt_exact, 6),
            "gain_opt_vs_T2": round(lb_opt_exact / lb_T2, 4),
            "gain_opt_vs_std_nondecomp": round(lb_opt_exact / lb_std_nondecomp, 4),
        }
        part_a_opt.append(row)
        print(
            f"N={N:2d} k={k} m={m} [{sol['mode']:24s}] | ||M_<=m(Gamma*)||={max_full:.6f} (worst s={worst_s}) | "
            f"LB: T2={lb_T2:.4f} -> std_nondec={lb_std_nondecomp:.4f} -> OPT={lb_opt_exact:.4f} "
            f"(+{100*(lb_opt_exact/lb_T2 - 1):.1f}% vs T2)"
        )
    results["part_a_std_exact"] = part_a_std
    results["part_a_opt_exact"] = part_a_opt

    # ------------------------------------------------------------------
    # PART B: EXACT ZERO-DUALITY-GAP OPTIMUM ON (m, k) GRID (k <= m/2)
    # ------------------------------------------------------------------
    print("\n" + "=" * 84)
    print("PART B: EXACT ZERO-DUALITY-GAP PRIMAL-DUAL OPTIMUM (k <= m/2)")
    print("=" * 84)
    grid_k_le_half = [
        (16, 7), (16, 8), (64, 31), (64, 32), (256, 128), (512, 256),
        (1024, 1), (1024, 2), (1024, 4), (1024, 8), (1024, 16), (1024, 32),
        (1024, 64), (1024, 128), (1024, 256), (1024, 384), (1024, 511), (1024, 512),
        (2048, 1024), (4096, 2048),
    ]
    part_b = []
    for m, k in grid_k_le_half:
        sol = solve_exact_interval_certificate(m, k)
        assert sol["duality_gap"] < 1e-13, f"Nonzero duality gap at ({m},{k}): {sol['duality_gap']}"
        assert sol["eig_res"] < 1e-13, f"Eigenvector residual at ({m},{k}): {sol['eig_res']}"
        norm_std = tridiag_norm(np.array([math.sqrt((j + 1) * (m - j)) for j in range(min(m, k))]))
        H = float(np.sum(1.0 / np.sqrt(np.arange(1, k + 1))))
        abs_T2 = H / (2.0 * m)
        abs_std_nondec = H / (2.0 * norm_std)
        abs_fiber = (math.pi / 8.0 + 0.25) / math.sqrt(m)
        rec = {k_: v for k_, v in sol.items() if k_ not in ("y", "u", "c")}
        rec["abs_T2"] = abs_T2
        rec["abs_std_nondecomp"] = abs_std_nondec
        rec["abs_fiber"] = abs_fiber
        rec["r_std_nondecomp"] = 2.0 * math.sqrt(m) / (math.pi * norm_std)
        rec["r_fiber"] = abs_fiber / ((math.pi / 4.0) * H / math.sqrt(m))
        rec["opt_sqrt_m_coeff"] = sol["primal_abs_coeff"] * math.sqrt(m)
        part_b.append(rec)
        print(
            f"(m={m:4d}, k={k:4d}) [{sol['mode']:29s}] | gap={sol['duality_gap']:.1e} | "
            f"OPT*sqrt(m)={sol['primal_abs_coeff']*math.sqrt(m):.8f} (K/2={sol['elliptic_K_limit_abs_coeff']*math.sqrt(m):.6f}) | "
            f"r: T2={sol['r_T2']:.6f} -> OPT={sol['r_opt']:.8f} ({sol['gain_vs_T2']:.4f}x)"
        )
    results["part_b_exact_k_le_half_m"] = part_b

    # ------------------------------------------------------------------
    # PART C: 256-BIT ARB CERTIFICATION AT (1024, 512) + SAMPLED FINITE-N CHECKS FOR TRUE OPT c*
    # ------------------------------------------------------------------
    print("\n" + "=" * 84)
    print("PART C: BENCHMARK CELL (1024, 512) — 256-BIT ARB EXACT CERTIFICATE & SAMPLED FINITE-N")
    print("=" * 84)
    sol_bench = solve_exact_interval_certificate(1024, 512)
    arb_cert = certify_benchmark_arb_256(1024, 512, 58, 444)
    c_bench = sol_bench["c"]
    gr0_hi = 69576278321986768 / 10**18
    H512 = float(np.sum(1.0 / np.sqrt(np.arange(1, 513))))
    norm_std_512 = tridiag_norm(np.array([math.sqrt((j + 1) * (1024 - j)) for j in range(512)]))
    r_std_512 = 2.0 * 32.0 / (math.pi * norm_std_512)

    print(f"256-bit Arb exact interval: {arb_cert['interval']}")
    print(f"  Primal == Dual abs coeff: {arb_cert['primal_abs_coeff_arb']} * sqrt(N)")
    print(f"  Duality gap (contains 0): {arb_cert['duality_gap_arb']}")
    print(f"  Exact r_OPT:              {arb_cert['r_opt_arb']}")
    print(f"  Exact GR0 speedup cap:    {arb_cert['gr0_speedup_cap_arb']}x")
    print(f"  Min interior lambda:      {arb_cert['min_interior_lambda_arb']}")
    print(f"  Seam ratios (L=58, R=444): {arb_cert['seam_L_ratio_arb']} , {arb_cert['seam_R_ratio_arb']}")
    print(f"  Pure dimer matching (skip 216): abs={arb_cert['pure_matching_abs_coeff_arb']}, r={arb_cert['pure_matching_r_arb']} ({arb_cert['pure_matching_pct_of_opt_arb']}% of OPT), speedup<={arb_cert['pure_matching_speedup_cap_arb']}x")

    # Sampled finite-N blocks for the TRUE EXACT OPTIMIZER c* (explicitly labeled as sampled!)
    print("\n--- Sampled finite-N (a, b)-block norms for TRUE EXACT OPTIMIZER y* at (1024, 512) ---")
    finite_bench_opt = {}
    for N in [10_000, 100_000, 1_000_000, 10_000_000]:
        d_1slot = np.array([(N - 2 * r) / (2.0 * math.sqrt((512 - r) * (N - 512 - r))) for r in range(512)])
        gaps_opt = c_bench * d_1slot
        n00 = finite_N_ab_block_norm(N, 512, 1024, 0, 0, gaps_opt)
        n01 = finite_N_ab_block_norm(N, 512, 1024, 0, 1, gaps_opt)
        n10 = finite_N_ab_block_norm(N, 512, 1024, 1, 0, gaps_opt)
        n0511 = finite_N_ab_block_norm(N, 512, 1024, 0, 511, gaps_opt)
        n_s512 = finite_N_ab_block_norm(N, 512, 512, 0, 0, gaps_opt)
        finite_bench_opt[str(N)] = {
            "norm_0_0_s1024": round(n00, 9),
            "norm_0_1_s1024": round(n01, 9),
            "norm_1_0_s1024": round(n10, 9),
            "norm_0_511_s1024": round(n0511, 9),
            "norm_0_0_s512": round(n_s512, 9),
        }
        print(f"  N={N:8d} | (0,0,s=1024)={n00:.9f} | (0,1)={n01:.9f} | (1,0)={n10:.9f} | (0,511)={n0511:.9f} | (0,0,s=512)={n_s512:.9f}")

    results["benchmark_1024_512"] = {
        "H_half_512": H512,
        "gr0_r_upper": gr0_hi,
        "gr0_abs_coeff": gr0_hi * (math.pi / 4.0) * H512 / 32.0,
        "t2_fiber_r": (math.pi / 8.0 + 0.25) / ((math.pi / 4.0) * H512),
        "t2_fiber_abs": (math.pi / 8.0 + 0.25) / 32.0,
        "t2_johnson_r": 1.0 / (16.0 * math.pi),
        "t2_johnson_abs": H512 / 2048.0,
        "t2_johnson_speedup_cap": gr0_hi * 16.0 * math.pi,
        "nondecomp_std_norm": norm_std_512,
        "nondecomp_std_r": r_std_512,
        "nondecomp_std_abs": H512 / (2.0 * norm_std_512),
        "nondecomp_std_speedup_cap": gr0_hi / r_std_512,
        "exact_opt_interval": sol_bench["interval"],
        "exact_opt_abs_coeff": sol_bench["primal_abs_coeff"],
        "exact_opt_dual_coeff": sol_bench["dual_abs_coeff"],
        "exact_opt_duality_gap": sol_bench["duality_gap"],
        "exact_opt_r": sol_bench["r_opt"],
        "exact_opt_speedup_cap": gr0_hi / sol_bench["r_opt"],
        "exact_opt_gain_vs_T2": sol_bench["gain_vs_T2"],
        "pure_matching_skip_vertex": sol_bench["pure_matching_skip_vertex"],
        "pure_matching_abs_coeff": sol_bench["pure_matching_abs_coeff"],
        "pure_matching_r": sol_bench["pure_matching_r"],
        "pure_matching_pct_of_opt": 100.0 * sol_bench["matching_to_opt_ratio"],
        "pure_matching_speedup_cap": gr0_hi / sol_bench["pure_matching_r"],
        "elliptic_K_half": float(ellipk(0.5)),
        "elliptic_K_half_over_2sqrtm": float(ellipk(0.5)) / 64.0,
        "arb_256_certificate": arb_cert,
        "sampled_finite_N_checks_true_opt": finite_bench_opt,
    }

    # ------------------------------------------------------------------
    # PART D: REGIME III (k > m/2) — FEASIBLE MULTI-BLOCK LOWER BOUNDS
    # ------------------------------------------------------------------
    print("\n" + "=" * 84)
    print("PART D: REGIME III (k > m/2) — FEASIBLE MULTI-BLOCK LOWER BOUNDS (NO DUAL CERT)")
    print("=" * 84)
    part_d = []
    for m, k in [(64, 48), (64, 64), (64, 128), (64, 256), (1024, 768), (1024, 1024), (256, 512), (256, 1024)]:
        res_d = solve_feasible_johnson_general(m, k)
        part_d.append(res_d)
        print(
            f"(m={m:4d}, k={k:4d}) | T2 r={res_d['r_T2']:.6f} -> feasible LB r={res_d['r_feasible_lb']:.6f} "
            f"(gain {res_d['gain_vs_T2']:.4f}x) | abs={res_d['abs_coeff']:.8f} | worst_b={res_d['worst_b']}"
        )
    results["part_d_feasible_k_gt_half_m"] = part_d

    out_path = Path(__file__).resolve().parent / "parallel_adversary_results.json"
    out_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved complete 256-bit-certified results to {out_path}")


if __name__ == "__main__":
    main()
