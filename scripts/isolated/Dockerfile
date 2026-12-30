FROM debian:bookworm-slim@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c
RUN apt-get update -o APT::Update::Error-Mode=any \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      python3 python3-defusedxml python3-lxml python3-yaml libreoffice-writer fonts-noto-cjk fonts-liberation \
 && rm -rf /var/lib/apt/lists/*
USER 65534:65534
