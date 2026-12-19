// Markdown release note built from the conventional-commit subjects since the last successful build of this branch.
// feat(...) -> Features, fix(...) -> Fixes, everything else -> Other. Falls back to the last 10 commits on a first build.
def call() {
  def prev  = env.GIT_PREVIOUS_SUCCESSFUL_COMMIT ?: ''
  def range = prev ? "${prev}..HEAD" : '-n 10'
  def raw = sh(returnStdout: true, script: "git log --no-merges --pretty=format:'%s%x1f%h%x1f%an' ${range} || true").trim()
  def groups = [Features: [], Fixes: [], Other: []]
  raw.split('\n').each { line ->
    if (!line?.trim()) { return }
    def p = line.split('\u001f')
    def subject = p[0]; def sha = p.length > 1 ? p[1] : ''; def who = p.length > 2 ? p[2] : ''
    def m = (subject =~ /^(feat|fix)(\([^)]*\))?!?:\s*(.*)$/)
    def entry = { String t -> "- ${t} (`${sha}`, ${who})" }
    if (m.matches())           { groups[m.group(1) == 'feat' ? 'Features' : 'Fixes'] << entry(m.group(3)) }
    else                       { groups.Other << entry(subject) }
  }
  def out = []
  groups.each { k, v -> if (v) { out << "**${k}**\n" + v.join('\n') } }
  return out ? out.join('\n\n') : '_No code changes since the previous build._'
}
