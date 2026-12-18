// Writes the new image tag into the SEPARATE deployment repo (dev overlay only).
// Promotion to staging/prod is done by the deploy repo's own pipeline, never by app pipelines.
def call(String deployRepo, String branch, String overlay, String service, String image, String tag) {
  sshagent(credentials: ['deploy-repo-ssh']) {
    sh """
      set -e
      rm -rf .deploy && git clone --depth 1 -b ${branch} ${deployRepo} .deploy
      cd .deploy/${overlay}
      kustomize edit set image ${service}=${image}:${tag}
      cd ../..
      git config user.name  'jenkins-ci'
      git config user.email 'jenkins@example.com'
      git add -A
      git diff --cached --quiet && { echo 'no change'; exit 0; }
      git commit -m 'ci(${service}): ${tag} -> dev [skip ci]'
      git pull --rebase origin ${branch} && git push origin ${branch}
    """
  }
}
