FROM docker.io/rust:1.100.1-slim@sha256:2dcae5f6b8f712a0701afecfd47bffbfed808e1ed79010ef8b0df4e8dd8ee3e7

RUN rustup component add clippy rustfmt

ENTRYPOINT ["/usr/local/cargo/bin/cargo"]
