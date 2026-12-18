// Deploys envs/<env>.env to its DEPLOY_HOST over SSH (scripts/remote-deploy.sh). Same script an engineer runs by hand.
def call(String envName, String action = 'deploy') {
  sshagent(credentials: ['deploy-ssh']) {
    sh "./scripts/remote-deploy.sh ${envName} ${action == 'rollback' ? 'rollback' : ''}"
  }
}
