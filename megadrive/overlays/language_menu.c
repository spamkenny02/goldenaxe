/* Session language in the existing reserved32-byte area, never in SRAM. */
typedef unsigned char u8;typedef unsigned short u16;typedef unsigned long u32;
#define B(a) (*(volatile u8*)(a))
#define W(a) (*(volatile u16*)(a))
#define L(a) (*(volatile u32*)(a))
#define LANGUAGE B(0xffe4c8)
#include "konami_font.inc"
extern const u8 EN_minigame_confirm_font[];
extern const u32 language_pointer_pairs[],language_pointer_count;
static void apply_pointers(void){
 volatile u32*dst;u16 i;
 ((void(*)(void))0x31816)(); /* MEM_pack after the default font was freed. */
 dst=((volatile u32*(*)(u16))0x3189e)((u16)language_pointer_count*4);
 /* The exactV328 boot allocates only the1280-byte DMA queue before this.
  * Own this small block through SGDK so the game's DMA buffer cannot reuse it. */
 if((u32)dst!=0xe0ffe9d4UL){W(0xffe4ca)=0x80;for(;;);}
 for(i=0;i<language_pointer_count;i++)dst[i]=language_pointer_pairs[i*3+LANGUAGE];
}
static void reg(u16 n,u16 v){W(0xc00004)=0x8000|(n<<8)|v;}
static void address(u16 v){L(0xc00004)=0x40000000UL|((u32)(v&0x3fff)<<16)|(v>>14);}
static void color(u16 n,u16 v){L(0xc00004)=0xc0000000UL|((u32)(n*2)<<16);W(0xc00000)=v;}
static void cell(u16 x,u16 y,u16 t){address(0xe000+y*128+x*2);W(0xc00000)=t;}
static void text(u16 x,u16 y,const char*s,u16 tone){while(*s&&x<32)cell(x++,y,700+tone*100+(u8)*s++-32);}
static void rect(u16 x,u16 y,u16 width,u16 height,u16 t){u16 a,b;for(b=0;b<height;b++){address(0xe000+(y+b)*128+x*2);for(a=0;a<width;a++)W(0xc00000)=t;}}
static void blank(void){while(W(0xc00004)&8);while(!(W(0xc00004)&8));}
static u16 pad(void){
 u16 hi,lo;
 B(0xa10009)=0x40;B(0xa10003)=0x40;
 __asm__ volatile("nop\n\tnop");hi=(~B(0xa10003))&63;
 B(0xa10003)=0;
 __asm__ volatile("nop\n\tnop");lo=(~B(0xa10003))&0x30;
 B(0xa10003)=0x40;
 return hi|(lo<<2); /* UDLRBC plus A/Start in bits6/7. */
}
/* Native 4bpp flag tiles: no external bitmap or extra heap allocation. */
static u16 flag_pixel(u16 which,u16 x,u16 y){
 int d1,d2;
 if(!which)return x<16?5:x<32?6:7;
 if(which==2)return y<8||y>=24?7:8;
 d1=(int)x*2-(int)y*3;d2=(int)(47-x)*2-(int)y*3;
 if(d1<0)d1=-d1;if(d2<0)d2=-d2;
 if((x>=21&&x<27)||(y>=14&&y<18))return 7;
 if((x>=19&&x<29)||(y>=12&&y<20))return 6;
 if(d1<4||d2<4)return 7;
 if(d1<12||d2<12)return 6;
 return 5;
}
static void flag_patterns(void){
 u16 which,ty,tx,y,x,tone,part,edge;u32 pixels;
 for(which=0;which<3;which++){
  address((1200+which*24)*32);
  for(ty=0;ty<4;ty++)for(tx=0;tx<6;tx++)for(y=0;y<8;y++){
   pixels=0;for(x=0;x<8;x++)pixels=(pixels<<4)|flag_pixel(which,tx*8+x,ty*8+y);
   L(0xc00000)=pixels;
  }
 }
 for(tone=0;tone<2;tone++){
  address((1120+tone*8)*32);
  for(part=0;part<8;part++)for(y=0;y<8;y++){
   pixels=0;for(x=0;x<8;x++){
    edge=((part<=2)&&y<2)||((part>=5)&&y>=6)||((part==0||part==3||part==5)&&x<2)||((part==2||part==4||part==7)&&x>=6);
    pixels=(pixels<<4)|(edge?(tone?3:4):1);
   }L(0xc00000)=pixels;
  }
 }
}
static void choices(void){
 u16 which,x,y,left,t;
 for(which=0;which<3;which++){
  left=2+which*10;t=1120+(LANGUAGE==which?8:0);
  for(x=1;x<7;x++){cell(left+x,12,t+1);cell(left+x,19,t+6);}
  for(y=1;y<7;y++){cell(left,12+y,t+3);cell(left+7,12+y,t+4);}
  cell(left,12,t);cell(left+7,12,t+2);cell(left,19,t+5);cell(left+7,19,t+7);
  for(y=0;y<4;y++)for(x=0;x<6;x++)cell(left+1+x,14+y,1200+which*24+y*6+x);
 }
}
void language_boot(void){
 u16 c,y,x,t,previous,now,pressed;u32 pixels;
 ((void(*)(void))0x3271c)(); /* Same real VDP reset as acceptedV328. */
 reg(1,0x34);reg(12,0);reg(15,2);
 for(t=0;t<2;t++){address((700+t*100)*32);for(c=0;c<96;c++)for(y=0;y<8;y++){
  pixels=0;for(x=0;x<8;x++)pixels=(pixels<<4)|((font[c*8+y]&(128>>x))?t+2:0);
  L(0xc00000)=pixels;
 }}
 address(1100*32);for(y=0;y<8;y++)L(0xc00000)=0x11111111UL;
 for(y=0;y<8;y++)L(0xc00000)=0x44444444UL;
 color(0,0);color(1,0x200);color(2,0xccc);color(3,0x6ae);color(4,0x644);color(5,0xa00);color(6,0xeee);color(7,0x00c);color(8,0x0ce);flag_patterns();
 rect(0,0,32,28,0);rect(2,3,28,23,1100);
 for(x=1;x<31;x++){text(x,2,"-",1);text(x,26,"-",1);}
 for(y=3;y<26;y++){text(1,y,"|",1);text(30,y,"|",1);}
 text(1,2,"+",1);text(30,2,"+",1);text(1,26,"+",1);text(30,26,"+",1);
 text(7,5,"GOLDEN AXE WARRIOR",1);text(4,9,"LANGUE / LANGUAGE / IDIOMA",0);
 text(4,23,"<  >   +   A / START",0);LANGUAGE=0;choices();reg(1,0x74);
 W(0xffe4ca)=1;previous=pad();
 for(;;){blank();now=pad();pressed=now&~previous;previous=now;
  if(pressed&5){LANGUAGE=LANGUAGE?LANGUAGE-1:2;choices();}
  else if(pressed&10){LANGUAGE=LANGUAGE==2?0:LANGUAGE+1;choices();}
  if(pressed&0xf0)break;
 }
 while(pad())blank();
 reg(1,0x34);while(!(W(0xc00004)&0x200));
 /* Clear every menu tile/map; game margins must never retain menu patterns. */
 ((void(*)(void))0x3271c)();apply_pointers();W(0xffe4ca)=2;
}
void language_minigame_extra(void){
 u16 x,y;u32 pixels;volatile u8*sms=(volatile u8*)0xff8b1c;volatile u32*patterns=(volatile u32*)0xff4b1a;
 if(LANGUAGE!=1)return;
 /* Original English YES/NO has5 glyphs; the existing native path loads4.
  * Install the O at source tile207 / MD tile223, then run that path unchanged. */
 address(223*32);
 for(y=0;y<8;y++){
  u8 bits=EN_minigame_confirm_font[32+y];pixels=0;
  for(x=0;x<8;x++)pixels=(pixels<<4)|(1+((bits>>(7-x))&1)*2);
  sms[207*32+y*4]=255;sms[207*32+y*4+1]=bits;sms[207*32+y*4+2]=sms[207*32+y*4+3]=0;
  patterns[207*8+y]=pixels;L(0xc00000)=pixels;
 }
 W(0xffe4cc)++;
}
