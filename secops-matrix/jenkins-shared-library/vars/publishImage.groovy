// Push, generate SBOM, and sign the image with cosign (keyless or key from Jenkins credentials).
def call(String image, String tag) {
  withCredentials([usernamePassword(credentialsId: 'registry-creds', usernameVariable: 'REG_USER', passwordVariable: 'REG_PASS'),
                   file(credentialsId: 'cosign-key', variable: 'COSIGN_KEY'),
                   string(credentialsId: 'cosign-password', variable: 'COSIGN_PASSWORD')]) {
    sh '''
      set -e
      echo "$REG_PASS" | docker login ''' + image.split('/')[0] + ''' -u "$REG_USER" --password-stdin
      docker push ''' + "${image}:${tag}" + '''
      DIGEST=$(docker inspect --format='{{index .RepoDigests 0}}' ''' + "${image}:${tag}" + ''')
      mkdir -p reports
      syft "$DIGEST" -o spdx-json > reports/sbom.spdx.json
      cosign sign --yes --key "$COSIGN_KEY" "$DIGEST"
      cosign attest --yes --key "$COSIGN_KEY" --type spdxjson --predicate reports/sbom.spdx.json "$DIGEST"
    '''
  }
}
