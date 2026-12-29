// Command kms gives Talos nodes the keys of their encrypted volumes.
//
// Talos sends a random volume passphrase to Seal and stores the answer on the
// disk. At boot it sends that answer to Unseal. This server keeps no state: each
// node key comes from the master key and the hardware UUID of the node. A second
// server with a copy of the master key opens the same volumes.
//
// The UUID is not a secret and the protocol has no login. Limit who can reach the
// port. See docs/OPERATIONS.md section 9.
package main

import (
	"context"
	"crypto/hkdf"
	"crypto/sha256"
	"crypto/tls"
	"encoding/hex"
	"errors"
	"flag"
	"fmt"
	"log"
	"net"
	"os"
	"os/signal"
	"strings"
	"syscall"

	"github.com/siderolabs/kms-client/api/kms"
	"github.com/siderolabs/kms-client/pkg/server"
	"go.uber.org/zap"
	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/credentials"
	"google.golang.org/grpc/status"
)

const masterKeySize = 32

type service struct {
	kms.UnimplementedKMSServiceServer

	nodes map[string]bool
	seal  *server.Server
}

// readMasterKey reads 64 hexadecimal characters. Hex survives a password manager
// and a sheet of paper.
func readMasterKey(path string) ([]byte, error) {
	text, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}

	key, err := hex.DecodeString(strings.TrimSpace(string(text)))
	if err != nil || len(key) != masterKeySize {
		// Never print the content.
		return nil, errors.New("the master key must be 64 hexadecimal characters")
	}

	return key, nil
}

// nodeKey must never change: it opens existing disks.
func nodeKey(master []byte, uuid string) ([]byte, error) {
	return hkdf.Key(sha256.New, master, nil, "infra-kms/v1/"+uuid, 32)
}

func newService(master []byte, nodes string) (*service, error) {
	allowed := map[string]bool{}

	for uuid := range strings.SplitSeq(nodes, ",") {
		if uuid = strings.ToLower(strings.TrimSpace(uuid)); uuid != "" {
			allowed[uuid] = true
		}
	}

	if len(allowed) == 0 {
		return nil, errors.New("--nodes is empty")
	}

	getKey := func(_ context.Context, uuid string) ([]byte, error) { return nodeKey(master, uuid) }

	return &service{nodes: allowed, seal: server.NewServer(zap.NewNop(), getKey)}, nil
}

// check refuses unknown nodes. The library would seal a new volume for them with a
// random key that it then forgets: the volume would be lost at the next boot.
func (s *service) check(call string, req *kms.Request) error {
	req.NodeUuid = strings.ToLower(req.NodeUuid)
	if !s.nodes[req.NodeUuid] {
		log.Printf("%s refused: node %q", call, req.NodeUuid)

		return status.Error(codes.PermissionDenied, "this node is not allowed")
	}

	log.Printf("%s: node %s", call, req.NodeUuid)

	return nil
}

func (s *service) Seal(ctx context.Context, req *kms.Request) (*kms.Response, error) {
	if err := s.check("seal", req); err != nil {
		return nil, err
	}

	return s.seal.Seal(ctx, req)
}

func (s *service) Unseal(ctx context.Context, req *kms.Request) (*kms.Response, error) {
	if err := s.check("unseal", req); err != nil {
		return nil, err
	}

	return s.seal.Unseal(ctx, req)
}

func run() error {
	listen := flag.String("listen", ":4050", "address to listen on")
	keyPath := flag.String("master-key", "", "file with the master key, 64 hexadecimal characters")
	certPath := flag.String("tls-cert", "", "TLS certificate file")
	tlsKeyPath := flag.String("tls-key", "", "TLS key file")
	nodes := flag.String("nodes", "", "allowed node UUIDs, separated by commas")
	flag.Parse()

	master, err := readMasterKey(*keyPath)
	if err != nil {
		return err
	}

	svc, err := newService(master, *nodes)
	if err != nil {
		return err
	}

	cert, err := tls.LoadX509KeyPair(*certPath, *tlsKeyPath)
	if err != nil {
		return err
	}

	// TLS 1.3 with Go's defaults: a post-quantum hybrid key exchange when both
	// sides have it. The passphrases cross the internet.
	creds := credentials.NewTLS(&tls.Config{
		Certificates: []tls.Certificate{cert},
		MinVersion:   tls.VersionTLS13,
	})

	listener, err := net.Listen("tcp", *listen)
	if err != nil {
		return err
	}

	srv := grpc.NewServer(grpc.Creds(creds), grpc.MaxRecvMsgSize(4096), grpc.MaxConcurrentStreams(4))
	kms.RegisterKMSServiceServer(srv, svc)

	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	context.AfterFunc(ctx, srv.Stop)

	log.Printf("listening on %s for %d nodes", *listen, len(svc.nodes))

	return srv.Serve(listener)
}

func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, "kms:", err)
		os.Exit(1)
	}
}
