/* Which processors let a batch run in 512 bits? The two model tests are cpu.c:57-58 and the
 * predicate is public.h:690; this program runs them over the five Intel server cores named in
 * chapter 11, using the pinned header's own bit values. */
#include <stdio.h>
#include "fastp.h"

enum { WIDE = 2 };
static unsigned long widened(unsigned cpu) { return cpu & (FASTP_MIXED | FASTP_SHORT) ? WIDE : 0; }

/* cpu.c lines 50-58, for an Intel core that has IFMA, as a function of the cpuid model word. */
static unsigned features(unsigned model, int has_ifma) {
  unsigned cpu = FASTP_MULX;
  if (has_ifma) cpu |= FASTP_IFMA | FASTP_TUNED;
  if (has_ifma && model >> 4 != 0x606a) cpu |= FASTP_SPACED; /* on Ice Lake it does not help */
  if (model >> 4 == 0x5065) cpu |= FASTP_TUNED;              /* Skylake and Cascade Lake servers */
  if (model >> 4 == 0x806f) cpu |= FASTP_PACED;              /* Sapphire Rapids */
  if (model >> 4 == 0xc06f) cpu |= FASTP_MIXED;              /* Emerald Rapids */
  if (model >> 4 == 0xa06d) cpu |= FASTP_SHORT;              /* Granite Rapids */
  return cpu;
}

int main(void) {
  struct { const char *name; unsigned model; int ifma; } core[] = {
    {"Cascade Lake",    0x5065u << 4, 0},  /* lacks IFMA (11-machine L39) */
    {"Ice Lake",        0x606au << 4, 1},
    {"Sapphire Rapids", 0x806fu << 4, 1},
    {"Emerald Rapids",  0xc06fu << 4, 1},
    {"Granite Rapids",  0xa06du << 4, 1},
  };
  printf("%-17s %-10s %-6s %s\n", "core", "features", "ifma", "a batch runs in 512 bits");
  for (unsigned i = 0; i < sizeof core / sizeof *core; i++) {
    unsigned f = features(core[i].model, core[i].ifma);
    printf("%-17s 0x%-8x %-6s %s\n", core[i].name, f, core[i].ifma ? "yes" : "no",
           widened(f) ? "yes" : "no");
  }
  return 0;
}
