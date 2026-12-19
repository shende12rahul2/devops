// Posts a message to Mattermost through an incoming webhook (Jenkins secret-text credential 'mattermost-webhook').
// A chat outage or a missing credential must never block a release, so every failure here is logged and ignored.
//   notifyMattermost(title: ':rocket: python-api deployed', text: 'markdown body', color: '#2EC4B6')
def call(Map m = [:]) {
  try {
    withCredentials([string(credentialsId: m.credentialsId ?: 'mattermost-webhook', variable: 'MM_HOOK')]) {
      def attachment = [fallback: (m.title ?: m.text ?: 'jenkins'), color: (m.color ?: '#2EC4B6'), title: (m.title ?: ''), text: (m.text ?: '')]
      def payload = [username: 'jenkins', attachments: [attachment]]
      if (m.channel) { payload.channel = m.channel }
      writeFile file: '.mm-payload.json', text: groovy.json.JsonOutput.toJson(payload)
      sh(returnStatus: true, script: '''curl -fsS -m 15 -X POST -H 'Content-Type: application/json' --data @.mm-payload.json "$MM_HOOK" >/dev/null || echo "mattermost notify failed (ignored)"; rm -f .mm-payload.json''')
    }
  } catch (e) {
    echo "mattermost notify skipped: ${e.message}"
  }
}
