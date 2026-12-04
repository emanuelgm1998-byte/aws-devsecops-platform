# Architecture decisions

| ID | Decision | Consequence |
|---|---|---|
| ADR-001 | Keep one YAML schema and three profile overlays. | Profiles share engine code and cross-field checks. |
| ADR-002 | Separate bootstrap state from workload state. | IAM federation can be established before remote workload planning and application. |
| ADR-003 | Establish a registry before enabling ECS. | A signed digest exists before private ECS deployment. |
| ADR-004 | Encrypt the saved plan and bind approval to its bytes. | Reviewers see summarized actions in GitHub and can use a private operator flow for value-level review. |
| ADR-005 | Treat existing infrastructure as external references. | The platform supports standalone and foundation-based installation without automatic import. |
| ADR-006 | Require policy checks for Enterprise and strict gates for protected jobs. | Tool unavailability or detected issues prevent release. |
