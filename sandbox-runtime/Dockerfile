# Build and publish this image to a registry, then import it into the
# explicitly approved Render Sandbox Group. Do not use this image in the
# production web service.
FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       bash coreutils util-linux ca-certificates nodejs npm \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

RUN python --version \
    && node --version \
    && timeout --version

CMD ["bash"]
