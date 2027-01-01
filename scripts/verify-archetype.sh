#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

GROUP_ID="com.acme"
ARTIFACT_ID="billing"
PACKAGE="com.acme.billing"

step() { printf '\n=== %s\n' "$1"; }

step "Regenerate the archetype from the template"
"$ROOT/scripts/build-archetype.sh"

step "Install the archetype"
mvn -B -q -f "$ROOT/templates/spring-ddd-archetype/pom.xml" clean install

step "Generate a project"
cd "$WORK"
mvn -B -q archetype:generate \
	-DarchetypeGroupId=dev.maxenceng \
	-DarchetypeArtifactId=spring-ddd-archetype \
	-DarchetypeVersion=1.0.0-SNAPSHOT \
	-DgroupId="$GROUP_ID" \
	-DartifactId="$ARTIFACT_ID" \
	-Dversion=0.1.0-SNAPSHOT \
	-Dpackage="$PACKAGE" \
	-DinteractiveMode=false

cd "$WORK/$ARTIFACT_ID"

step "Check what the archetype format cannot express"
[[ -f .gitignore ]] || { echo "FAIL: .gitignore missing — archetype dropped it again" >&2; exit 1; }
[[ -f frontend/.gitignore ]] || { echo "FAIL: frontend/.gitignore missing — the first 'git add -A' commits node_modules/" >&2; exit 1; }
[[ -f frontend/.impeccable/config.json ]] || { echo "FAIL: frontend/.impeccable/config.json missing — the archetype dropped a dot-directory" >&2; exit 1; }
[[ -x mvnw ]]       || { echo "FAIL: mvnw is not executable — post-generate hook did not run" >&2; exit 1; }
[[ ! -e .claude/settings.local.json ]] || { echo "FAIL: machine-specific settings.local.json leaked into the template" >&2; exit 1; }
[[ ! -e HELP.md ]] || { echo "FAIL: HELP.md is git-ignored in the template but shipped anyway" >&2; exit 1; }
echo "ok: both .gitignore files, impeccable config, mvnw +x, no git-ignored file leaked"

step "Check every scripts/*.sh survived the post-generate chmod, not only the ones it names"
while IFS= read -r f; do
	[[ -x "$f" ]] || { echo "FAIL: $f is not executable — add it to archetype-post-generate.groovy's chmod list" >&2; exit 1; }
done < <(find scripts -name '*.sh')
echo "ok: every scripts/*.sh is executable"

step "Check Velocity filtering did not eat the markdown"
while IFS= read -r f; do
	want=$(grep -c '^#\{1,6\} ' "$ROOT/templates/spring-ddd/$f" || true)
	got=$(grep -c '^#\{1,6\} ' "$f" || true)
	[[ "$want" == "$got" ]] || { echo "FAIL: $f kept $got of the template's $want headings" >&2; exit 1; }
done < <(cd "$ROOT/templates/spring-ddd" && git ls-files '*.md')
echo "ok: every markdown file kept all of its headings"

step "Check nothing kept the template's identity"
if grep -rn "com\.example\.app" . --exclude-dir=target --exclude-dir=node_modules; then
	echo "FAIL: generated project still references the template package" >&2
	exit 1
fi
grep -qx "# $ARTIFACT_ID" README.md  || { echo "FAIL: README title not substituted" >&2; exit 1; }
grep -qx "# $ARTIFACT_ID" CLAUDE.md  || { echo "FAIL: CLAUDE.md title not substituted" >&2; exit 1; }
grep -qx "# $ARTIFACT_ID" docs/README.md || { echo "FAIL: docs/README.md title not substituted" >&2; exit 1; }
grep -qx "site_name: $ARTIFACT_ID" mkdocs.yml || { echo "FAIL: mkdocs.yml site_name not substituted" >&2; exit 1; }
[[ -f .github/workflows/docs.yml ]] || { echo "FAIL: the Pages workflow was not shipped" >&2; exit 1; }
grep -q "packages = \"$PACKAGE\""  src/test/java/${PACKAGE//.//}/ArchitectureTest.java \
	|| { echo "FAIL: ArchitectureTest does not scan the generated package" >&2; exit 1; }
echo "ok: package, titles and scanned package all substituted"

step "Check the project brief survives generation and is detectable"
grep -q "^## What this is" CLAUDE.md || { echo "FAIL: generated CLAUDE.md has no brief section" >&2; exit 1; }
grep -q "REPLACE-ME" CLAUDE.md       || { echo "FAIL: brief placeholder marker missing, so doctor cannot detect an unwritten brief" >&2; exit 1; }
doctor_output="$(./scripts/doctor.sh || true)"
grep -q "still has the placeholder" <<<"$doctor_output" \
	|| { echo "FAIL: doctor does not flag the unwritten brief" >&2; exit 1; }
echo "ok: brief ships with prompts, and doctor reports it as unwritten"

step "Run the generated project's own pipeline"
(cd frontend && npm ci --no-audit --no-fund >/dev/null)
git init -q -b main
git add -A
git -c user.name=archetype -c user.email=archetype@example.com -c commit.gpgsign=false commit -qm "Generated project"
make verify

step "Generate again through the convenience wrapper"
WRAPPER_DIR="$WORK/wrapper"
mkdir -p "$WRAPPER_DIR"
cd "$WRAPPER_DIR"
"$ROOT/scripts/new-ddd-project.sh" com.acme orders >/dev/null
[[ -f orders/pom.xml ]] || { echo "FAIL: wrapper produced no project" >&2; exit 1; }
grep -q "<artifactId>orders</artifactId>" orders/pom.xml || { echo "FAIL: wrapper produced wrong coordinates" >&2; exit 1; }
[[ -d orders/src/main/java/com/acme/orders ]] || { echo "FAIL: wrapper defaulted the package wrongly" >&2; exit 1; }
echo "ok: wrapper generates a project with the expected coordinates and package"

printf '\n=== generated project builds clean\n'
