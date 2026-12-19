# Lab Jenkins: pinned core + plugins, Docker CLI (talks to the separate "docker" engine), scanner wrappers.
FROM jenkins/jenkins:2.541.3-lts-jdk17
USER root
COPY --from=docker:27-cli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker:27-cli /usr/local/libexec/docker/cli-plugins/ /usr/local/libexec/docker/cli-plugins/
RUN apt-get update && apt-get install -y --no-install-recommends openssh-client python3 \
 && rm -rf /var/lib/apt/lists/*
COPY plugins.txt /usr/share/jenkins/ref/plugins.txt
RUN jenkins-plugin-cli --plugin-file /usr/share/jenkins/ref/plugins.txt
# Scanners run as pinned containers through small wrappers, so the pipeline calls plain "trivy", "gitleaks", ...
COPY bin/ /usr/local/bin/
RUN chmod 755 /usr/local/bin/lab-tool /usr/local/bin/trivy /usr/local/bin/gitleaks /usr/local/bin/semgrep /usr/local/bin/syft /usr/local/bin/cosign \
 && mkdir -p /root/.ssh && printf 'Host forgejo dev-server\n  StrictHostKeyChecking accept-new\n' > /root/.ssh/config \
 && chmod 600 /root/.ssh/config && git config --system --add safe.directory '*'
