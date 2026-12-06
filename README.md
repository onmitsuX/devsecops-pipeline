# devsecops-pipeline

[![security-scan](https://github.com/onmitsuX/devsecops-pipeline/actions/workflows/security-scan.yml/badge.svg)](https://github.com/onmitsuX/devsecops-pipeline/actions/workflows/security-scan.yml)

A security scanning pipeline in GitHub Actions that runs SAST, dependency, secret, IaC and container image scans on every push and pull request. It's built around one idea I learned running scanners at a credit union: if the pipeline fails on everything, engineers stop reading it. So every scanner reports all of its findings to the GitHub Security tab, but the build only fails on the ones worth stopping a merge for.

The repo includes a small Flask API, a Dockerfile and some Terraform so the scanners have real code to check.

## What runs

| Job | Tool | Scans | Fails the build on |
| --- | --- | --- | --- |
| SAST | [Semgrep](https://semgrep.dev/) | Python and Dockerfile, OWASP Top 10 and Python rulesets | `ERROR` severity findings |
| SCA, secrets, misconfig | [Trivy](https://trivy.dev/) | `requirements.txt`, hardcoded secrets, Dockerfile and Terraform misconfig | `HIGH` and `CRITICAL` |
| IaC policy | [Checkov](https://www.checkov.io/) | Terraform, Dockerfile, the workflow itself | Any failed check that isn't an accepted risk |
| Terraform | `terraform fmt` and `validate` | Formatting and syntax | Any error |
| Container image | Trivy | The built image, OS and Python packages | `CRITICAL` with a fix available |

Dependabot opens weekly PRs for pip packages, the base image, GitHub Actions and the Terraform provider.

## How noise is handled

Tuning is most of the work in AppSec scanning, so the rules for it are written down here instead of living in someone's head.

- **Report everything, gate on a little.** Full results go to code scanning as SARIF. The gate thresholds are in the table above.
- **Unfixable base image CVEs don't block.** If Debian hasn't shipped a fix, failing the build doesn't make anyone safer. The image gate uses `--ignore-unfixed`, and Dependabot pulls in the patched base image once it exists.
- **Accepted risks need a reason, in the repo.**
  - Repo-wide skips live in [`.checkov.yaml`](.checkov.yaml), one comment per skip. Right now that's cross-region replication and S3 event notifications, neither of which a build artifact bucket needs.
  - Exceptions for a single resource sit inline next to that resource, for both Checkov and Trivy. For example, the access log bucket in [`terraform/main.tf`](terraform/main.tf) uses SSE-S3 instead of a KMS key because S3 log delivery doesn't support KMS on the target bucket, and it doesn't log to itself.

## What's in the sample code

- [`app/app.py`](app/app.py): a small inventory API. Parameterized SQL, input validation with size limits, no debug mode, a request body cap and security headers.
- [`app/Dockerfile`](app/Dockerfile): slim base, runs as a non-root UID and has a health check.
- [`terraform/`](terraform/): an S3 artifact bucket encrypted with a rotating KMS key, versioned, public access blocked, TLS-only bucket policy, access logging and lifecycle rules. ARNs use the partition, so it works in GovCloud too.

## Running the scans locally

```bash
# SAST
semgrep scan --config p/owasp-top-ten --config p/python --config p/dockerfile

# Dependencies, secrets and misconfig
trivy fs --scanners vuln,secret,misconfig .

# IaC policy
checkov -d . --config-file .checkov.yaml

# Container image
docker build -t inventory-api app/
trivy image --ignore-unfixed inventory-api
```

## Azure DevOps

[`azure-devops/`](azure-devops/) has the SonarQube pipeline this repo started as, cleaned up so it runs: it reads the server URL and token from a variable group and waits on the SonarQube quality gate. The GitHub Actions workflow is the maintained version.

## Things I'd change for production

- Pin the scanner images and actions to digests instead of tags.
- Point Semgrep at the AppSec team's own ruleset alongside the public ones.
- Send findings to a tracker with an SLA per severity instead of relying on the Security tab alone.
