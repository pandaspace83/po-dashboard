// The cloud server's front door (ARCHITECTURE 19.3; PT-B.2.4): Caddy with only the parts deploy/caddy/Caddyfile uses.
// Built here, and not taken from Caddy's own image, for two reasons: its newest release is older than the Go fixes of
// 2026-12-08 and this code faces the internet; and the standard set carries modules (templates, tracing, its own
// certificate server, a file server) that are only more to go wrong. go.mod holds the exact versions, go.sum their
// checksums, and holds the certificate libraries newer than Caddy asks for (DEC-110). A new directive in the Caddyfile may need its module here: scripts/caddy_check.sh fails if one is missing.
package main

import (
	caddycmd "github.com/caddyserver/caddy/v2/cmd"
	_ "github.com/caddyserver/caddy/v2/caddyconfig/httpcaddyfile"
	_ "github.com/caddyserver/caddy/v2/modules/caddyhttp"
	_ "github.com/caddyserver/caddy/v2/modules/caddyhttp/headers"
	_ "github.com/caddyserver/caddy/v2/modules/caddyhttp/requestbody"
	_ "github.com/caddyserver/caddy/v2/modules/caddyhttp/reverseproxy"
	_ "github.com/caddyserver/caddy/v2/modules/caddytls"
	_ "github.com/caddyserver/caddy/v2/modules/filestorage"
	_ "github.com/caddyserver/caddy/v2/modules/logging"
)

func main() {
	caddycmd.Main()
}
