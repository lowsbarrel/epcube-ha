#!/bin/sh
set -e
cd "$(dirname "$0")/.."

command -v gh >/dev/null 2>&1 || { echo "gh (GitHub CLI) is required: https://cli.github.com"; exit 1; }
repo=$(gh repo view --json nameWithOwner -q .nameWithOwner)

git config --unset core.hooksPath || true
lefthook install
echo "hooks: lefthook installed from lefthook.yml"

gh api -X PATCH "repos/$repo" \
	-F allow_merge_commit=false \
	-F allow_rebase_merge=false \
	-F allow_squash_merge=true \
	-f squash_merge_commit_title=PR_TITLE \
	-f squash_merge_commit_message=PR_BODY \
	-F delete_branch_on_merge=true >/dev/null
echo "merge settings: squash-only, PR title as subject, branches auto-deleted"

for file in .github/rulesets/*.json; do
	name=$(jq -r .name "$file")
	ruleset_id=$(gh api "repos/$repo/rulesets" --jq ".[] | select(.name==\"$name\") | .id" | head -n1)
	if [ -n "$ruleset_id" ]; then
		gh api -X PUT "repos/$repo/rulesets/$ruleset_id" --input "$file" >/dev/null
		echo "ruleset $name updated from $file"
	else
		gh api -X POST "repos/$repo/rulesets" --input "$file" >/dev/null
		echo "ruleset $name created from $file"
	fi
done
echo "done: $repo"
