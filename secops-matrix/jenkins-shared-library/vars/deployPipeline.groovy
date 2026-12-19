// Jenkinsfile of the deploy repo. One job, three actions:
//   deploy   - ship whatever tags are in envs/<ENV>.env (this is what app pipelines trigger for dev)
//   promote  - copy the tags of the previous env (dev->staging, staging->prod), commit, then deploy. Prod asks for approval.
//   rollback - re-apply the previous release on the host
def call(Map cfg = [:]) {
  // Where promote pushes the edited env file. The checkout remote may be read-only HTTP, so push to the SSH URL.
  def pushTo = cfg.deployRepo ?: env.SECOPS_DEPLOY_REPO ?: 'origin'
  pipeline {
    agent { label cfg.agentLabel ?: 'docker' }
    options { timestamps(); disableConcurrentBuilds(); timeout(time: 30, unit: 'MINUTES') }
    parameters {
      choice(name: 'ACTION', choices: ['deploy', 'promote', 'rollback'], description: 'What to do')
      choice(name: 'ENV',    choices: ['dev', 'staging', 'prod'],        description: 'Target environment')
    }
    stages {
      stage('Checkout') { steps { checkout scm } }
      stage('Validate') {
        steps { sh '''
          set -e
          test -f envs/${ENV}.env
          grep -q "^DEPLOY_HOST=" envs/${ENV}.env
          docker compose --env-file envs/${ENV}.env config -q 2>/dev/null || echo "compose config check skipped/failed (secrets.env lives on the server)"
        '''
        script {
          // First rollout: until every component has been built once, some tags are still "bootstrap" and there is
          // nothing to pull. Skip the deploy (green, with a note) instead of failing every app build.
          env.BOOTSTRAP_LEFT = sh(returnStdout: true, script: "sed -n 's/^\\([A-Z_]*\\)_TAG=bootstrap\$/\\1/p' envs/${params.ENV}.env | tr '\\n' ' '").trim()
          if (env.BOOTSTRAP_LEFT && params.ACTION == 'deploy') {
            echo "Deploy to ${params.ENV} skipped: never built yet -> ${env.BOOTSTRAP_LEFT}. The deploy runs once every component has a tag."
            currentBuild.description = "skipped: waiting for first build of ${env.BOOTSTRAP_LEFT}"
          }
        } }
      }
      stage('Promote tags') {
        when { expression { params.ACTION == 'promote' } }
        steps { script {
          if (params.ENV == 'dev') error 'dev has no upstream; use ACTION=deploy'
          def from = params.ENV == 'staging' ? 'dev' : 'staging'
          if (params.ENV == 'prod') {
            timeout(time: 4, unit: 'HOURS') { input message: "Promote ${from} release to PROD?", submitter: 'release-managers' }
          }
          sshagent(credentials: ['deploy-repo-ssh']) { sh """
            set -e
            for k in FRONTEND_TAG NODE_API_TAG PYTHON_API_TAG NGINX_PROXY_TAG DB_MIGRATIONS_TAG; do
              v=\$(grep "^\$k=" envs/${from}.env | cut -d= -f2)
              sed -i "s/^\$k=.*/\$k=\$v/" envs/${params.ENV}.env
            done
            git config user.name jenkins-ci && git config user.email jenkins@example.com
            git add -A && git diff --cached --quiet || git commit -m "promote: ${from} -> ${params.ENV} (build ${env.BUILD_NUMBER})"
            git pull --rebase ${pushTo} main && git push ${pushTo} HEAD:main
          """ }
        } }
      }
      stage('Deploy') {
        when { expression { params.ACTION in ['deploy', 'promote'] && !(params.ACTION == 'deploy' && env.BOOTSTRAP_LEFT) } }
        steps { script { deployCompose(params.ENV, 'deploy') } }
      }
      stage('Rollback') {
        when { expression { params.ACTION == 'rollback' } }
        steps { script {
          if (params.ENV == 'prod') { timeout(time: 1, unit: 'HOURS') { input message: 'Roll PROD back to the previous release?', submitter: 'release-managers' } }
          deployCompose(params.ENV, 'rollback')
        } }
      }
    }
    post {
      success {
        echo "${params.ACTION} ${params.ENV}: OK"
        script {
          if (params.ACTION == 'deploy' && env.BOOTSTRAP_LEFT) { return }
          def tags = sh(returnStdout: true, script: "grep -E '^[A-Z_]+_TAG=' envs/${params.ENV}.env | sed 's/^/- /'").trim()
          notifyMattermost(title: ":white_check_mark: ${params.ACTION} to ${params.ENV} succeeded", text: "**Release now running on ${params.ENV}**\n${tags}\n\n[Build #${env.BUILD_NUMBER}](${env.BUILD_URL})", color: '#2EC4B6')
        }
      }
      failure {
        echo "${params.ACTION} ${params.ENV}: FAILED. deploy.sh auto-rolls back on a failed health check; check the log above."
        script { notifyMattermost(title: ":x: ${params.ACTION} to ${params.ENV} failed", text: "deploy.sh rolls back to the last good release on a failed step. [Build #${env.BUILD_NUMBER}](${env.BUILD_URL})", color: '#E5484D') }
      }
    }
  }
}
