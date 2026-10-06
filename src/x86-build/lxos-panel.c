/* lxos-panel.c — the LXOS32 e-paper panel, drawn for real.
 *
 * On the board there is a Waveshare 2.13" panel: 250x122, 1 bit per pixel,
 * fed over SPI. Nothing emulates that controller, so this program is the other
 * half of it: it composes the same frame and streams the raw 1-bit buffer out
 * of the emulated serial port, wrapped in an OSC escape so any text console
 * that shares the line simply ignores it:
 *
 *     ESC ] L X F ; <base64 of 250*122 bits> BEL
 *
 * The page at the other end decodes those bytes and paints them — so what you
 * see is the guest's frame buffer, not a drawing made in JavaScript. A frame
 * goes out when the picture changes, which is what an e-paper refresh costs on
 * the real thing.
 *
 * State comes from /tmp/lxos-state, written by lxos-console on every redraw:
 *     MODE P T N D WORD
 *
 * Build: gcc -m32 -static -Os -o lxos-panel lxos-panel.c
 */
#include <fcntl.h>
#include <termios.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "font.h"
#include "digits.h"

#define PW 250          /* panel width, pixels — the real HAT */
#define PH 122          /* panel height */
#define PLANE ((PW * PH + 7) / 8)   /* 3813 bytes; 30500 bits, padded */

static unsigned char ink[PW * PH];          /* 1 = black on the paper */
static unsigned char pack[PLANE];           /* the same frame, 1 bit per pixel */
static char b64[PLANE * 4 / 3 + 8];   /* 3813 is a multiple of 3: no padding */

static volatile sig_atomic_t stop;
static void on_signal(int s){ (void)s; stop = 1; }

/* The rootfs arrives read-only and lxos-console remounts it; init starts both
   processes at the same moment, so wait for that before writing anything. */
static void logline(const char *msg)
{
    int tries;
    for (tries = 0; tries < 40; tries++){
        FILE *f = fopen("/tmp/lxos-panel.log", "a");
        if (f){ fprintf(f, "%s\n", msg); fclose(f); return; }
        usleep(200000);
    }
}

/* ---------------------------------------------------------------------
   COM2 is the panel's input side. The page writes a picture here and the
   guest puts it on the paper — the same direction data travels on the real
   board, where the host hands the controller a frame over SPI.

       'F' + 3813 bytes   show this frame
       'R'                 back to the status display
   --------------------------------------------------------------------- */
static int imgfd = -1;
static unsigned char img[PLANE];
static int have_img = 0;
static int rx_state = 0, rx_got = 0;

static void image_port_open(void)
{
    struct termios tio;

    imgfd = open("/dev/ttyS1", O_RDONLY | O_NOCTTY | O_NONBLOCK);
    if (imgfd < 0){ logline("fail: open /dev/ttyS1"); return; }
    if (tcgetattr(imgfd, &tio) == 0){
        cfmakeraw(&tio);                 /* no CR/NL translation, no signals */
        tio.c_cc[VMIN] = 0;
        tio.c_cc[VTIME] = 0;
        tcsetattr(imgfd, TCSANOW, &tio);
    }
    logline("ok: /dev/ttyS1 open");
}

static void image_port_poll(void)
{
    unsigned char buf[128];
    int n, i;

    if (imgfd < 0) return;
    while ((n = (int)read(imgfd, buf, sizeof buf)) > 0){
        for (i = 0; i < n; i++){
            unsigned char c = buf[i];
            if (rx_state == 1){
                img[rx_got++] = c;
                if (rx_got == PLANE){ rx_state = 0; have_img = 1; logline("ok: image received"); }
            } else if (c == 'F'){
                rx_state = 1; rx_got = 0;
            } else if (c == 'R'){
                have_img = 0;
            }
        }
    }
}


/* ------------------------------------------------------------------ */
/* drawing on the paper                                               */
/* ------------------------------------------------------------------ */
static void paper_clear(void){ memset(ink, 0, sizeof ink); }

static void paper_px(int x, int y)
{
    if (x >= 0 && x < PW && y >= 0 && y < PH) ink[y * PW + x] = 1;
}

static void paper_rect(int x0, int y0, int x1, int y1)
{
    int x, y;
    for (x = x0; x <= x1; x++){ paper_px(x, y0); paper_px(x, y1); }
    for (y = y0; y <= y1; y++){ paper_px(x0, y); paper_px(x1, y); }
}

