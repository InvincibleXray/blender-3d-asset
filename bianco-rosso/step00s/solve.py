"""Sparse least-squares step for fair.py (run with system Python, which has SciPy)."""
import sys, numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import spsolve
z = np.load(sys.argv[1]); m = int(z['m']); n = z['n']; fk = z['fk']; li, lj, lv = z['li'], z['lj'], z['lv']
L = sp.csr_matrix((lv, (li, lj)), (m, m)); D = sp.csr_matrix((lv * np.einsum('ij,ij->i', n[li], n[lj]), (li, lj)), (m, m))[:, fk]
g, r = z['g'], len(z['g']); i = np.arange(r)
G = sp.csr_matrix((np.r_[1 / g[:, 2], -1 / g[:, 2]], (np.r_[i, i], np.r_[g[:, 0], g[:, 1]].astype(int))), (r, m))
A = (G @ D).tocsc(); b = -G @ np.einsum('ij,ij->i', L @ z['P'], n)
mu = float(z['plate'])
if mu:                                                    # also asks for less curvature overall: flattens a sag, not only ripples
    ok = np.zeros(m); ok[li] = 1; Q = sp.diags(ok) @ D * mu; H = ok * np.einsum('ij,ij->i', L @ z['P'], n) * mu
    A = sp.vstack([A, Q]).tocsc(); b = np.r_[b, -H]
s2 = A.multiply(A).sum() / A.shape[1]
np.save(sys.argv[2], spsolve((A.T @ A + sp.eye(len(fk)) * float(z['data']) ** 2 * s2).tocsc(), A.T @ b))
