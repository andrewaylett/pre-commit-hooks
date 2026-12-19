FROM docker.io/rust:1.100.1-slim@sha256:b8045c47a5ba54672e6385f68219693b246593369c73d6c77396e464aae9c128

RUN rustup component add clippy rustfmt

ENTRYPOINT ["/usr/local/cargo/bin/cargo"]
