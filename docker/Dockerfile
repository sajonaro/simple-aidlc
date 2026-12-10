# aidlc toolbox: Python, git and the host CLIs. aidlc's own code is not baked in:
# bin/aidlc mounts it at run time, so the image only changes when this file does.
FROM alpine:3.24

# Which host CLIs to include: any of "github gitlab azure". bin/aidlc passes only
# the one the project uses, so the Azure CLI (large) is skipped unless needed.
ARG HOSTS="github"

RUN apk add --no-cache python3 git ca-certificates

RUN set -eux; \
    for h in $HOSTS; do case "$h" in \
      github) apk add --no-cache github-cli ;; \
      gitlab) apk add --no-cache glab ;; \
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
ENV HOME=/aidlc-home \
    AZURE_EXTENSION_DIR=/opt/az-ext \
    PYTHONDONTWRITEBYTECODE=1
