# Linux Kernel QEMU Bug Benchmark - Oracle (Ground Truth)

Confidential ground-truth fix database and evaluation harness for `linux-qemu-bug-benchmark`.

## Security Isolation Warning
**DO NOT expose this repository to autonomous agents (Claude Code, OpenCode, Fix-Agent) during evaluation.**
This repository contains the upstream Linux kernel fix patches, author commit messages, and modified functions.

## Key Metrics
- **Total Cases**: 238
- **Ground-Truth Patches**: 238 (100% complete)
- **Upstream Commit Provenance**: Included for all 238 bugs (git.kernel.org links, commit SHAs, commit messages).

## Directory Structure
```text
linux-qemu-bug-benchmark-oracle/
├── README.md               # Oracle security guidelines and evaluation instructions
├── oracle.json             # Complete metadata of all 238 cases with upstream fixes
├── scripts/
│   └── evaluate_patch.py   # Patch localization and overlap scoring tool
└── patches/
    ├── case-001-f07cf3e7df6d.patch
    ├── case-002-e06231662952.patch
    └── ... (238 patches)
```

## Oracle Schema (`oracle.json`)
```json
{
  "index": 1,
  "case_id": "case-001-f07cf3e7df6d",
  "bug_id": "f07cf3e7df6d272b92ccdabfeef07ae06c014ca5",
  "title": "possible deadlock in jbd2_log_wait_commit",
  "subsystems": ["ext4", "fs"],
  "crash_commit": "e492250d5252635b6c97d52eddf2792ec26f1ec1",
  "parent_of_fix_commit": "e492250d5252635b6c97d52eddf2792ec26f1ec1",
  "fix_commits": [
    {
      "title": "ext4: Fix deadlock during directory rename",
      "link": "https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/commit/?id=3c92792da8506a295afb6d032b4476e46f979725",
      "hashValue": "3c92792da8506a295afb6d032b4476e46f979725",
      "repo": "git://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git",
      "branch": "master"
    }
  ],
  "patch_file": "patches/case-001-f07cf3e7df6d.patch",
  "patch_sha256": "...",
  "modified_files": ["fs/ext4/namei.c"],
  "modified_functions": ["ext4_rename"],
  "patch_message": "ext4: Fix deadlock during directory rename\n..."
}
```

## Evaluation Protocol
### Evaluating an Agent-Emitted Patch
```bash
python3 scripts/evaluate_patch.py \
  --candidate /path/to/agent_candidate.patch \
  --case-id case-001-f07cf3e7df6d
```
Outputs Precision, Recall, and F1 score for:
1. **File Localization**: Did the agent modify the correct C files?
2. **Function Localization**: Did the agent patch the buggy function?
