# acquirebound-mvp

A small, auditable MVP for policy-constrained acquisition effects. Python 3.11+; the IR is a closed Pydantic model, policy is checked before execution, and SQLite stores a canonical-digest request ledger.

## Install and test

```sh
python -m pip install -e '.[test]'
pytest
```

Install `.[docker]` only to use `RealDockerExecutor`; it targets an already-running container and currently supports argv execution only. `FakeDockerExecutor` is the safe default for tests and local development.

## Scope

The repository structure is based on the supplied outline. The paper's full Algorithm 1–4 definitions and Table 1 cases were not included, so the broker and 9-case matrix provide a small, explicit baseline rather than claiming a reproduction of those results. Extend `SafeRho`, the effect IR, and the matrix with the paper's exact semantics when available.
