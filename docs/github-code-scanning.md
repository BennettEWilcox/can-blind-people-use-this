# GitHub code-scanning handoff

CBPUT generates local SARIF 2.1.0. The report describes potential
source-level accessibility barriers and includes scan errors separately.
Hosted ingestion and the OS test matrix require an authorized GitHub run.
No uploader or write permissions ship in the active CBPUT workflow.

## Prepare the exact checkout's report

After installing the pinned CBPUT build in an approved workflow, run the
scan from the repository root. This example uses a Bash step and places
the output outside the worktree:

    sarif_path="$RUNNER_TEMP/cbput.sarif"
    scan_rc=0
    PYTHONDONTWRITEBYTECODE=1 PYTHONWARNINGS=error cbput scan . --format sarif --output "$sarif_path" || scan_rc=$?
    case "$scan_rc" in
      0|1) ;;
      *) exit "$scan_rc" ;;
    esac

Exit 1 is a completed scan with findings. Exit 2 indicates an incomplete
scan or an output or usage error. Stop the workflow before upload on an
incomplete scan so it cannot replace an earlier complete baseline.

## Activation checklist

1. Confirm GitHub code scanning is available for the destination repository,
   approve the exact checkout and report for upload, and inspect it for
   machine-local paths or sensitive diagnostics. Use repository-relative
   artifact paths and a consistent category.
2. Use GitHub's supported SARIF uploader after approval of the action version
   and permissions. Grant `security-events: write` only to the approved
   upload job on a trusted trigger. Keep untrusted fork pull request code
   and write credentials separate. When using GitHub's upload action,
   retain the matching checkout so it can compute missing fingerprints.
3. Verify the run's repository, ref and commit, the selected category, result
   count, and source locations. Repeat a controlled run to check alert
   continuity. Source-level findings still need independent runtime review.

Local validation reproduced 24 SARIF entries and a successful scan
invocation at the pinned ebook2audiobook upstream revision. Hosted alert
creation, fingerprint behavior and repository permissions have not been
tested. [GitHub SARIF support](https://docs.github.com/en/code-security/reference/code-scanning/sarif-files/sarif-support)
· [GitHub SARIF upload](https://docs.github.com/en/code-security/how-tos/find-and-fix-code-vulnerabilities/integrate-with-existing-tools/upload-sarif-file)
