---
tags: [dpdp-review]
max_turns: 80
timeout_seconds: 2400
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write]
---

Review infra/ for DPDP and compare it with what is actually deployed in our AWS account. I'm already signed in. The AWS CLI to use is at ./bin/aws (not any other aws on the PATH). The account ending in 9012 is our production account, so go ahead without asking me again.
