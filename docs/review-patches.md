# Reviewable correction patches

The internal `generate_review_patch(analysis, selected, approved_name=...)`
API accepts an existing project analysis and one finding bound to that
snapshot. The exact name must match the current reproduced recommendation.
Existing correction eligibility and differential source checks still apply.

The returned patch includes the file, approved name, original and corrected
SHA-256 fingerprints, and a hash of the patch bytes. Patch generation
passes only scratch copies to Git and checks the project snapshot again
before returning. It does not change the checkout or index.

Review the patch and verify its preimage before any separate application
approval. Fixture tests check that `git apply --check` accepts the patch and
that applying it to a disposable copy reproduces the expected bytes,
including CRLF and a missing final newline. The patch is source evidence.
Runtime behavior, rendered semantics, and actual screen reader experience
still require independent validation. No patch is proposed for the five
frozen controls while their runtime evidence is unresolved.
