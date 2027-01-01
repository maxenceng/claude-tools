.PHONY: verify test

verify:
	./scripts/verify-plugin.sh
	./scripts/check-plugin-version-bump.sh origin/main
	./plugins/ddd-workflow/scripts/check-comments.py
	@command -v claude >/dev/null || { echo "verify is incomplete: the claude command is missing, so 'claude plugin validate .' did not run. Install it with: npm install --global @anthropic-ai/claude-code" >&2; exit 1; }
	claude plugin validate .

test:
	./scripts/verify-plugin.sh --tests-only
