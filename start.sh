#!/bin/bash

set -ef

# Optional for direct local runs; containers receive variables at runtime.
if [[ -f .env ]]; then
    set -a
    source .env
    set +a
fi

args=(
    --platform "${PIXI_PLATFORM:?Set PIXI_PLATFORM to telegram or discord}"
    --tool-logging
    --wiki-search
    --gif-search
    --mediawiki-wikis minecraft=https://minecraft.wiki/ wikipedia=https://www.wikipedia.org/w/
)

# Fetch external addons into the runtime addons directory.
# Set PIXI_ADDONS_REPO to a git URL (e.g. https://github.com/you/my-addons.git);
# optionally set PIXI_ADDONS_REPO_BRANCH and PIXI_ADDONS_REPO_USER / _TOKEN
# for private repositories.
if [[ -n "${PIXI_ADDONS_REPO:-}" ]]; then
    repo_url="${PIXI_ADDONS_REPO}"
    if [[ -n "${PIXI_ADDONS_REPO_TOKEN:-}" ]]; then
        repo_url="${repo_url//https:\/\//https:\/\/${PIXI_ADDONS_REPO_USER:-git}:${PIXI_ADDONS_REPO_TOKEN}@}"
    fi
    tmp_dir="$(mktemp -d)"
    mkdir -p "${HOME}/.pixi/addons/"
    git clone --depth 1 -b "${PIXI_ADDONS_REPO_BRANCH:-main}" "$repo_url" "$tmp_dir"
    # Search recursively so nested paths like addons/notifications_addon work.
    for addon in $(find "$tmp_dir" -type d -name "*_addon"); do
        if [[ -d "$addon" ]]; then
            cp -r "$addon" "${HOME}/.pixi/addons/"
        fi
    done
    rm -rf "$tmp_dir"
fi

if [[ -n "${PIXI_MODEL:-}" ]]; then
    args+=(--model "$PIXI_MODEL")
fi
if [[ -n "${PIXI_EMBEDDING_MODEL:-}" ]]; then
    args+=(--embedding-model "$PIXI_EMBEDDING_MODEL")
fi

# Preserve whitespace-separated extra flags without globbing or shell evaluation.
extra_args=(${PIXI_EXTRA_ARGS:-})
exec uv run --no-sync pixi-cli "${args[@]}" "${extra_args[@]}" "$@"
