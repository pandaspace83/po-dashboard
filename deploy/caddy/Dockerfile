# Caddy for the cloud server's front door (ARCHITECTURE 19.3; PT-B.2.4). Built from source: the newest release is older
# than the Go fixes of 2026-12-08. The versions are in go.mod, checked against go.sum; Dependabot proposes newer ones.
FROM golang:1.27.5-alpine@sha256:8a75a689dd0c842764e6df05ff6d8a06fd2c2824f3668352f747bef28e6b39fa AS build
ENV CGO_ENABLED=0 GOTOOLCHAIN=local GOFLAGS=-mod=readonly
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download && go mod verify
COPY main.go ./
RUN go build -trimpath -ldflags="-s -w" -o /caddy .

# Only the program, the certificate authorities it trusts and its two settings files: no shell to run anything in.
FROM scratch
COPY --from=build /etc/ssl/certs/ca-certificates.crt /etc/ssl/certs/ca-certificates.crt
COPY --from=build /caddy /caddy
COPY Caddyfile tls.caddy /etc/caddy/
# /data holds the certificate's private key: a folder on the data disk that the app cannot read (19.4)
ENV XDG_DATA_HOME=/data XDG_CONFIG_HOME=/tmp HOME=/tmp
USER 10002:10002
ENTRYPOINT ["/caddy"]
CMD ["run", "--config", "/etc/caddy/Caddyfile", "--adapter", "caddyfile"]
