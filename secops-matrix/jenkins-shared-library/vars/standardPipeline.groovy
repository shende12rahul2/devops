// Reusable CI pipeline. Every app repo calls this from a 2-line Jenkinsfile.
// Usage:
//   @Library('secops-shared-lib@v1') _
//   standardPipeline(name: 'node-api', type: 'node')
//
// Installation-wide settings come from Jenkins global environment variables, so the same Jenkinsfile works on the
// local lab and on the real Jenkins: SECOPS_REGISTRY, SECOPS_DEPLOY_REPO, SECOPS_DEPLOY_JOB, SECOPS_DAST_URL,
// SONAR_HOST_URL (turns SonarQube on), DEFECTDOJO_URL (turns the DefectDojo upload on), SECOPS_DOCKER_NETWORK.
//
// Every scanner writes a machine-readable report to reports/. A failing gate stops the build with
// "GATE FAILED: <gate>", and the post step still uploads every report that exists to DefectDojo.
def call(Map cfg = [:]) {
  def c = [
    name        : null,                       // required: service name == image name
    type        : null,                       // required: node | react | python | nginx | db
    registry    : env.SECOPS_REGISTRY ?: 'registry.example.com/secops-matrix',
    deployRepo  : env.SECOPS_DEPLOY_REPO ?: 'git@github.com:acme/secops-matrix-deploy.git',
    deployBranch: 'main',
    deployJob   : env.SECOPS_DEPLOY_JOB ?: 'secops-matrix-deploy/main',   // Jenkins job that deploys (deployPipeline)
    autoDeployEnv: 'dev',                         // staging/prod only via the deploy job's promote action
    testCmd     : '',                         // optional override of the default test command
    trivySeverity: 'HIGH,CRITICAL',
    failOnVuln  : true,    // false = report HIGH findings only (time-boxed exception, not a permanent setting)
    blockCritical: true,   // even when failOnVuln is false, a CRITICAL finding that has a fix still fails the build
    semgrepConfig: '',     // '' = the packs for this type (below); never 'auto' (non-deterministic, needs metrics upload)
    preCommitVersion: '4.0.1',
    agentLabel  : 'docker',
    preCommit   : false,   // true = run the pre-commit hooks on Jenkins too (fallback when Forgejo Actions is not available)
    licenseScan : true,    // dependency licence policy (report-only unless failOnLicense)
    failOnLicense: false,
    iacScan     : true,    // Dockerfile + config misconfiguration (hadolint, trivy config)
    osvScan     : true,    // second SCA opinion from OSV-Scanner
    failOnOsv   : false,   // OSV has no severity filter (a MODERATE dev-only CVE would block), so it reports; Trivy is the blocking SCA gate
    sonar       : env.SONAR_HOST_URL ? true : false,   // SonarQube analysis + quality gate
    failOnSonar : true,    // a failed quality gate stops the build
    sonarProjectKey: '',   // default: <name>; other branches get <name>--<branch> (Community Edition has no branch analysis)
    defectDojo  : env.DEFECTDOJO_URL ? true : false,   // upload every report to DefectDojo (never fails the build)
    ddProductType: 'Secops-matrix',
    ddProduct   : '',      // default: the repo / Jenkins job name, e.g. secops-matrix-python-api
    dastUrl     : env.SECOPS_DAST_URL ?: '',   // e.g. 'http://dev-host:8081'; empty = skip. ZAP baseline runs after the dev deploy
    failOnDast  : false,
    dockerNetwork: env.SECOPS_DOCKER_NETWORK ?: 'host',   // network for scanner containers that call a server (Sonar, ZAP, DefectDojo)
    hadolintImage: 'hadolint/hadolint:v2.12.0',
    osvImage    : 'ghcr.io/google/osv-scanner:v2.2.4',
    sonarImage  : 'sonarsource/sonar-scanner-cli:12',
    pythonImage : 'python:3.12-alpine',
    zapImage    : 'zaproxy/zap-stable:2.16.0'   // pinned: never ':stable' or ':latest'
  ] + cfg
  if (!c.name || !c.type) { error 'standardPipeline: "name" and "type" are required' }
  // Semgrep packs per type. p/ci alone misses language rules (e.g. Python subprocess shell=True), so add the language pack.
  def semgrepPacks = [python: 'p/ci p/python', node: 'p/ci p/javascript p/nodejs', react: 'p/ci p/javascript p/react',
                      nginx: 'p/ci p/nginx', db: 'p/ci']
  def semgrepArgs = (c.semgrepConfig ?: semgrepPacks[c.type] ?: 'p/ci').split().collect { "--config ${it}" }.join(' ')
  def product = c.ddProduct ?: (env.JOB_NAME ? env.JOB_NAME.split('/')[0] : c.name)
  def net = c.dockerNetwork

  // Vulnerability gate. Accepted risks go in the repo's .trivyignore, one CVE per line with a reason and an expiry date.
  def vulnScan = { String target ->
    def base = "trivy ${target} --scanners vuln --ignore-unfixed --no-progress"
    c.failOnVuln ? "${base} --severity ${c.trivySeverity} --exit-code 1" :
      "${base} --severity ${c.trivySeverity} --exit-code 0" + (c.blockCritical ? " && ${base} --severity CRITICAL --exit-code 1 --quiet" : '')
  }
  def fsScanCmd  = vulnScan('fs .')
  def imgScanCmd = vulnScan('image "$IMAGE:$IMAGE_TAG"')

  // Runs a check. Non-zero exit: blocking -> the build fails with a clear gate name; non-blocking -> build turns UNSTABLE.
  def gate = { String what, String cmd, boolean blocking ->
    int rc = sh(returnStatus: true, script: cmd)
    if (rc != 0) {
      if (blocking) { error "GATE FAILED: ${what} (exit ${rc}). The findings are printed above and saved in reports/." }
      unstable "${what}: findings reported (exit ${rc}) - not blocking by policy"
    }
  }

  pipeline {
    agent { label c.agentLabel }
    options { timestamps(); timeout(time: 45, unit: 'MINUTES'); disableConcurrentBuilds(); buildDiscarder(logRotator(numToKeepStr: '30')) }
    environment {
      IMAGE_TAG = "${env.GIT_COMMIT?.take(8) ?: 'local'}-${env.BUILD_NUMBER}"
      IMAGE     = "${c.registry}/${c.name}"
    }
    stages {
      stage('Checkout') {
        steps {
          checkout scm
          sh 'rm -rf reports .scannerwork .dd_upload.py .sonar_export.py && mkdir -p reports'
          script { currentBuild.displayName = "#${env.BUILD_NUMBER} ${env.IMAGE_TAG}" }
        }
      }
      stage('Pre-commit hooks') {
        when { expression { c.preCommit && fileExists('.pre-commit-config.yaml') } }
        steps { sh "pip install --quiet --user pre-commit==${c.preCommitVersion} && ~/.local/bin/pre-commit run --all-files --show-diff-on-failure" }
      }
      stage('Secrets scan') {
        steps { script {
          gate('Secrets scan (gitleaks)', 'gitleaks detect --source . --no-banner --redact --report-format json --report-path reports/gitleaks.json --exit-code 1 || { rc=$?; gitleaks detect --source . --no-banner --redact --exit-code 0 -v | head -60; exit $rc; }', true)
        } }
      }
      stage('Test') { steps { script { langTest(c.type, c.testCmd) } } }
      stage('Security: source') {
        parallel {
          stage('SAST (Semgrep)') {
            steps { script {
              gate('SAST (Semgrep)', "semgrep scan ${semgrepArgs} --metrics=off --error --text --json-output=reports/semgrep.json .", true)
            } }
          }
          stage('SAST (SonarQube)') {
            when { expression { c.sonar } }
            steps { script {
              def key = c.sonarProjectKey ?: c.name
              if (env.BRANCH_NAME && env.BRANCH_NAME != 'main') { key = "${key}--${env.BRANCH_NAME.replaceAll('[^A-Za-z0-9_.-]', '_')}" }
              def helperDir = pwd(tmp: true)   // outside the workspace, so it is never scanned itself
              writeFile file: "${helperDir}/sonar_export.py", text: libraryResource('scripts/sonar_export.py')
              withCredentials([string(credentialsId: 'sonar-token', variable: 'SONAR_TOKEN')]) {
                withEnv(["SONAR_PROJECT_KEY=${key}"]) {
                  // qualitygate.wait makes the scanner exit non-zero (3 in this version) when the quality gate fails.
                  int rc = sh(returnStatus: true, script: """docker run --rm --network ${net} -e SONAR_HOST_URL -e SONAR_TOKEN \\
                      -v "\$PWD":/usr/src -w /usr/src ${c.sonarImage} \\
                      -Dsonar.projectKey=\$SONAR_PROJECT_KEY -Dsonar.projectName=\$SONAR_PROJECT_KEY \\
                      -Dsonar.sources=. -Dsonar.exclusions=reports/**,node_modules/**,build/**,**/*.test.js,tests/** \\
                      -Dsonar.qualitygate.wait=true -Dsonar.qualitygate.timeout=300""")
                  // Issues + hotspots -> reports/sonarqube.json (DefectDojo generic format), whatever the gate said.
                  sh(returnStatus: true, script: """docker run --rm --network ${net} -e SONAR_HOST_URL -e SONAR_TOKEN -e SONAR_PROJECT_KEY \\
                      -v "\$PWD":/w -w /w -v "${helperDir}":/helper:ro ${c.pythonImage} python /helper/sonar_export.py reports/sonarqube.json || echo 'sonar export failed (ignored)'""")
                  echo "SonarQube dashboard: ${env.SONAR_HOST_URL}/dashboard?id=${key}"
                  if (rc != 0) {
                    if (c.failOnSonar) { error "GATE FAILED: SonarQube quality gate (exit ${rc}). Open ${env.SONAR_HOST_URL}/dashboard?id=${key}" }
                    unstable 'SonarQube quality gate failed - not blocking by policy'
                  }
                }
              }
            } }
          }
          stage('SCA (Trivy)') {
            steps { script {
              sh 'trivy fs . --scanners vuln --format json --output reports/trivy-fs.json --exit-code 0 --no-progress --quiet'
              gate('SCA (Trivy dependencies)', fsScanCmd, true)
            } }
          }
          stage('SCA (OSV)') {
            when { expression { c.osvScan } }
            steps { script {
              // exit 1 = vulnerabilities found, 128 = no lockfile/manifest found (nothing to scan)
              gate('SCA (OSV-Scanner)', """docker run --rm -v "\$PWD":/src ${c.osvImage} scan source -r /src --format json --output /src/reports/osv.json >/dev/null 2>&1
                  rc=\$?; docker run --rm -v "\$PWD":/src ${c.osvImage} scan source -r /src --format table 2>/dev/null | tail -40
                  [ \$rc -eq 128 ] && rc=0; exit \$rc""", c.failOnOsv)
            } }
          }
          stage('Licences') {
            when { expression { c.licenseScan } }
            steps { script {
              gate('Licences (Trivy)', 'trivy fs --scanners license --severity HIGH,CRITICAL --exit-code 1 --no-progress .', c.failOnLicense)
            } }
          }
          stage('IaC + Dockerfile') {
            when { expression { c.iacScan && fileExists('Dockerfile') } }
            steps { script {
              sh "docker run --rm -i ${c.hadolintImage} hadolint --format json --no-fail - < Dockerfile > reports/hadolint.json || true"
              gate('Dockerfile lint (hadolint)', "docker run --rm -i ${c.hadolintImage} hadolint --failure-threshold error - < Dockerfile", true)
              sh 'trivy config --format json --output reports/trivy-config.json --exit-code 0 --quiet .'
              gate('IaC misconfiguration (Trivy config)', 'trivy config --severity HIGH,CRITICAL --exit-code 1 .', c.failOnVuln)
            } }
          }
        }
      }
      stage('Build image')    { steps { sh "docker build --pull --label git.sha=${env.GIT_COMMIT} -t ${env.IMAGE}:${env.IMAGE_TAG} ." } }
      stage('Image scan') {
        steps { script {
          sh 'trivy image "$IMAGE:$IMAGE_TAG" --scanners vuln --format json --output reports/trivy-image.json --exit-code 0 --no-progress --quiet'
          gate('Image scan (Trivy)', imgScanCmd, true)
        } }
      }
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
        steps { script {
          // zap-baseline exit codes: 0 pass, 1 at least one FAIL rule, 2 warnings only, 3 ZAP error
          int rc = sh(returnStatus: true, script: "chmod 777 reports && docker run --rm --network ${net} -v \"\$PWD/reports\":/zap/wrk ${c.zapImage} zap-baseline.py -t ${c.dastUrl} -r zap.html -x zap.xml -J zap.json")
          if (rc == 1 && c.failOnDast) { error "GATE FAILED: DAST (ZAP baseline) found FAIL-level alerts on ${c.dastUrl}. See reports/zap.html" }
          if (rc == 3) { unstable 'DAST: ZAP could not complete the scan (exit 3)' }
          else if (rc != 0) { unstable "DAST (ZAP baseline): alerts found (exit ${rc}) - see reports/zap.html" }
        } }
      }
    }
    post {
      always  {
        script { if (c.defectDojo) { defectDojoUpload(product: product, productType: c.ddProductType, pythonImage: c.pythonImage, network: net) } }
        sh "docker rmi ${env.IMAGE}:${env.IMAGE_TAG} >/dev/null 2>&1 || true"
        archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true
      }
      success { echo "Built ${env.IMAGE}:${env.IMAGE_TAG}" + (env.BRANCH_NAME == 'main' ? " and deployed it to ${c.autoDeployEnv}." : ' (branch build: nothing is pushed or deployed).') }
      failure {
        echo 'Pipeline failed - look for the line that starts with "GATE FAILED" or the first red stage.'
        script { if (env.BRANCH_NAME == 'main') { notifyMattermost(title: ":x: ${c.name} build failed on main", text: "[Build #${env.BUILD_NUMBER}](${env.BUILD_URL}) - nothing was deployed.", color: '#E5484D') } }
      }
    }
  }
}