static void paper_fill(int x0, int y0, int x1, int y1)
{
    int x, y;
    for (y = y0; y <= y1; y++)
        for (x = x0; x <= x1; x++) paper_px(x, y);
}

static void paper_char(int x, int y, char c, int scale)
{
    const unsigned char *g;
    int gx, gy, sx, sy;

    if (c < 32 || c > 126) c = '?';
    g = FONT8X16[c - 32];
    for (gy = 0; gy < 16; gy++)
        for (gx = 0; gx < 8; gx++)
            if (g[gy] & (1 << (7 - gx)))
                for (sy = 0; sy < scale; sy++)
                    for (sx = 0; sx < scale; sx++)
                        paper_px(x + gx * scale + sx, y + gy * scale + sy);
}

/* the big figures: 9-pixel cells, bold, scaled 2x */
static void paper_digit(int x, int y, char d, int scale)
{
    const unsigned char *g;
    int gx, gy, sx, sy;

    if (d < '0' || d > '9') d = '0';
    g = DIGITS9X16[d - '0'];
    for (gy = 0; gy < 16; gy++)
        for (gx = 0; gx < 9; gx++)
            if (g[gy] & (1 << (8 - gx)))
                for (sy = 0; sy < scale; sy++)
                    for (sx = 0; sx < scale; sx++)
                        paper_px(x + gx * scale + sx, y + gy * scale + sy);
}

static void paper_text(int x, int y, const char *s, int scale)
{
    for (; *s; s++, x += 8 * scale) paper_char(x, y, *s, scale);
}

/* e-paper selected state: the glyph is punched out of a solid block */
static void paper_char_inv(int x, int y, char c)
{
    const unsigned char *g;
    int gx, gy;

    if (c < 32 || c > 126) c = '?';
    g = FONT8X16[c - 32];
    for (gy = 0; gy < 16; gy++)
        for (gx = 0; gx < 8; gx++)
            if (g[gy] & (1 << (7 - gx)))
                if (x + gx >= 0 && x + gx < PW && y + gy >= 0 && y + gy < PH)
                    ink[(y + gy) * PW + x + gx] = 0;
}

static void paper_text_inv(int x, int y, const char *s)
{
    for (; *s; s++, x += 8) paper_char_inv(x, y, *s);
}

static int text_width(const char *s, int scale){ return (int)strlen(s) * 8 * scale; }

static void paper_center(int x0, int x1, int y, const char *s)
{
    paper_text(x0 + (x1 - x0 - text_width(s, 1)) / 2, y, s, 1);
}

/* ------------------------------------------------------------------ */
/* the frame itself                                                   */
/* ------------------------------------------------------------------ */
struct state {
    char mode[16];
    char digit[5];
    char word[24];
};

static void read_state(struct state *st)
{
    FILE *f = fopen("/tmp/lxos-state", "r");
    char line[128];

    strcpy(st->mode, "EASY");
    strcpy(st->digit, "0000");
    strcpy(st->word, "ok");

    if (!f) return;
    if (fgets(line, sizeof line, f)){
        char m[16], w[24];
        int p, t, n, d;
        if (sscanf(line, "%15s %d %d %d %d %23s", m, &p, &t, &n, &d, w) >= 5){
            strcpy(st->mode, m);
            st->digit[0] = '0' + (p % 10);
            st->digit[1] = '0' + (t % 10);
            st->digit[2] = '0' + (n % 10);
            st->digit[3] = '0' + (d % 10);
            strcpy(st->word, (p || t || n || d) ? "check" : "ok");
        }
    }
    fclose(f);
}

