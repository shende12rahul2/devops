#!/bin/sh
# Forgejo Actions runner for the pre-merge workflow. Registered offline with a shared secret (lab.sh registers the
# same secret on the Forgejo side). Jobs run as containers on the lab's build engine ("docker").
set -e
cd /data
if [ ! -f .runner ]; then
  forgejo-runner create-runner-file --instance http://forgejo:3000 --name lab-runner --secret "$(cat /run/secrets/runner_secret)"
fi
exec forgejo-runner daemon --config /lab/config.yml
