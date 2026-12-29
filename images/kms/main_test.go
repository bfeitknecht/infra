package main

import (
	"bytes"
	"encoding/hex"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/siderolabs/kms-client/api/kms"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/status"
)

const (
	nodeA = "34303639-6433-3938-6437-333032356100"
	nodeB = "35366463-6632-3031-3535-643834646430"
)

func start(t *testing.T, master []byte, nodes string) *service {
	t.Helper()

	svc, err := newService(master, nodes)
	if err != nil {
		t.Fatal(err)
	}

	return svc
}

func TestSealUnseal(t *testing.T) {
	master := bytes.Repeat([]byte{7}, masterKeySize)
	secret := bytes.Repeat([]byte{42}, 32)
	first := start(t, master, nodeA+", "+strings.ToUpper(nodeB))

	sealed, err := first.Seal(t.Context(), &kms.Request{NodeUuid: nodeA, Data: secret})
	if err != nil {
		t.Fatal(err)
	}

	open := func(svc *service, uuid string) ([]byte, error) {
		resp, err := svc.Unseal(t.Context(), &kms.Request{NodeUuid: uuid, Data: bytes.Clone(sealed.Data)})

		return resp.GetData(), err
	}

	// A new server with a copy of the master key: the recovery path.
	if got, err := open(start(t, bytes.Clone(master), nodeA), nodeA); err != nil || !bytes.Equal(got, secret) {
		t.Fatalf("recovery server: %v", err)
	}

	// Another allowed node and a wrong master key get useless data.
	if got, _ := open(first, nodeB); bytes.Equal(got, secret) {
		t.Fatal("node B opened the volume of node A")
	}

	if got, _ := open(start(t, make([]byte, masterKeySize), nodeA), nodeA); bytes.Equal(got, secret) {
		t.Fatal("a wrong master key opened the volume")
	}

	// A blocked node gets an error for both calls. It must never seal.
	blocked := start(t, master, nodeB)
	if _, err := open(blocked, nodeA); status.Code(err) != codes.PermissionDenied {
		t.Fatalf("unseal for a blocked node: %v", err)
	}

	if _, err := blocked.Seal(t.Context(), &kms.Request{NodeUuid: nodeA, Data: secret}); status.Code(err) != codes.PermissionDenied {
		t.Fatalf("seal for a blocked node: %v", err)
	}

	if _, err := newService(master, " , "); err == nil {
		t.Fatal("an empty node list must fail")
	}
}

// This value opens existing disks. If this test fails, do not change the value.
func TestNodeKeyIsStable(t *testing.T) {
	key, err := nodeKey(bytes.Repeat([]byte{7}, masterKeySize), nodeA)
	if err != nil {
		t.Fatal(err)
	}

	if got := hex.EncodeToString(key); got != "593dbe5c480b57e91a7ae232eda740270559d04374183f411f943c7772034809" {
		t.Fatalf("node key changed: %s", got)
	}
}

func TestReadMasterKey(t *testing.T) {
	path := filepath.Join(t.TempDir(), "key")

	for text, ok := range map[string]bool{
		strings.Repeat("ab", 32) + "\n": true,
		strings.Repeat("ab", 31):        false,
		strings.Repeat("zz", 32):        false,
		"":                              false,
	} {
		if err := os.WriteFile(path, []byte(text), 0o600); err != nil {
			t.Fatal(err)
		}

		if _, err := readMasterKey(path); (err == nil) != ok {
			t.Fatalf("%d characters: %v", len(text), err)
		}
	}
}
