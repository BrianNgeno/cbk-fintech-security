# CBK-Regulated FinTech: Multi-Account, Automated, Self-Healing Security Platform on AWS

An enterprise-grade, zero-trust AWS cloud foundation designed for a Nairobi-based fintech regulated by the Central Bank of Kenya (CBK). This platform enforces multi-account governance, keyless OIDC CI/CD, automated incident response, continuous compliance remediation, edge WAF protection, and full-stack KMS/ACM encryption.

---

## Architecture Diagram Sketch

```text
+-----------------------------------------------------------------------------------+
|                          AWS Organizations (Root)                                 |
|  +-----------------------+  +-----------------------+  +-----------------------+  |
|  |     Security OU       |  |    Production OU      |  |    Development OU     |  |
|  | - Centralized Logging |  | - SCP: Deny           |  | - Sandbox / Testing   |  |
|  |   (Org CloudTrail S3) |  |   ec2:TerminateInstances |                       |  |
|  | - Security Hub        |  |   cloudtrail:StopLogging |                       |  |
|  +-----------------------+  +-----------------------+  +-----------------------+  |
+-----------------------------------------------------------------------------------+
                                         |
         +-------------------------------+-------------------------------+
         |                               |                               |
         v                               v                               v
+-------------------+         +---------------------+         +---------------------+
|   Identity & CI/CD|         |  Edge & App Layer   |         |  Data Protection    |
|-------------------|         |---------------------|         |---------------------|
| GitHub Actions    |         | Internet            |         | KMS CMK (Auto-Rot)  |
| (OIDC Token)      |         |   |                 |         | - S3 Buckets        |
|   |               |         |   v                 |         | - CloudWatch Logs   |
|   v               |         | AWS WAFv2           |         | - Secrets Manager   |
| IAM OIDC Provider |         | (Common + RateRule) |         |                     |
|   |               |         |   |                 |         | ACM Public Cert     |
|   v               |         |   v                 |         | - ALB HTTPS :443    |
| GitHubActionsRole |         | ALB (HTTP->HTTPS)   |         | - HTTP :80 -> 301   |
| DevOpsEngineer    |         |   |                 |         +---------------------+
| (+ S3 Boundary)   |         |   v                 |
+-------------------+         | EC2 App (:8080)     |
                              +---------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                  Automated Detection, Compliance & Self-Healing                   |
|                                                                                   |
|  GuardDuty (High >= 7.0) --> EventBridge --> Step Functions --> Lambda            |
|                                                                  |                |
|                                        +-------------------------+--------------+ |
|                                        v                         v
```
# Repository Structure
cbk-fintech-security/
├── policies/
│   ├── prod-scp.json
│   ├── devops-permission-boundary.json
│   └── github-oidc-trust-policy.json
├── automation/
│   ├── lambda_incident_responder.py
│   └── step-functions-incident-response.asl.json
├── cloudformation/
│   └── s3-sse-remediation.yaml
├── app/
│   ├── app.py
│   └── Dockerfile
├── .github/workflows/
│   └── deploy-fintech-app.yml
├── evidence/
│   └── (screenshots and CLI output logs)
└── README.md


# CBK-Regulated FinTech: Multi-Account, Automated, Self-Healing Security Platform on AWS

A complete, chronological AWS DevOps guide for building a multi-account, zero-trust, self-healing security platform for a Nairobi-based fintech regulated by the Central Bank of Kenya (CBK).

---

## Step 0: Prerequisites & Local Setup

### 0.1 AWS Accounts, Billing, and Region Awareness
* **Prerequisites:**
  * A **Management (Root) AWS Account** with an active payment method and **AWS Budgets** billing alerts enabled.
  * Member accounts (or accounts created in AWS Organizations) for **Security/Logging**, **Production**, and **Development**.
  * **Default Region:** Use **US East (N. Virginia) `us-east-1`** in the top-right corner of the AWS Console.
* **Console Setup:**
  1. Confirm the top-right region is **`N. Virginia` (`us-east-1`)**.
  2. Search **`Billing and Cost Management`** in the top search bar → click **Billing and Cost Management**.
  3. In the left menu, click **Budgets** → **Create budget** → **Cost budget** → set a monthly threshold (e.g., `$10` USD) and enter your email → click **Create budget**.
