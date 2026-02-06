SHELL := /bin/bash
SCF := ./scaffold
PLATFORM ?= hackerone
TARGET_URL ?= https://target.example
SEVERITY ?= tbd
CWE ?= CWE-TBD

.PHONY: init validate stats
.PHONY: new-program new-target start-session new-finding prepare-submission new-postmortem

init:
	$(SCF) init

validate:
	$(SCF) validate --show-failures

stats:
	$(SCF) stats

new-program:
	@test -n "$(PROGRAM_ID)" || (echo "PROGRAM_ID is required"; exit 1)
	$(SCF) new-program --program-id "$(PROGRAM_ID)" --program-name "$(PROGRAM_NAME)" --platform "$(PLATFORM)"

new-target:
	@test -n "$(PROGRAM_ID)" || (echo "PROGRAM_ID is required"; exit 1)
	@test -n "$(TARGET_ID)" || (echo "TARGET_ID is required"; exit 1)
	$(SCF) new-target --program-id "$(PROGRAM_ID)" --target-id "$(TARGET_ID)" --target-name "$(TARGET_NAME)" --target-url "$(TARGET_URL)"

start-session:
	@test -n "$(PROGRAM_ID)" || (echo "PROGRAM_ID is required"; exit 1)
	@test -n "$(TARGET_ID)" || (echo "TARGET_ID is required"; exit 1)
	@test -n "$(TITLE)" || (echo "TITLE is required"; exit 1)
	$(SCF) start-session --program-id "$(PROGRAM_ID)" --target-id "$(TARGET_ID)" --title "$(TITLE)" --session-id "$(SESSION_ID)"

new-finding:
	@test -n "$(PROGRAM_ID)" || (echo "PROGRAM_ID is required"; exit 1)
	@test -n "$(TARGET_ID)" || (echo "TARGET_ID is required"; exit 1)
	@test -n "$(SESSION_ID)" || (echo "SESSION_ID is required"; exit 1)
	@test -n "$(TITLE)" || (echo "TITLE is required"; exit 1)
	$(SCF) new-finding --program-id "$(PROGRAM_ID)" --target-id "$(TARGET_ID)" --session-id "$(SESSION_ID)" --title "$(TITLE)" --finding-id "$(FINDING_ID)" --severity "$(SEVERITY)" --cwe "$(CWE)"

prepare-submission:
	@test -n "$(PROGRAM_ID)" || (echo "PROGRAM_ID is required"; exit 1)
	@test -n "$(TARGET_ID)" || (echo "TARGET_ID is required"; exit 1)
	@test -n "$(FINDING_ID)" || (echo "FINDING_ID is required"; exit 1)
	$(SCF) prepare-submission --program-id "$(PROGRAM_ID)" --target-id "$(TARGET_ID)" --finding-id "$(FINDING_ID)" --session-id "$(SESSION_ID)" --submission-id "$(SUBMISSION_ID)" --title "$(TITLE)" --severity "$(SEVERITY)"

new-postmortem:
	@test -n "$(PROGRAM_ID)" || (echo "PROGRAM_ID is required"; exit 1)
	@test -n "$(TARGET_ID)" || (echo "TARGET_ID is required"; exit 1)
	@test -n "$(SESSION_ID)" || (echo "SESSION_ID is required"; exit 1)
	@test -n "$(TITLE)" || (echo "TITLE is required"; exit 1)
	$(SCF) new-postmortem --program-id "$(PROGRAM_ID)" --target-id "$(TARGET_ID)" --session-id "$(SESSION_ID)" --title "$(TITLE)" --finding-id "$(FINDING_ID)" --submission-id "$(SUBMISSION_ID)" --postmortem-id "$(POSTMORTEM_ID)"
