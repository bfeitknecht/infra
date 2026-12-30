package main

import (
	"bytes"
	"context"
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"crypto/x509/pkix"
	"encoding/hex"
	"encoding/pem"
	"math/big"
	"net"
	"os"
	"os/exec"
	"path/filepath"
	"testing"
	"time"

	"github.com/siderolabs/kms-client/api/kms"
	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/credentials"
	"google.golang.org/grpc/status"
)

// TestFirmware checks that the ESP32 core (firmware/kms) and this server can replace
// each other. KMS_FIRMWARE is the path of the host build.
func TestFirmware(t *testing.T) {
	binary := os.Getenv("KMS_FIRMWARE")
	if binary == "" {
		t.Skip("KMS_FIRMWARE is not set")
	}

	dir, master := t.TempDir(), bytes.Repeat([]byte{7}, masterKeySize)
	secret := bytes.Repeat([]byte{42}, 32)
	certPath, keyPath := filepath.Join(dir, "crt"), filepath.Join(dir, "key")
	roots := writeCert(t, certPath, keyPath)

	// Node B may only connect from another address.
	cmd := exec.Command(binary, hex.EncodeToString(master), nodeA+"=127.0.0.1,"+nodeB+"=127.0.0.2", certPath, keyPath, "14050")
	cmd.Stdout, cmd.Stderr = os.Stdout, os.Stderr

	if err := cmd.Start(); err != nil {
		t.Fatal(err)
	}

	defer func() {
		if cmd.ProcessState == nil {
			_ = cmd.Process.Kill()
			_ = cmd.Wait()
		}
	}()

	dial := func() (kms.KMSServiceClient, *grpc.ClientConn) {
		conn, err := grpc.NewClient("127.0.0.1:14050", grpc.WithTransportCredentials(credentials.NewTLS(&tls.Config{RootCAs: roots})))
		if err != nil {
			t.Fatal(err)
		}

		return kms.NewKMSServiceClient(conn), conn
	}

	client, conn := dial()
	reference := start(t, master, nodeA+","+nodeB)

	ctx, cancel := context.WithTimeout(t.Context(), 10*time.Second)
	defer cancel()

	sealed, err := client.Seal(ctx, &kms.Request{NodeUuid: nodeA, Data: secret}, grpc.WaitForReady(true))
	if err != nil {
		t.Fatal(err)
	}

	got, err := reference.Unseal(t.Context(), &kms.Request{NodeUuid: nodeA, Data: bytes.Clone(sealed.Data)})
	if err != nil || !bytes.Equal(got.Data, secret) {
		t.Fatalf("the Go server cannot open firmware data: %v", err)
	}

	fromGo, err := reference.Seal(t.Context(), &kms.Request{NodeUuid: nodeA, Data: secret})
	if err != nil {
		t.Fatal(err)
	}

	got, err = client.Unseal(t.Context(), &kms.Request{NodeUuid: nodeA, Data: fromGo.Data})
	if err != nil || !bytes.Equal(got.Data, secret) {
		t.Fatalf("the firmware cannot open Go data: %v", err)
	}

	damaged := bytes.Clone(sealed.Data)
	damaged[20] ^= 1

	for name, test := range map[string]struct {
		req  *kms.Request
		want codes.Code
	}{
		"wrong address": {&kms.Request{NodeUuid: nodeB, Data: secret}, codes.PermissionDenied},
		"unknown node":  {&kms.Request{NodeUuid: "00000000-0000-0000-0000-000000000001", Data: secret}, codes.PermissionDenied},
		"short data":    {&kms.Request{NodeUuid: nodeA, Data: secret[:31]}, codes.InvalidArgument},
		"no data":       {&kms.Request{NodeUuid: nodeA}, codes.InvalidArgument},
		"too much data": {&kms.Request{NodeUuid: nodeA, Data: make([]byte, 5000)}, codes.InvalidArgument},
	} {
		if _, err := client.Seal(t.Context(), test.req); status.Code(err) != test.want {
			t.Errorf("%s: %v", name, err)
		}
	}

	if _, err := client.Unseal(t.Context(), &kms.Request{NodeUuid: nodeA, Data: damaged}); status.Code(err) != codes.PermissionDenied {
		t.Errorf("damaged data: %v", err)
	}

	_ = conn.Close()

	// Broken clients must not stop the server.
	for _, junk := range []string{"", "GET / HTTP/1.1\r\n\r\n"} {
		raw, err := net.Dial("tcp", "127.0.0.1:14050")
		if err != nil {
			t.Fatal(err)
		}

		_, _ = raw.Write([]byte(junk))
		_ = raw.Close()

		h2, err := tls.Dial("tcp", "127.0.0.1:14050", &tls.Config{RootCAs: roots, NextProtos: []string{"h2"}})
		if err != nil {
			t.Fatal(err)
		}

		_, _ = h2.Write([]byte(junk))
		_ = h2.Close()
	}

	for range 20 {
		client, conn := dial()
		if _, err := client.Unseal(t.Context(), &kms.Request{NodeUuid: nodeA, Data: bytes.Clone(sealed.Data)}); err != nil {
			t.Fatal(err)
		}

		_ = conn.Close()
	}
}

func writeCert(t *testing.T, certPath, keyPath string) *x509.CertPool {
	t.Helper()

	key, err := ecdsa.GenerateKey(elliptic.P384(), rand.Reader)
	if err != nil {
		t.Fatal(err)
	}

	template := &x509.Certificate{
		// mbedTLS refuses an empty subject.
		SerialNumber: big.NewInt(1), Subject: pkix.Name{CommonName: "kms"}, NotBefore: time.Now().Add(-time.Hour), NotAfter: time.Now().Add(time.Hour),
		IPAddresses: []net.IP{net.IPv4(127, 0, 0, 1)}, IsCA: true, BasicConstraintsValid: true,
	}

	der, err := x509.CreateCertificate(rand.Reader, template, template, &key.PublicKey, key)
	if err != nil {
		t.Fatal(err)
	}

	keyDER, err := x509.MarshalPKCS8PrivateKey(key)
	if err != nil {
		t.Fatal(err)
	}

	for path, block := range map[string]*pem.Block{
		certPath: {Type: "CERTIFICATE", Bytes: der}, keyPath: {Type: "PRIVATE KEY", Bytes: keyDER},
	} {
		if err := os.WriteFile(path, pem.EncodeToMemory(block), 0o600); err != nil {
			t.Fatal(err)
		}
	}

	cert, err := x509.ParseCertificate(der)
	if err != nil {
		t.Fatal(err)
	}

	roots := x509.NewCertPool()
	roots.AddCert(cert)

	return roots
}
