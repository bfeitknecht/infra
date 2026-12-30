// Run the firmware core on a computer: host MASTER NODES CERT KEY PORT
#include <stdio.h>
#include <stdlib.h>

#include "../main/kms.h"

static char *slurp(const char *path) {
  static char buf[2][4096];
  static int slot;
  char *out = buf[slot++ % 2];
  FILE *f = fopen(path, "r");
  if (!f) exit(2);
  out[fread(out, 1, 4095, f)] = 0;
  fclose(f);
  return out;
}

int main(int argc, char **argv) {
  kms_config cfg = {0};
  if (argc != 6 || kms_parse_master(cfg.master, argv[1]) || kms_parse_nodes(&cfg, argv[2])) return 2;
  setvbuf(stdout, NULL, _IOLBF, 0);
  cfg.cert_pem = slurp(argv[3]);
  cfg.key_pem = slurp(argv[4]);
  return kms_serve(&cfg, argv[5]) ? 1 : 0;
}
