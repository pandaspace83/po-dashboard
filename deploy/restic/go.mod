// restic 0.20.0's own go.mod (from its released source), with three parts raised to their fixed releases (ARCHITECTURE
// 19.5, DEC-111, OPEN-60): golang.org/x/net 0.64.0 and github.com/pkg/sftp 1.13.13, and with them golang.org/x/crypto,
// sys, term and text, as `go get` and `go mod tidy` chose. The Dockerfile puts this file and go.sum over restic's own
// before building. Dependabot proposes newer releases; CI builds restic with them and backs up and restores with it.

module github.com/restic/restic

go 1.26.10

// keep the old behavior for reparse points on windows until handling reparse points has been improved in restic
// https://forum.restic.net/t/windows-junction-backup-with-go1-23-or-later/8940
godebug winsymlink=0
