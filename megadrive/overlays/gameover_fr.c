/* French-only, 13x6 death menu. All pointers refer to verified V332 symbols.
 * Uses the same SMS words, MD attribute conversion, and SGDK CPU transfer
 * as the existing death menu. Does not change its event loop or save logic. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned long u32;

#define SMS ((volatile u8 *)0xe0ff8b1cUL)
#define MD ((volatile u16 *)0xe0ff451aUL)
#define VAR16(a) (*(volatile u16 *)(a))
#define FRAME ((const u8 *)0x5abd7UL)
#define LEFT 10
#define TOP 7
#define WIDTH 13
#define HEIGHT 6
#define BLANK 0x18ff
#define CURSOR 0x1982

typedef void (*cpu_copy)(u32 command, const u16 *source, u32 count, u32 step);
#define COPY ((cpu_copy)0x28b28UL)

/* Existing tile indices 432..444; font order shared with the builder. */
static const u8 title[] = {0,1,2,255,3,4,255,5,6,4}; /* FIN DU JEU */
static const u8 resume[] = {7,8,2,9,1,2,4,6,10};    /* CONTINUER */
static const u8 end[] = {0,1,2};                     /* FIN */

static void word_at(unsigned int x, unsigned int y, u16 w)
{
    volatile u8 *p = SMS + 0x3800 + (TOP+y)*64 + (LEFT+x)*2;
    p[0] = (u8)w;
    p[1] = (u8)(w >> 8);
}

static void text_at(unsigned int x, unsigned int y, const u8 *text, unsigned int len)
{
    while (len--) {
        u8 ch = *text++;
        word_at(x++, y, ch == 255 ? BLANK : (u16)(0x19b0+ch));
    }
}

static u16 read_word(unsigned int x, unsigned int y)
{
    volatile u8 *p = SMS + 0x3800 + (TOP+y)*64 + (LEFT+x)*2;
    return (u16)(p[0] | ((u16)p[1] << 8));
}

static u16 md_tile(u16 w)
{
    return (u16)(16+(w&511) + ((w&0x1000)?0x8000:0) + ((w&0x0800)?0x2000:0)
                 + ((w&0x0600)<<2));
}

static u32 vram_write(u16 plane, unsigned int y)
{
    u32 addr = (u16)(plane + 2*((((TOP+2+y)&(VAR16(0xe0ff4512UL)-1))
               << VAR16(0xe0ff4510UL)) + (LEFT&(VAR16(0xe0ff4514UL)-1))));
    return 0x40000000UL | ((addr&0x3fffUL)<<16) | (addr>>14);
}

void render_french_gameover(void)
{
    unsigned int x,y,kind,outer_y;
    u16 row[WIDTH], back[WIDTH];
    u16 selected = VAR16(0xe0ffe3b4UL);
    for (y=0;y<HEIGHT;y++) {
        outer_y = y==0 ? 0 : (y==HEIGHT-1 ? 6 : 3);
        for (x=0;x<WIDTH;x++) {
            kind = outer_y + (x==0 ? 0 : (x==WIDTH-1 ? 2 : 1));
            word_at(x,y,(u16)(FRAME[2*kind]|((u16)FRAME[2*kind+1]<<8)));
        }
    }
    text_at(2,1,title,sizeof(title));
    text_at(3,3,resume,sizeof(resume));
    text_at(3,4,end,sizeof(end));
    word_at(2,3,selected ? CURSOR : BLANK);
    word_at(2,4,selected ? BLANK : CURSOR);

    /* Black out the extended background rectangle, using the existing
       SGDK CPU copy function and the current plane configuration. */
    for (x=0;x<WIDTH;x++) back[x]=0x6001;
    for (y=0;y<HEIGHT;y++) {
        for (x=0;x<WIDTH;x++) {
            row[x]=md_tile(read_word(x,y));
            MD[(TOP+y)*32+LEFT+x]=row[x];
        }
        COPY(vram_write(VAR16(0xe0ff450eUL),y),back,WIDTH,2);
        COPY(vram_write(VAR16(0xe0ff4508UL),y),row,WIDTH,2);
    }
}
