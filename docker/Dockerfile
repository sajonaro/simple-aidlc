# aidlc toolbox: Python, git and the host CLIs. aidlc's own code is not baked in:
# bin/aidlc mounts it at run time, so the image only changes when this file does.
FROM alpine:3.24

# Which host CLIs to include: any of "github gitlab azure". bin/aidlc passes only
# the one the project uses, so the Azure CLI (large) is skipped unless needed.
ARG HOSTS="github"

# glab comes from GitLab's own release, not Alpine's (which lags far behind):
# pinned, with the sha256 of each archive written here. To upgrade, change the
# version and copy both lines from the release's checksums.txt.
ARG GLAB_VERSION=1.138.0
ARG GLAB_SHA256_AMD64=e05114f037d4d93a80003c410473c271421808c2939163d490fc30d4107d9971
ARG GLAB_SHA256_ARM64=568c4b073c3d5c3740e03652e54fdd879424108571c5d4b91313ad1ca2143f93

RUN apk add --no-cache python3 git ca-certificates

RUN set -eux; \
    for h in $HOSTS; do case "$h" in \
      github) apk add --no-cache github-cli ;; \
      gitlab) case "$(uname -m)" in \
                x86_64)  arch=amd64; sum=$GLAB_SHA256_AMD64 ;; \
                aarch64) arch=arm64; sum=$GLAB_SHA256_ARM64 ;; \
                *) echo "glab: no pinned build for $(uname -m)" >&2; exit 1 ;; \
              esac \
              && f="glab_${GLAB_VERSION}_linux_${arch}.tar.gz" \
              && wget -q -O "/tmp/$f" "https://gitlab.com/gitlab-org/cli/-/releases/v${GLAB_VERSION}/downloads/$f" \
              && echo "$sum  /tmp/$f" | sha256sum -c - \
              && tar -xzf "/tmp/$f" -C /usr/local bin/glab \
              && rm "/tmp/$f" ;; \
      azure)  apk add --no-cache --virtual .build gcc musl-dev python3-dev libffi-dev linux-headers \
              && python3 -m venv /opt/az \
              && /opt/az/bin/pip install --no-cache-dir azure-cli \
              && ln -s /opt/az/bin/az /usr/local/bin/az \
              && AZURE_EXTENSION_DIR=/opt/az-ext az extension add -n azure-devops --only-show-errors \
              && apk del .build ;; \
      *) echo "unknown host: $h" >&2; exit 1 ;; \
    esac; done

# Runs as the caller's uid (see bin/aidlc), so HOME must be writable by anyone.
RUN mkdir -p /aidlc-home && chmod 1777 /aidlc-home
# The versions are pinned here, so the CLIs' own update notices are only noise.
ENV HOME=/aidlc-home \
    GLAB_CHECK_UPDATE=false \
    GH_NO_UPDATE_NOTIFIER=1 \
    AZURE_EXTENSION_DIR=/opt/az-ext \
    PYTHONDONTWRITEBYTECODE=1
