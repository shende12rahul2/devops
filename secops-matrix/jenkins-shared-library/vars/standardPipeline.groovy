// Reusable CI pipeline. Every app repo calls this from a 3-line Jenkinsfile.
// Usage:
//   @Library('secops-shared-lib@v1') _
//   standardPipeline(name: 'node-api', type: 'node')
def call(Map cfg = [:]) {
  def c = [
    name        : null,                       // required: service name == image name
    type        : null,                       // required: node | react | python | nginx | db
    registry    : 'registry.example.com/secops-matrix',
    deployRepo  : 'git@github.com:acme/secops-matrix-deploy.git',
    deployBranch: 'main',
    deployJob   : 'secops-matrix-deploy/main',   // Jenkins job that deploys (deployPipeline)
    autoDeployEnv: 'dev',                         // staging/prod only via the deploy job's promote action
    testCmd     : '',                         // optional override of the default test command
    trivySeverity: 'HIGH,CRITICAL',
    failOnVuln  : true,    // false = report HIGH findings only (time-boxed exception, not a permanent setting)
    blockCritical: true,   // even when failOnVuln is false, a CRITICAL finding that has a fix still fails the build
    semgrepConfig: 'p/ci', // pinned rule pack; never 'auto' (non-deterministic, needs metrics upload)
    preCommitVersion: '4.0.1',
    agentLabel  : 'docker',
    preCommit   : false,   // true = run the pre-commit hooks on Jenkins too (fallback when Forgejo Actions is not available)
    licenseScan : true,    // dependency licence policy (report-only unless failOnLicense)
    failOnLicense: false,
    iacScan     : true,    // Dockerfile + config misconfiguration (hadolint, trivy config)
    osvScan     : true,    // second SCA opinion from OSV-Scanner
    dastUrl     : '',      // e.g. 'http://dev-host:8081'; empty = skip. ZAP baseline runs after the dev deploy
    failOnDast  : false,
    hadolintImage: 'hadolint/hadolint:v2.12.0',
    osvImage    : 'ghcr.io/google/osv-scanner:v1.9.2',
    zapImage    : 'ghcr.io/zaproxy/zaproxy:2.16.0'   // pinned: never ':stable' or ':latest'
  ] + cfg
  if (!c.name || !c.type) { error 'standardPipeline: "name" and "type" are required' }

  // Vulnerability gate. Accepted risks go in the repo's .trivyignore, one CVE per line with a reason and an expiry date.
  def vulnScan = { String target ->
    def base = "trivy ${target} --scanners vuln --ignore-unfixed --no-progress"
    c.failOnVuln ? "${base} --severity ${c.trivySeverity} --exit-code 1" :
      "${base} --severity ${c.trivySeverity} --exit-code 0" + (c.blockCritical ? " && ${base} --severity CRITICAL --exit-code 1 --quiet" : '')
  }
  def fsScanCmd  = vulnScan('fs .')
  def imgScanCmd = vulnScan('image "$IMAGE:$IMAGE_TAG"')

  pipeline {
    agent { label c.agentLabel }
    options { timestamps(); timeout(time: 30, unit: 'MINUTES'); disableConcurrentBuilds(); buildDiscarder(logRotator(numToKeepStr: '30')) }
    environment {
      IMAGE_TAG = "${env.GIT_COMMIT?.take(8) ?: 'local'}-${env.BUILD_NUMBER}"
      IMAGE     = "${c.registry}/${c.name}"
    }
    stages {
      stage('Checkout')       { steps { checkout scm; script { currentBuild.displayName = "#${env.BUILD_NUMBER} ${env.IMAGE_TAG}" } } }
      stage('Pre-commit hooks') {
        when { expression { c.preCommit && fileExists('.pre-commit-config.yaml') } }
        steps { sh "pip install --quiet --user pre-commit==${c.preCommitVersion} && ~/.local/bin/pre-commit run --all-files --show-diff-on-failure" }
      }
      stage('Secrets scan')   { steps { sh 'gitleaks detect --source . --no-banner --redact --exit-code 1' } }
      stage('Test')           { steps { script { langTest(c.type, c.testCmd) } } }
      stage('Security: source') {
        parallel {
          stage('SAST (Semgrep)') { steps { sh "semgrep scan --config ${c.semgrepConfig} --metrics=off --error --quiet ." } }
          stage('SCA (Trivy)')    { steps { sh fsScanCmd } }
          stage('SCA (OSV)') {
            when { expression { c.osvScan } }
            steps { sh "mkdir -p reports; docker run --rm -v \"\$PWD\":/src ${c.osvImage} scan source -r /src --format table > reports/osv.txt; rc=\$?; cat reports/osv.txt; [ \$rc -eq 0 ] || ${c.failOnVuln ? 'exit 1' : 'true'}" }
          }
          stage('Licences') {
            when { expression { c.licenseScan } }
            steps { sh "trivy fs --scanners license --severity HIGH,CRITICAL --exit-code ${c.failOnLicense ? 1 : 0} --no-progress ." }
          }
          stage('IaC + Dockerfile') {
            when { expression { c.iacScan && fileExists('Dockerfile') } }
            steps {
              sh "docker run --rm -i ${c.hadolintImage} hadolint --failure-threshold error - < Dockerfile"
              sh "trivy config --severity HIGH,CRITICAL --exit-code ${c.failOnVuln ? 1 : 0} --no-progress ."
            }
          }
        }
      }
      stage('Build image')    { steps { sh "docker build --pull --label git.sha=${env.GIT_COMMIT} -t ${env.IMAGE}:${env.IMAGE_TAG} ." } }
      stage('Image scan')     { steps { sh imgScanCmd } }
      stage('SBOM + push + sign') {
        when { branch 'main' }
        steps { script { publishImage(env.IMAGE, env.IMAGE_TAG) } }
      }
      stage('Bump tag + deploy to dev') {
        when { branch 'main' }
        steps { script {
          bumpTag(c.deployRepo, c.deployBranch, c.autoDeployEnv, c.name, env.IMAGE_TAG)
          build job: c.deployJob, wait: true, parameters: [string(name: 'ACTION', value: 'deploy'), string(name: 'ENV', value: c.autoDeployEnv)]
          notifyMattermost(title: ":rocket: ${c.name} `${env.IMAGE_TAG}` is live on ${c.autoDeployEnv}",
                           text: "${releaseNotes()}\n\n[Build #${env.BUILD_NUMBER}](${env.BUILD_URL})", color: '#2EC4B6')
        } }
      }
      stage('DAST (ZAP baseline)') {
        when { allOf { branch 'main'; expression { c.dastUrl } } }
        steps { sh "mkdir -p reports && chmod 777 reports && docker run --rm -v \"\$PWD/reports\":/zap/wrk ${c.zapImage} zap-baseline.py -t ${c.dastUrl} -r zap.html${c.failOnDast ? '' : ' -I'}" }
      }
    }
    post {
      always  { sh "docker rmi ${env.IMAGE}:${env.IMAGE_TAG} || true"; archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true }
      success { echo "Built ${env.IMAGE}:${env.IMAGE_TAG} and deployed it to ${c.autoDeployEnv}." }
      failure {
        echo "Pipeline failed - check the first red stage."
        script { if (env.BRANCH_NAME == 'main') { notifyMattermost(title: ":x: ${c.name} build failed on main", text: "[Build #${env.BUILD_NUMBER}](${env.BUILD_URL}) - nothing was deployed.", color: '#E5484D') } }
      }
    }
  }
}
