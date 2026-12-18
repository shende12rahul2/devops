# Runs as a one-shot Job (K8s) / init service (compose) BEFORE the APIs roll out.
FROM flyway/flyway:10-alpine
COPY migrations /flyway/sql
ENTRYPOINT ["flyway", "-connectRetries=30", "migrate"]
