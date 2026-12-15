# Google Cloud Setup – GitHub Actions Workload Identity Federation

## 1. Overview

This document describes the Google Cloud configuration required to allow GitHub Actions to authenticate securely with Google Cloud and deploy a Docker image to Cloud Run.

We use **Workload Identity Federation (WIF)** instead of storing a long-lived Google Cloud service account JSON key.

### Architecture

GitHub Actions → Workload Identity Federation → Google Cloud Service Account → Cloud Run

## 2. Google Cloud Project Details

| Configuration       | Value                            |
| ------------------- | -------------------------------- |
| Project ID          | `project-9ae5fd40-32b9-4dfd-ba7` |
| Project Number      | `12232653037`                    |
| WIF Pool ID         | `lyxes-for-git-hub`              |
| WIF Provider ID     | `lyxes-git-hub-actions-id`       |
| Service Account     | `lyxes-cloud-run-dev`            |
| GitHub Organization | `lyxes-ai`                       |
| GitHub Repository   | `lyxes-agents`                   |
| Deployment Branch   | `dev`                            |
| Cloud Run Service   | `lyxes-agents`                   |
| Cloud Run Region    | `europe-west1`                   |

## 3. Enable Required Google Cloud APIs

Open Google Cloud Shell and configure the project.

```bash
gcloud config set project project-9ae5fd40-32b9-4dfd-ba7
```

Enable the required APIs:

```bash
gcloud services enable \
  iam.googleapis.com \
  iamcredentials.googleapis.com \
  sts.googleapis.com \
  run.googleapis.com
```

These APIs support IAM, token exchange, service account impersonation and Cloud Run deployment.

## 4. Create a Google Cloud Service Account

Create a dedicated service account for GitHub Actions deployment.

```bash
gcloud iam service-accounts create lyxes-cloud-run-dev \
  --display-name="Lyxes Cloud Run Dev Deployer"
```

Service account email:

```text
lyxes-cloud-run-dev@project-9ae5fd40-32b9-4dfd-ba7.iam.gserviceaccount.com
```

This service account is used by GitHub Actions to deploy the application to Cloud Run.

## 5. Assign Required IAM Permissions

### 5.1 Cloud Run Admin

Grant Cloud Run Admin to the deployment service account.

```bash
gcloud projects add-iam-policy-binding project-9ae5fd40-32b9-4dfd-ba7 \
  --member="serviceAccount:lyxes-cloud-run-dev@project-9ae5fd40-32b9-4dfd-ba7.iam.gserviceaccount.com" \
  --role="roles/run.admin"
```

Purpose:

- Create Cloud Run services.
- Update existing Cloud Run services.
- Deploy new Cloud Run revisions.

### 5.2 Service Account User

Grant Service Account User so the deployment identity can assign the Cloud Run runtime service account to the service.

```bash
gcloud projects add-iam-policy-binding project-9ae5fd40-32b9-4dfd-ba7 \
  --member="serviceAccount:lyxes-cloud-run-dev@project-9ae5fd40-32b9-4dfd-ba7.iam.gserviceaccount.com" \
  --role="roles/iam.serviceAccountUser"
```

For production, prefer granting this role on only the specific Cloud Run runtime service account instead of project-wide.

## 6. Create a Workload Identity Pool

A Workload Identity Pool represents the collection of external identities trusted by Google Cloud.

Create the pool:

```bash
gcloud iam workload-identity-pools create lyxes-for-git-hub \
  --project=project-9ae5fd40-32b9-4dfd-ba7 \
  --location=global \
  --display-name="Lyxes GitHub Actions Pool"
```

Pool ID:

```text
lyxes-for-git-hub
```

## 7. Create the Workload Identity Provider

The provider establishes trust between Google Cloud and GitHub Actions using GitHub's OpenID Connect (OIDC) identity tokens.

Create the OIDC provider:

```bash
gcloud iam workload-identity-pools providers create-oidc lyxes-git-hub-actions-id \
  --project=project-9ae5fd40-32b9-4dfd-ba7 \
  --location=global \
  --workload-identity-pool=lyxes-for-git-hub \
  --display-name="Lyxes GitHub Actions Provider" \
  --issuer-uri="https://token.actions.githubusercontent.com/" \
  --attribute-mapping="google.subject=assertion.sub,attribute.repository_owner=assertion.repository_owner" \
  --attribute-condition="assertion.repository_owner=='lyxes-ai' && assertion.ref == 'refs/heads/dev'"
```

### Explanation

**OIDC issuer**

```text
https://token.actions.githubusercontent.com/
```

This is GitHub's OIDC identity provider.

**Attribute mapping**

```text
google.subject=assertion.sub
attribute.repository_owner=assertion.repository_owner
```

This maps GitHub's identity claims into Google Cloud attributes.

**Attribute condition**

```text
assertion.repository_owner=='lyxes-ai' &&
assertion.ref == 'refs/heads/dev'
```

This restricts authentication to:

- GitHub organization/user: `lyxes-ai`
- GitHub branch: `dev`

Only matching GitHub identities can authenticate through this provider.

## 8. Grant Workload Identity User to the Service Account

This is an important configuration step.

It allows the GitHub federated identity to impersonate the Google Cloud deployment service account and obtain temporary access tokens.

