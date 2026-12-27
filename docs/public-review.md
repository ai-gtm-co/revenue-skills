# Review an extension before sharing it

An extension should work from a clean public copy. Include the local command, its input and output contracts, a small fictional example and the expected result. A reader should be able to reproduce the example offline without an account, a service, a private package or a file from the author's computer.

## Decide what belongs in the package

| Include | Keep outside |
| --- | --- |
| Local validators, calculations, file adapters and tests | Credentials, tenant settings, live endpoints and machine paths |
| Schemas, blank templates and invented rows with reserved example addresses | Production exports, customer or operator records and extracts derived from them |
| A reproducible walkthrough with its expected output | Working books, saved history, receipts, caches, logs and generated reports |
| Public interface definitions and a fictional response | Confidential configuration, private examples and withheld evaluation cases |

If an extension uses a managed service, document its request and response fields, required permissions, failure cases and side effects. Keep that connection optional and explicit. Demonstrate the same local workflow with a file or a stub. A missing service must leave the local example usable. Keep credentials, access controls and service state with the operator. A local review result grants no authority to contact someone or change a remote system.

Build examples from scratch. Use invented identifiers and addresses such as `desk@orbit.example`. State what is fictional and how to reproduce it. Renaming an export or removing names can still leave identifying values, dates and totals. Check the [safe-use guidance](../SECURITY.md) and preserve applicable licenses, notices and artwork exclusions.

## Check the exact candidate

Use a trusted copy of the [review tool](../tools/public_review.py) with Python 3.12 or later. Supply one local directory or one ZIP. Run one command per candidate from the trusted source root.

```sh
python -I -B -S tools/public_review.py ../candidate
python -I -B -S tools/public_review.py ../candidate.zip
```

Choose a fresh, stationary folder on a local disk with no other writers. Leave version control metadata out of the candidate. The tool reads files as data, makes no network requests and neither executes nor extracts members. Check each ZIP separately before placing it in a distribution.

| Exit | Meaning | Next step |
| --- | --- | --- |
| 0 | No selected pattern matched | Inspect the inventory and contents by hand before sharing. |
| 1 | One or more warnings | Review the flagged entries privately, correct the source and rebuild. |
| 2 | Invalid input or incomplete check | Resolve the reported category and run the check again. |

The first 25 warnings show a category and a one-based entry number. Count directories too. Use stored member order for ZIPs and depth-first traversal with names sorted within each directory for folders. The report omits paths, matched text and exception details. Keep the candidate and any investigation local.

The scan looks for common credential formats, non-example email addresses, local paths, private filenames, operational fields and selected saved review formats. Generic table names carry less weight in example folders, blank CSV templates and explicitly fictional data. All files still undergo content checks. A warning can be a false positive. An unrecognized format, encoded value, unmarked record or sensitive information in prose can escape detection. Read every proposed change and check the provenance of examples separately.

## Supported inputs

- Use UTF-8 text. The limits are 5,000 entries including directories, 4 MiB per file and 32 MiB total uncompressed. ZIP input is also limited to 32 MiB with a 1 MiB central directory.
- Use relative member paths up to 240 characters and 16 components. Use ASCII letters, digits, spaces, dots, underscores and hyphens with forward slashes. Avoid reserved device names, ambiguous case, trailing dots or spaces, links and special files.
- Use an ordinary stored or deflated ZIP, such as a local Git source archive. The reader accepts a narrow ZIP subset. It refuses encrypted entries, data descriptors, nonstandard metadata, nested archives and binary content. Rebuild unsupported packages from trusted sources.

Run `python -I -B -S checks/check_public_review.py` for the offline fixtures. For a versioned distribution, also follow the [release verification steps](release.md).
