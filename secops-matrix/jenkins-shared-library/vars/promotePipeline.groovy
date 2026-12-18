// Used ONLY by the deployment repo. Copies a tested image tag from one overlay to the next.
def call(Map cfg = [:]) {
  pipeline {
    agent { label 'docker' }
    parameters {
      choice(name: 'SERVICE', choices: ['frontend','node-api','python-api','nginx-proxy','db-migrations'], description: 'Service to promote')
      choice(name: 'FROM_ENV', choices: ['dev','staging'])
      choice(name: 'TO_ENV',   choices: ['staging','prod'])
    }
    stages {
      stage('Guard') { steps { script { if (params.FROM_ENV == params.TO_ENV) error 'FROM and TO must differ' } } }
      stage('Read tag') {
        steps { script {
          env.TAG = sh(returnStdout: true, script: "cd overlays/${params.FROM_ENV} && kustomize build . | grep -o 'secops-matrix/${params.SERVICE}:[^\" ]*' | head -1 | cut -d: -f2").trim()
          if (!env.TAG) error "No tag found for ${params.SERVICE} in ${params.FROM_ENV}"
          echo "Promoting ${params.SERVICE}:${env.TAG}"
        } }
      }
      stage('Verify signature') { steps { sh "cosign verify --key cosign.pub registry.example.com/secops-matrix/${params.SERVICE}:${env.TAG}" } }
      stage('Approval') { when { expression { params.TO_ENV == 'prod' } }
        steps { timeout(time: 4, unit: 'HOURS') { input message: "Promote ${params.SERVICE}:${env.TAG} to PROD?", submitter: 'release-managers' } } }
      stage('Bump + validate') {
        steps { sh """
          cd overlays/${params.TO_ENV} && kustomize edit set image ${params.SERVICE}=registry.example.com/secops-matrix/${params.SERVICE}:${env.TAG}
          cd ../.. && kustomize build overlays/${params.TO_ENV} | kubeconform -strict -summary -ignore-missing-schemas
        """ }
      }
      stage('Commit') {
        steps { sshagent(credentials: ['deploy-repo-ssh']) { sh """
          git config user.name jenkins-ci && git config user.email jenkins@example.com
          git add -A && git commit -m 'promote(${params.SERVICE}): ${env.TAG} ${params.FROM_ENV}->${params.TO_ENV}' && git push origin HEAD:main
        """ } }
      }
    }
  }
}
