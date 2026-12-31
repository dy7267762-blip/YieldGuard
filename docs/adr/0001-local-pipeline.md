# 0001 · Local batch processing

**Accepted.** The full input fits comfortably in a single local batch. Use pandas and Parquet with a parameterized Compose runner. Preserve both raw files and generate tables from a single cleaned snapshot. A Databricks Delta job would add remote credentials, quotas and a second execution path. The local design is easier to reproduce but has no distributed scheduling or time travel. Replacing the snapshot in a transaction prevents duplicate dashboard rows.
