// Uploads every report in reports/ to DefectDojo: one product per repo, one engagement per branch, one test per scanner.
// Uses re-import, so a finding that disappears from the next scan is closed automatically.
// Needs DEFECTDOJO_URL (Jenkins global env) and the secret-text credential 'defectdojo-token'.
// A DefectDojo outage or a missing token never fails the build: it only prints a warning.
//   defectDojoUpload(product: 'secops-matrix-python-api', productType: 'Secops-matrix')
def call(Map m = [:]) {
  if (!env.DEFECTDOJO_URL) { echo 'DefectDojo: DEFECTDOJO_URL is not set - upload skipped'; return }
  try {
    // Helper goes to the build's temp folder, NOT the workspace (it would be linted and scanned on the next build).
    def tmp = pwd(tmp: true)
    writeFile file: "${tmp}/dd_upload.py", text: libraryResource('scripts/defectdojo_upload.py')
    withCredentials([string(credentialsId: m.credentialsId ?: 'defectdojo-token', variable: 'DD_TOKEN')]) {
      withEnv(["DD_PRODUCT=${m.product}", "DD_PRODUCT_TYPE=${m.productType ?: 'Secops-matrix'}",
               "DD_ENGAGEMENT=CI ${env.BRANCH_NAME ?: 'manual'}", "DD_BRANCH=${env.BRANCH_NAME ?: ''}",
               "DD_COMMIT=${env.GIT_COMMIT ?: ''}", "DD_BUILD=${env.BUILD_NUMBER ?: ''}", "DD_BUILD_URL=${env.BUILD_URL ?: ''}"]) {
        sh(returnStatus: true, script: """docker run --rm --network ${m.network ?: 'host'} \\
            -e DEFECTDOJO_URL -e DD_TOKEN -e DD_PRODUCT -e DD_PRODUCT_TYPE -e DD_ENGAGEMENT -e DD_BRANCH -e DD_COMMIT -e DD_BUILD -e DD_BUILD_URL \\
            -v "\$PWD":/w -w /w -v "${tmp}":/helper:ro ${m.pythonImage ?: 'python:3.12-alpine'} python /helper/dd_upload.py reports \\
            || echo 'DefectDojo upload failed (ignored - the build result does not depend on it)'""")
      }
    }
  } catch (e) {
    echo "DefectDojo upload skipped: ${e.message}"
  }
}
