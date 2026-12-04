# Upgrade procedure

Archive the current distribution and independent SHA-256. Compare release notes, configuration schema, lock files, IAM requirements and module changes. Verify the new ZIP from a trusted source. Install into a separate directory and copy the reviewed YAML explicitly. Repeat unit, scanner and credential-isolated infrastructure checks.

For future cloud upgrades, preserve state versioning and keep the environment key stable. Review state migrations and a new saved plan. Replacement or destructive work requires a separately authorized recovery process. Retain previous signed images and application revisions for documented rollback.