The service account must have the following IAM role:

```text
roles/iam.workloadIdentityUser
```

Grant the role:

```bash
gcloud iam service-accounts add-iam-policy-binding \
  lyxes-cloud-run-dev@project-9ae5fd40-32b9-4dfd-ba7.iam.gserviceaccount.com \
  --project=project-9ae5fd40-32b9-4dfd-ba7 \
  --role="roles/iam.workloadIdentityUser" \
  --member="principalSet://iam.googleapis.com/projects/12232653037/locations/global/workloadIdentityPools/lyxes-for-git-hub/attribute.repository_owner/lyxes-ai"
```

### Explanation

| Component              | Description                                                 |
| ---------------------- | ----------------------------------------------------------- |
| Service account        | Google Cloud identity used for deployment                   |
| Workload Identity User | Allows external identity to impersonate the service account |
| principalSet           | Identifies the trusted GitHub organization                  |
| lyxes-ai               | GitHub organization/owner                                   |

The IAM binding uses `attribute.repository_owner`, which must match the provider's attribute mapping.

## 9. Verify Workload Identity Pool

List the available pools:

```bash
gcloud iam workload-identity-pools list \
  --project=project-9ae5fd40-32b9-4dfd-ba7 \
  --location=global
```

Describe the pool:

```bash
gcloud iam workload-identity-pools describe lyxes-for-git-hub \
  --project=project-9ae5fd40-32b9-4dfd-ba7 \
  --location=global
```

## 10. Verify Workload Identity Provider

List providers:

```bash
gcloud iam workload-identity-pools providers list \
  --project=project-9ae5fd40-32b9-4dfd-ba7 \
  --location=global \
  --workload-identity-pool=lyxes-for-git-hub
```

Describe the provider:

```bash
gcloud iam workload-identity-pools providers describe lyxes-git-hub-actions-id \
  --project=project-9ae5fd40-32b9-4dfd-ba7 \
  --location=global \
  --workload-identity-pool=lyxes-for-git-hub \
  --format="yaml(attributeMapping,attributeCondition)"
```

Expected configuration:

```yaml
attributeCondition: assertion.repository_owner=='lyxes-ai' && assertion.ref == 'refs/heads/dev'

attributeMapping:
  google.subject: assertion.sub
  attribute.repository_owner: assertion.repository_owner
```

## 11. Verify Service Account IAM Binding

Check the IAM policy attached to the deployment service account:

```bash
gcloud iam service-accounts get-iam-policy \
  lyxes-cloud-run-dev@project-9ae5fd40-32b9-4dfd-ba7.iam.gserviceaccount.com \
  --format=yaml
```

Expected binding:

```yaml
bindings:
  - members:
      - principalSet://iam.googleapis.com/projects/12232653037/locations/global/workloadIdentityPools/lyxes-for-git-hub/attribute.repository_owner/lyxes-ai
    role: roles/iam.workloadIdentityUser
```

## 12. Workload Identity Provider Resource Name

The complete provider resource name is:

```text
projects/12232653037/locations/global/workloadIdentityPools/lyxes-for-git-hub/providers/lyxes-git-hub-actions-id
```

This resource name is used by GitHub Actions to identify the Google Cloud Workload Identity Provider.

## 13. Cloud Run Deployment Configuration

The GitHub Actions deployment targets the following Cloud Run service:

| Setting                    | Value                                      |
| -------------------------- | ------------------------------------------ |
| Service name               | `lyxes-agents`                             |
| Region                     | `europe-west1`                             |
| Container image            | `docker.io/vijivenkadesh/lyxes-agents:0.1` |
| Deployment service account | `lyxes-cloud-run-dev`                      |

Cloud Run deployment is performed using the authenticated Google Cloud service account.

## 14. Final Google Cloud Configuration Checklist

- [x] Google Cloud project configured.
- [x] Required Google Cloud APIs enabled.
- [x] Deployment service account created.
- [x] Cloud Run Admin permission configured.
- [x] Service Account User permission configured.
- [x] Workload Identity Pool created.
- [x] GitHub OIDC provider created.
- [x] GitHub repository owner and branch condition configured.
- [x] Provider attribute mapping configured.
- [x] Workload Identity User binding added to deployment service account.
- [x] Service account IAM binding verified.
- [ ] End-to-end GitHub Actions authentication and Cloud Run deployment verified.

## 15. Expected Deployment Flow

1. Developer pushes code to the GitHub `dev` branch.
2. GitHub Actions runs the application tests.
3. Docker image is built.
4. Docker image is pushed to Docker Hub.
5. GitHub Actions requests an OIDC token.
6. Google Cloud validates the GitHub identity through Workload Identity Federation.
7. GitHub Actions impersonates the deployment service account.
8. Google Cloud grants temporary access credentials.
9. The container image is deployed to Cloud Run.
10. Cloud Run creates a new revision.

**Security note:** Workload Identity Federation avoids storing long-lived Google Cloud service account keys in GitHub. Keep application secrets such as `OPENAI_API_KEY` in Google Secret Manager and provide access to the Cloud Run runtime service account.

---

**End of Google Cloud Workload Identity Federation Setup Documentation**
