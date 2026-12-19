# Stand-in for a real Linux VM: its own Docker engine, an SSH server and a "deploy" user (key only).
FROM docker:27-dind
RUN apk add --no-cache openssh-server bash git curl coreutils tar \
 && addgroup -S docker 2>/dev/null; adduser -D -s /bin/bash deploy \
 && addgroup deploy docker \
 && sed -i 's/^deploy:!/deploy:*/' /etc/shadow \
 && mkdir -p /opt/secops-matrix && chown deploy:deploy /opt/secops-matrix \
 && printf 'PasswordAuthentication no\nPermitRootLogin no\nAllowUsers deploy\nAllowTcpForwarding no\nX11Forwarding no\n' >> /etc/ssh/sshd_config
COPY cosign /usr/local/bin/cosign
COPY entrypoint.sh /lab-entrypoint.sh
RUN chmod 755 /usr/local/bin/cosign /lab-entrypoint.sh
ENV DOCKER_TLS_CERTDIR=""
EXPOSE 22 8081 8082 8083
ENTRYPOINT ["/lab-entrypoint.sh"]