* **What this does:** Creates a cost alert that notifies you when AWS spend approaches your limit.
* **Why we need it:** Prevents surprise charges while testing load balancers, logging, and security services.
* **Check it worked:** Your budget appears under **Billing and Cost Management → Budgets** with status **OK**.

### 0.2 Local Tools & Project Folder
* **Prerequisites:**
  * **AWS CLI v2**, **Git** (with a **GitHub account**), and **Python 3.11+**.
  * Project folder `cbk-fintech-security` with subfolders `policies/`, `automation/`, `cloudformation/`, `app/`, and `.github/workflows/`.
* **Setup:**
  1. Run `aws --version`, `git --version`, and `python3 --version` (or `python --version`) in your terminal; install any missing tool and restart the terminal.
  2. Create the directory layout:
     ```text
     cbk-fintech-security/
     ├── policies/
     ├── automation/
     ├── cloudformation/
     ├── app/
     └── .github/workflows/
     ```
* **What this does:** Confirms CLI/Git/Python availability and organizes infrastructure, policies, app code, and CI/CD files.
* **Why we need it:** Keeps infrastructure reproducible in version control alongside console verification.
* **Check it worked:** Version commands print installed versions and all project folders exist.

---

## Step 1: Multi-Account AWS Foundation (Governance Layer)

### 1.1 Enable AWS Organizations (All Features) and Create OUs
1. Confirm top-right region is **`N. Virginia` (`us-east-1`)**.
2. Search **`AWS Organizations`** in the top search bar → click **AWS Organizations**.
3. Click **Create an organization** (enables **All features**).
4. In the left menu, click **AWS accounts** → select **Root** → **Actions** → **Create an organizational unit** and create:
   * `Security`
   * `Production`
   * `Development`
5. Create or move member accounts into those OUs via **Create an AWS account** or **Actions → Move**.
* **What this does:** Sets up full AWS Organizations governance and separates `Security`, `Production`, and `Development` into Organizational Units (OUs).
* **Why we need it:** Isolates blast radius across environments for CBK-regulated workloads.
* **Check it worked:** `Security`, `Production`, and `Development` appear under **Root**, and **All features** is enabled.