static void draw_panel(const struct state *st)
{
    static const char *label = "PTND";
    static const char *pill[3] = { "EASY", "NORMAL", "EXPERT" };
    int i, x;
    char code[40];

    paper_clear();
    paper_rect(0, 0, PW - 1, PH - 1);                /* the panel's own edge */

    paper_text(8, 3, "LXOS32", 1);                    /* header */
    paper_text(PW - 8 - text_width(st->mode, 1), 3, st->mode, 1);
    paper_fill(8, 22, PW - 9, 22);                    /* hairline */

    for (i = 0; i < 4; i++){                          /* P T N D */
        char c[2];
        x = 24 + i * 56;
        c[0] = label[i]; c[1] = 0;
        paper_text(x, 27, c, 1);
        paper_digit(x - 5, 45, st->digit[i], 2);     /* 18x32 figures */
    }

    snprintf(code, sizeof code, "code %s  %s", st->digit, st->word);
    paper_text(20, 80, code, 1);

    for (i = 0; i < 3; i++){                          /* mode pills, tap targets */
        int x0 = 8 + i * 79;
        int x1 = x0 + 74;
        int tx = x0 + (x1 - x0 - text_width(pill[i], 1)) / 2;

        if (strcmp(pill[i], st->mode) == 0){          /* current mode, inverted */
            paper_fill(x0, 99, x1, 118);
            paper_text_inv(tx, 100, pill[i]);
        } else {
            paper_rect(x0, 99, x1, 118);
            paper_text(tx, 100, pill[i], 1);
        }
    }
}

/* ------------------------------------------------------------------ */
/* the wire: 1 bit per pixel, base64, inside an OSC escape            */
/* ------------------------------------------------------------------ */
static void pack_frame(void)
{
    int y, x, b = 0, i;

    memset(pack, 0, sizeof pack);
    for (y = 0; y < PH; y++)
        for (x = 0; x < PW; x++, b++)
            if (ink[y * PW + x]) pack[b >> 3] |= 1 << (7 - (b & 7));
}

static void base64_encode(const unsigned char *in, int len, char *out)
{
    static const char *tbl =
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    int i = 0, o = 0, rem = len % 3, full = len - rem;

    for (; i < full; i += 3){
        int v = (in[i] << 16) | (in[i + 1] << 8) | in[i + 2];
        out[o++] = tbl[(v >> 18) & 63];
        out[o++] = tbl[(v >> 12) & 63];
        out[o++] = tbl[(v >> 6) & 63];
        out[o++] = tbl[v & 63];
    }
    if (rem == 1){
        int v = in[i] << 16;
        out[o++] = tbl[(v >> 18) & 63];
        out[o++] = tbl[(v >> 12) & 63];
        out[o++] = '=';
        out[o++] = '=';
    } else if (rem == 2){
        int v = (in[i] << 16) | (in[i + 1] << 8);
        out[o++] = tbl[(v >> 18) & 63];
        out[o++] = tbl[(v >> 12) & 63];
        out[o++] = tbl[(v >> 6) & 63];
        out[o++] = '=';
    }
    out[o] = 0;
}

int main(void)
{
    struct state st, last;
    unsigned char sent[PLANE];
    int tty, first = 1;
    time_t last_send = 0;

    memset(&last, 0, sizeof last);
    memset(sent, 0xff, sizeof sent);

    signal(SIGTERM, on_signal);
    signal(SIGINT, on_signal);

    image_port_open();

    tty = open("/dev/ttyS0", O_WRONLY | O_NOCTTY);
    if (tty < 0){ logline("fail: open /dev/ttyS0"); return 1; }
    logline("ok: /dev/ttyS0 open");

    while (!stop){
        image_port_poll();
        if (have_img){
            memcpy(pack, img, PLANE);
        } else {
            read_state(&st);
            draw_panel(&st);
            pack_frame();
        }

        if (memcmp(pack, sent, sizeof pack) != 0 || first || time(NULL) - last_send > 15){
            char frame[PLANE * 4 / 3 + 16];
            int len, off = 0;

            base64_encode(pack, PLANE, b64);
            len = snprintf(frame, sizeof frame, "\033]LXF;%s\007", b64);

            /* one frame must arrive whole: the tty buffer is smaller than the
               frame, so this loops until every byte is out */
            while (off < len){
                ssize_t n = write(tty, frame + off, len - off);
                if (n <= 0){ if (n < 0) usleep(20000); else break; continue; }
                off += (int)n;
            }
            if (off == len){
                memcpy(sent, pack, sizeof pack);
                last_send = time(NULL);
                if (first){ logline("ok: first frame sent"); first = 0; }
            }
        }
        memcpy(&last, &st, sizeof st);
        /* while a picture is arriving, poll hard: the UART FIFO is small */
        usleep(rx_state ? 4000 : 300000);
    }
    close(tty);
    return 0;
}
