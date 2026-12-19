# Runs as a one-shot Job (K8s) / init service (compose) BEFORE the APIs roll out.
FROM flyway/flyway:12-alpine
USER root
# Base images lag behind Alpine security fixes; pull them at build time so the image scan gate passes.
RUN apk upgrade --no-cache
COPY migrations /flyway/sql
# Flyway only reads the SQL files and talks to Postgres, so it does not need root (SonarQube docker:S6471).
USER 10001
ENTRYPOINT ["flyway", "-connectRetries=30", "migrate"]
