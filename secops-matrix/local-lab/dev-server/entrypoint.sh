#!/bin/sh
set -e
install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
install -m 600 -o deploy -g deploy /run/secrets/deploy_key.pub /home/deploy/.ssh/authorized_keys
chown deploy:deploy /opt/secops-matrix
ssh-keygen -A >/dev/null
/usr/sbin/sshd -e
# Local Docker engine only (no TCP port). The lab registry is plain HTTP, so it is listed as insecure. LAB-ONLY.
exec dockerd-entrypoint.sh dockerd --host=unix:///var/run/docker.sock --group docker --insecure-registry registry:5000
