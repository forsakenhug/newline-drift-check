#include <stdio.h>
#include <string.h>
extern unsigned char rom_in[], rom_out[], rom_in_pos, rom_out_pos;
int __fastcall__ kim_read(int fd, void *buf, unsigned count);
int __fastcall__ kim_write(int fd, const void *buf, unsigned count);

static void dump(const unsigned char *buf, unsigned count) {
    unsigned i;
    for (i = 0; i < count; ++i) {
        printf("%02X", (unsigned)buf[i]);
    }
    putchar('\n');
}

int main(void) {
    unsigned char incoming[7];
    memcpy(rom_in, "Hello\r\n", 7);
    if (kim_read(0, incoming, sizeof incoming) != sizeof incoming || rom_in_pos != 7) return 2;
    if (kim_write(1, "Hello\n", 6) != 6 || rom_out_pos != 7) return 3;
    dump(incoming, sizeof incoming);
    dump(rom_out, rom_out_pos);
    return 0;
}
