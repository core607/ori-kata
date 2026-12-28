---
name: publication-safety
description: Check the actual recipient, content and disclosure authority before a commit, push, shared review or release.
---

# Verify what leaves and who receives it

Use the project's trusted policy and checks. A familiar name, prior success, access to write, and a clean final file tree do not establish permission to disclose. Verify claims independently of permission to disclose them. Correct false claims, and support or narrow unverified ones. Never learn the approved identity from the candidate itself. A review request does not authorize publication.

1. **Before committing**, examine the staged bytes, paths, file types, identities, message and branch. Check generated outputs, configuration, examples, links, logs, private names, personal data and credentials. Inspect permitted images and documents for visible details and hidden metadata. Do not record or share evidence that the environment prohibits.
2. **Before sending history**, resolve every actual write destination after client rewrites. Verify the provider, stable repository identity, owner, audience and exact destination references against independent approval. Reject redirects, unresolved targets, unexpected additional recipients or references, and unverifiable state. Inspect every outgoing commit including removed files, side parents, metadata and attachments; a later deletion is not remediation. Recheck if content, route, identity or access changes.
3. **Before sharing outside the commit**, verify the actual audience of each surface. Review titles, comments, branch names, release notes, attachments, recordings, build output and retained logs separately. Confirm the reviewed artifacts match the bytes being shared. Do not assume that a private source implies private distribution.
4. **On a finding or missing evidence**, hold only the affected transition. Report the category and a safe local locator, never the offending content. Obtain an independent decision before updating policy. If already disclosed, stop propagation, notify the authorized owner privately and follow the incident process; do not silently change history or claim cached copies disappeared.

Record the checked revision, evidence, uninspected surfaces and any residual limits. A passing scan alone is not an approval. Confirm the receiver and revision after any authorized publication.