### 1.2 Create and Attach the Production Service Control Policy (SCP)
Save `policies/prod-scp.json`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DenyDestructiveEC2AndCloudTrailInProd",
      "Effect": "Deny",
      "Action": [
        "ec2:TerminateInstances",
        "cloudtrail:StopLogging"
      ],
      "Resource": "*"
    }
  ]
}
```
## Step-by-Step Implementation & Evidence Log

### 1. Multi-Account AWS Foundation (Governance Layer)
* **AWS Organizations:** Enabled with **All features**; OUs created under `Root` (`Security`, `Production`, `Development`).
* **Production SCP (`FinTech-Prod-Guardrails`):** Blocks `ec2:TerminateInstances` and `cloudtrail:StopLogging` across the `Production` OU.
* **Organization CloudTrail:** Centralized trail (`fintech-org-audit-trail`) delivering management events to the Security/Logging S3 bucket.
* **Evidence:**
  * [ ] `evidence/01-org-structure.png` — AWS Organizations OU hierarchy
  * [ ] `evidence/01-scp-denied.png` — `AccessDenied` (`ExplicitDeny in SCP`) screenshot/log
  * [ ] `evidence/01-cloudtrail-centralized.png` — Centralized S3 bucket showing `AWSLogs/o-...`

### 2. Identity & Access Management (Zero-Trust Layer)
* **Permission Boundary (`FinTech-S3-Destruction-Boundary`):** Attached to `DevOpsEngineer` role to block `s3:DeleteBucket`, `s3:DeleteBucketPolicy`, `s3:DeleteObject`, and `s3:DeleteObjectVersion`.
* **GitHub OIDC Federation:** Configured `token.actions.githubusercontent.com` in IAM and restricted `GitHubActionsDeployRole` trust policy to `repo:BrianNgeno/cbk-fintech-security:ref:refs/heads/main`.
* **Evidence:**
  * [ ] `evidence/02-boundary-denied.png` — Proof of blocked S3 delete action
  * [ ] `evidence/02-oidc-trust.json` — Verified OIDC trust policy
  * [ ] `evidence/02-github-actions-log.txt` — Successful keyless OIDC workflow run

### 3. Automated Incident Response (Detection & Reaction Layer)
* **Pipeline:** `GuardDuty (High >= 7.0)` → `EventBridge` → `Step Functions (fintech-guardduty-response-workflow)` → `Lambda (fintech-guardduty-incident-responder)` → `S3 Evidence` + `SNS Alert` + `EC2 Quarantine SG & Tag`.
* **Evidence:**
  * [ ] `evidence/03-step-functions-execution.png` — Succeeded state machine execution
  * [ ] `evidence/03-sns-alert.png` — Critical GuardDuty email notification
  * [ ] `evidence/03-ec2-isolated.png` — EC2 instance attached to `fintech-ec2-quarantine-sg` with tag `SecurityStatus=Isolated`

### 4. Continuous Compliance & Security Aggregation (Monitoring Layer)
* **AWS Config:** Enabled with rule `s3-bucket-server-side-encryption-enabled` and automatic remediation (`AWS-EnableS3Encryption` via `FinTech-Config-S3-Remediation-Role`).
* **Security Hub:** Enabled with AWS Foundational Security Best Practices, integrating GuardDuty, Config, and Inspector, forwarding `HIGH`/`CRITICAL` findings to SNS via EventBridge.
* **Evidence:**
  * [ ] `evidence/04-config-dashboard.png` — Config rule compliance dashboard
  * [ ] `evidence/04-config-remediation.png` — Auto-remediation execution proof
  * [ ] `evidence/04-security-hub-findings.png` — Aggregated Security Hub findings
  * [ ] `evidence/04-security-hub-sns.png` — High/Critical SNS alert

### 5. Application Security (Edge Protection Layer)
* **Compute & Load Balancing:** Flask/Gunicorn sample app (`:8080`) behind `fintech-public-alb`.
* **AWS WAFv2 (`fintech-alb-web-acl`):** Attached to ALB with `AWSManagedRulesCommonRuleSet`, `RateLimit100Per5Min` (100 req/5min/IP), and logging to `aws-waf-logs-fintech-alb`.
* **Evidence:**
  * [ ] `evidence/05-waf-rules.png` — Web ACL rule configuration
  * [ ] `evidence/05-waf-blocked.png` — WAF sampled blocked requests
  * [ ] `evidence/05-attack-curl-logs.txt` — `HTTP 403` outputs for SQLi, XSS, and rate-limit tests

### 6. Full-Stack Encryption (Data Protection Layer)
* **KMS CMK (`alias/fintech-master-cmk`):** Symmetric key with automatic annual rotation enabled; encrypts S3 buckets, CloudWatch Logs, and Secrets Manager (`fintech/prod/app-secrets`).
* **ACM & ALB HTTPS:** Public TLS certificate attached to ALB `:443` listener with `:80` → `:443` (`HTTP_301`) redirect.
* **Evidence:**
  * [ ] `evidence/06-s3-kms-metadata.png` — S3 object metadata showing `aws:kms`
  * [ ] `evidence/06-alb-https-listener.png` — ALB HTTPS `:443` and HTTP `:80` redirect rules
  * [ ] `evidence/06-browser-cert.png` — Valid HTTPS certificate in browser

---

## Attack Simulation & Validation Summary

| Scenario | Test Action | Automation Triggered | Verified Outcome |
| :--- | :--- | :--- | :--- |
| **1. Misconfigured S3** | Created unencrypted S3 bucket | Config Rule + SSM `AWS-EnableS3Encryption` | Bucket auto-encrypted; Security Hub finding cleared |
| **2. Malicious Activity** | Generated GuardDuty High sample finding | EventBridge → Step Functions → Lambda | Finding logged to S3, SNS email sent, EC2 isolated |
| **3. CI/CD Abuse** | Assumed role from unauthorized branch/repo | IAM OIDC Trust Policy (`sub` claim check) | Rejected with `sts:AssumeRoleWithWebIdentity` `AccessDenied` |
| **4. App Attack** | Sent SQLi, XSS, and 120+ rapid requests | AWS WAFv2 (`CommonRuleSet` + `RateLimit100Per5Min`) | Blocked with `HTTP 403 Forbidden`; logged to CloudWatch |