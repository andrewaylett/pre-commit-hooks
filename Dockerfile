FROM docker.io/rust:1.101.0-slim@sha256:a0a889b16d00a64526373e9066a2b276b9ed8d4ca2c9e0c9607dbfeaab4db411

RUN rustup component add clippy rustfmt

ENTRYPOINT ["/usr/local/cargo/bin/cargo"]
