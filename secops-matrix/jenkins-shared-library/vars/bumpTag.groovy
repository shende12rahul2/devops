// Writes the new image tag into the SEPARATE deploy repo (dev env file only) and returns.
// Key naming rule: service 'node-api' -> NODE_API_TAG, 'db-migrations' -> DB_MIGRATIONS_TAG.
def call(String deployRepo, String branch, String envName, String service, String tag) {
  def key = service.toUpperCase().replace('-', '_') + '_TAG'
  sshagent(credentials: ['deploy-repo-ssh']) {
    sh """
      set -e
      rm -rf .deploy && git clone --depth 1 -b ${branch} ${deployRepo} .deploy
      cd .deploy
      grep -q '^${key}=' envs/${envName}.env || { echo 'unknown key ${key}'; exit 1; }
      sed -i 's/^${key}=.*/${key}=${tag}/' envs/${envName}.env
      git config user.name  'jenkins-ci'
      git config user.email 'jenkins@example.com'
      git add -A
      git diff --cached --quiet && { echo 'no change'; exit 0; }
      git commit -m 'ci(${service}): ${tag} -> ${envName}'
      git pull --rebase origin ${branch} && git push origin ${branch}
    """
  }
}
