---
artifact_type: target_profile
artifact_id: {{artifact_id}}
program_id: {{program_id}}
target_id: {{target_id}}
session_id: n/a
finding_id: n/a
submission_id: n/a
status: draft
created_at: {{created_at}}
updated_at: {{updated_at}}
owner: {{owner}}
tags: {{tags}}
title: {{title}}
target_url: {{target_url}}
deployment_type: unknown
---

# Target Profile: {{title}}

## Target Snapshot
- Target ID: `{{target_id}}`
- Program ID: `{{program_id}}`
- Primary URL: `{{target_url}}`

## Environment and Deployment
- Deployment type:
- Version:
- Auth model:
- Exposed products (Jira Core/JSM/Confluence integration):

## Attack Surface Checklist
- [ ] `/rest/api/2/serverInfo`
- [ ] `/rest/nativemobile/1.0/batch`
- [ ] `/secure/*`
- [ ] `/servicedesk/customer/*`
- [ ] Plugin-specific endpoints

## High-Value Jira Flows
- Authentication and account lifecycle
- Service desk signup/invite flows
- Admin workflows and plugin actions

## CVE and Research Alignment
- Relevant CVEs:
- Known exploit chains:
- Required prerequisites:

## Testing Notes
- Session links:
- Open hypotheses:
