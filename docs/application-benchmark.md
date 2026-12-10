# Full-application benchmarking

CBPUT includes a reusable benchmark for local source repositories.

Run from the CBPUT repository:

    python -m benchmarks.application ~/ebook2audiobook --runs 3 --memory

The benchmark reports:

- Repository revision and execution environment.
- Discovered and analyzed source-file counts.
- Findings by confidence and remediation status.
- Individual execution times and median execution time.
- Consistency across repeated scans.
- Optional peak traced Python memory allocations.
- Scan errors.

## Initial reference measurement

Repository: ebook2audiobook, SFW enhanced edition.

Revision: 86fb20825155265411f8314bc85cdf2cf0ad9f10

Environment: Apple M4 Mac mini, macOS, Python 3.12.

Results recorded after Git-aware source discovery:

- 136 Python source files discovered and analyzed.
- 23 high-confidence findings.
- 18 findings with remediation evidence.
- 5 unresolved findings.
- Zero scan errors.
- Initial execution time: 2.534 seconds.
- Peak traced Python memory: 127.01 MiB.
- Repeated scans produced identical results.

These figures are historical measurements, not performance guarantees.

## Resource protection

The scanner defaults to a 10 MiB limit per Python source file.
Oversized files produce explicit scan errors rather than being
silently ignored. The internal Python API accepts a configurable
max_source_bytes keyword argument.

The benchmark also has a configurable source-file-count preflight
limit, defaulting to 1,000 files.

These protections are not a complete resource sandbox.

## Limitations

Memory tracing measures Python allocations, not total process
resident memory. Execution time depends on hardware, filesystem
conditions, source complexity and system load.

A Git revision alone does not establish that a working tree is clean.
Benchmark results do not certify accessibility or runtime behavior.
