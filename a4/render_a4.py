#!/usr/bin/env python3
"""
Contoh video A4 Cozy Storytelling, render di GitHub Actions.
Adaptasi tema dari referensi TikTok @parentingwi (4 aturan membesarkan anak kuat),
dengan karakter unik: Kiko (anak bertunas daun) dan Ibu Nara.
Animasi 2D digambar per frame dengan Pillow: jalan, melambai, berkedip,
awan bergerak, matahari berputar, hati melayang, bola memantul, tanaman tumbuh.
Voice over Bahasa Indonesia via edge-tts (fallback: tanpa VO bila gagal).
"""
import math, os, subprocess, sys, wave, struct, textwrap, json, shutil
from PIL import Image, ImageDraw, ImageFont

W, H, SS, FPS = 720, 1280, 2, 30
CW, CH = W * SS, H * SS
OUT = os.environ.get("OUT", "hasil-a4-cozy.mp4")
SAMPLE = os.environ.get("SAMPLE") == "1"
WORK = os.path.abspath("a4_work")
os.makedirs(WORK, exist_ok=True)

FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def font(size, bold=True):
    return ImageFont.truetype(FONT_B if bold else FONT_R, int(size * SS))

# ---------- palet cozy ----------
CREAM=(255,243,220); SKY1=(255,214,170); SKY2=(255,243,220)
PEACH=(255,205,170); SKIN=(255,214,178); SKIN2=(198,138,96)
BROWN=(96,62,42); DARK=(62,44,34); TEAL=(47,138,132); TEAL_D=(35,105,100)
MUSTARD=(240,176,64); RED=(224,90,80); GREEN=(104,178,96); GREEN_D=(70,140,74)
PINK=(244,150,160); PURPLE=(146,110,196); ORANGE=(244,140,70); WHITE=(255,253,248)

def S(v): return v * SS
def ease(x): x=max(0.0,min(1.0,x)); return x*x*(3-2*x)
def lerp(a,b,x): return a+(b-a)*x
def clamp(x,a=0.0,b=1.0): return max(a,min(b,x))

SCENES = [
 dict(label="SAYANG ≠ MEMANJAKAN",
      vo="Kalau kita benar-benar sayang anak, jangan biarkan rasa nyaman membuat mereka lemah.",
      subs=["Kalau kita benar-benar sayang anak,", "jangan biarkan rasa nyaman membuat mereka lemah."]),
 dict(label="ATURAN 1 · TETAP HADIR",
      vo="Aturan pertama: ajari anak tetap hadir di hari yang sulit. Bangun, bersiap, dan berangkat, meski lagi malas.",
      subs=["Aturan 1: ajari anak tetap hadir di hari sulit.", "Bangun, bersiap, berangkat — meski lagi malas."]),
 dict(label="ATURAN 2 · DAMPINGI, BUKAN AMBIL ALIH",
      vo="Aturan kedua: jangan selesaikan semua pertengkarannya. Dampingi, latih dia bicara, dan berdamai sendiri.",
      subs=["Aturan 2: jangan selesaikan semua pertengkarannya.", "Dampingi, latih dia bicara dan berdamai sendiri."]),
 dict(label="ATURAN 3 · BELAJAR DARI AKIBAT",
      vo="Aturan ketiga: biarkan anak merasakan akibat pilihannya. Dari situ, ia belajar hati-hati dan bertanggung jawab.",
      subs=["Aturan 3: biarkan anak merasakan akibat pilihannya.", "Dari situ ia belajar hati-hati & bertanggung jawab."]),
 dict(label="ATURAN 4 · BERI KESEMPATAN BERUSAHA",
      vo="Aturan keempat: beri anak kesempatan bekerja dan berusaha. Membawa, menyiram, membantu. Di situlah rasa kuat tumbuh.",
      subs=["Aturan 4: beri anak kesempatan berusaha.", "Membawa, menyiram, membantu — rasa kuat pun tumbuh."]),
 dict(label="CINTA, BUKAN MANJA",
      vo="Besarkan anak dengan cinta, bukan dengan manja. Disiplin hari ini, jadi kekuatan di masa depan.",
      subs=["Besarkan anak dengan cinta, bukan dengan manja.", "Disiplin hari ini, jadi kekuatan di masa depan."]),
]

# ---------- elemen latar ----------
def gradient(top, bottom):
    img = Image.new("RGB", (CW, CH), top)
    d = ImageDraw.Draw(img)
    for y in range(CH):
        x = y / CH
        d.line([(0,y),(CW,y)], fill=tuple(int(lerp(top[i],bottom[i],x)) for i in range(3)))
    return img

BG_DAY = None; BG_SUNSET = None; BG_ROOM = None
def backgrounds():
    global BG_DAY, BG_SUNSET, BG_ROOM
    if BG_DAY is None:
        BG_DAY = gradient((168,216,234), CREAM)
        BG_SUNSET = gradient((250,160,110), (255,226,180))
        BG_ROOM = gradient((255,232,200), (255,243,220))
    return BG_DAY, BG_SUNSET, BG_ROOM

def sun(d, x, y, r, t):
    for i in range(12):
        a = t*0.25 + i*math.pi/6
        d.line([S(x+math.cos(a)*r*1.25), S(y+math.sin(a)*r*1.25),
                S(x+math.cos(a)*r*1.7), S(y+math.sin(a)*r*1.7)], fill=(250,190,80), width=int(S(7)))
    d.ellipse([S(x-r),S(y-r),S(x+r),S(y+r)], fill=(255,205,92), outline=(240,170,60), width=int(S(4)))
    d.ellipse([S(x-r*0.35),S(y-r*0.15),S(x-r*0.15),S(y+r*0.05)], fill=DARK)
    d.ellipse([S(x+r*0.15),S(y-r*0.15),S(x+r*0.35),S(y+r*0.05)], fill=DARK)
    d.arc([S(x-r*0.4),S(y-r*0.1),S(x+r*0.4),S(y+r*0.55)], 15, 165, fill=DARK, width=int(S(4)))

def cloud(d, x, y, s=1.0, col=WHITE):
    for dx,dy,r in [(-45,8,34),(0,-12,46),(48,8,36),(0,14,42)]:
        d.ellipse([S(x+(dx-r)*s),S(y+(dy-r*0.62)*s),S(x+(dx+r)*s),S(y+(dy+r*0.62)*s)], fill=col)

def hills(d, t, ground_y=925, sunset=False):
    off = math.sin(t*0.3)*6
    d.ellipse([S(-260+off),S(ground_y-190),S(430+off),S(ground_y+260)], fill=(168,214,150) if not sunset else (196,168,120))
    d.ellipse([S(330-off),S(ground_y-150),S(1010-off),S(ground_y+280)], fill=(140,200,128) if not sunset else (178,146,104))
    d.rectangle([0,S(ground_y+40),CW,CH], fill=(120,190,112) if not sunset else (160,128,92))
    # bunga kecil
    for i in range(26):
        fx = (i*97) % 700 + 12; fy = ground_y + 90 + (i*53) % 150
        sway = math.sin(t*2+i)*3
        d.line([S(fx),S(fy),S(fx+sway),S(fy-16)], fill=GREEN_D, width=int(S(3)))
        for a in range(5):
            px=fx+sway+math.cos(a*1.256)*7; py=fy-20+math.sin(a*1.256)*7
            d.ellipse([S(px-6),S(py-6),S(px+6),S(py+6)], fill=[PINK,(255,220,120),WHITE][i%3])
        d.ellipse([S(fx+sway-4),S(fy-24),S(fx+sway+4),S(fy-16)], fill=(250,190,80))

def house(d, x, y, s=1.0):
    d.rounded_rectangle([S(x-95*s),S(y-150*s),S(x+95*s),S(y)], radius=S(14*s), fill=(255,240,214), outline=BROWN, width=int(S(4*s)))
    d.polygon([(S(x-120*s),S(y-145*s)),(S(x),S(y-245*s)),(S(x+120*s),S(y-145*s))], fill=RED, outline=BROWN)
    d.rounded_rectangle([S(x-30*s),S(y-105*s),S(x+30*s),S(y)], radius=S(24*s), fill=TEAL, outline=BROWN, width=int(S(4*s)))
    d.ellipse([S(x+12*s),S(y-58*s),S(x+22*s),S(y-48*s)], fill=(255,220,120))
    for wx in (-62,62):
        d.rounded_rectangle([S(x+(wx-24)*s),S(y-128*s),S(x+(wx+24)*s),S(y-80*s)], radius=S(8*s), fill=(190,226,240), outline=BROWN, width=int(S(4*s)))
        d.line([S(x+wx*s),S(y-128*s),S(x+wx*s),S(y-80*s)], fill=BROWN, width=int(S(3*s)))

def tree(d, x, y, t, s=1.0):
    sway = math.sin(t*1.4+x)*4*s
    d.polygon([(S(x-13*s),S(y)),(S(x-6*s),S(y-130*s)),(S(x+6*s),S(y-130*s)),(S(x+13*s),S(y))], fill=BROWN)
    for dx,dy,r in [(-52,-165,58),(0,-215,72),(54,-165,58),(0,-150,64)]:
        d.ellipse([S(x+(dx-r)*s+sway),S(y+(dy-r)*s),S(x+(dx+r)*s+sway),S(y+(dy+r)*s)], fill=GREEN, outline=GREEN_D, width=int(S(3*s)))
    for i,(dx,dy) in enumerate([(-40,-190),(25,-230),(45,-150),(-15,-140)]):
        d.ellipse([S(x+(dx-9)*s+sway),S(y+(dy-9)*s),S(x+(dx+9)*s+sway),S(y+(dy+9)*s)], fill=RED)

def heart(d, x, y, s, col=PINK):
    d.polygon([(S(x),S(y+16*s)),(S(x-20*s),S(y-4*s)),(S(x-10*s),S(y-18*s)),(S(x),S(y-6*s)),
               (S(x+10*s),S(y-18*s)),(S(x+20*s),S(y-4*s))], fill=col)

def bird(d, x, y, t):
    f = math.sin(t*10+x)*6
    d.arc([S(x-22),S(y-10-f),S(x),S(y+10-f)], 200, 340, fill=DARK, width=int(S(4)))
    d.arc([S(x),S(y-10-f),S(x+22),S(y+10-f)], 200, 340, fill=DARK, width=int(S(4)))

# ---------- karakter ----------
def limb(d, x1,y1,x2,y2, col, w=15):
    d.line([S(x1),S(y1),S(x2),S(y2)], fill=col, width=int(S(w)))
    d.ellipse([S(x2-w*0.42),S(y2-w*0.42),S(x2+w*0.42),S(y2+w*0.42)], fill=col)

def face(d, x, y, r, t, skin=SKIN, smile=1.0, look=0):
    blink = (t % 3.1) < 0.13
    for ex in (-0.36, 0.36):
        if blink:
            d.line([S(x+(ex-0.13)*r),S(y-0.05*r),S(x+(ex+0.13)*r),S(y-0.05*r)], fill=DARK, width=int(S(4)))
        else:
            d.ellipse([S(x+(ex-0.11)*r+look),S(y-0.18*r),S(x+(ex+0.11)*r+look),S(y+0.08*r)], fill=DARK)
            d.ellipse([S(x+(ex-0.03)*r+look),S(y-0.14*r),S(x+(ex+0.05)*r+look),S(y-0.05*r)], fill=WHITE)
    for cx in (-0.58, 0.58):
        d.ellipse([S(x+(cx-0.2)*r),S(y+0.12*r),S(x+(cx+0.2)*r),S(y+0.38*r)], fill=(250,170,160))
    if smile >= 0:
        d.arc([S(x-0.34*r),S(y+0.02*r),S(x+0.34*r),S(y+(0.35+0.3*smile)*r)], 15, 165, fill=DARK, width=int(S(4.5)))
    else:
        d.arc([S(x-0.3*r),S(y+0.42*r),S(x+0.3*r),S(y+0.85*r)], 200, 340, fill=DARK, width=int(S(4.5)))

def kiko(d, x, gy, t, s=1.0, walk=0.0, arm_l=None, arm_r=None, smile=1.0, look=0, carry=False):
    """Kiko: anak kecil, tunas daun di kepala, overall mustard, sepatu merah."""
    bob = abs(math.sin(t*7))*7*s if walk else math.sin(t*2.2)*2.5*s
    hip_y = gy - 118*s - bob; sh_y = gy - 205*s - bob; head_y = gy - 262*s - bob; r = 56*s
    sw = math.sin(t*7)*30*s if walk else 0
    # kaki
    for side, ph in [(-1,sw),(1,-sw)]:
        fx = x + side*24*s + ph; fy = gy - (abs(math.cos(t*7))*10*s if walk and side>0 else 0)
        limb(d, x+side*18*s, hip_y, fx, fy-12*s, MUSTARD, 24*s)
        d.rounded_rectangle([S(fx-17*s),S(fy-16*s),S(fx+24*s),S(fy)], radius=S(9*s), fill=RED, outline=BROWN, width=int(S(3*s)))
    # badan overall
    d.rounded_rectangle([S(x-46*s),S(sh_y),S(x+46*s),S(hip_y+16*s)], radius=S(24*s), fill=MUSTARD, outline=BROWN, width=int(S(4*s)))
    d.rounded_rectangle([S(x-46*s),S(sh_y),S(x+46*s),S(sh_y+42*s)], radius=S(20*s), fill=(255,248,230), outline=BROWN, width=int(S(3*s)))
    d.rectangle([S(x-34*s),S(sh_y+34*s),S(x-14*s),S(hip_y-20*s)], fill=MUSTARD)
    d.rectangle([S(x+14*s),S(sh_y+34*s),S(x+34*s),S(hip_y-20*s)], fill=MUSTARD)
    for bx in (-24,24):
        d.ellipse([S(x+(bx-7)*s),S(sh_y+40*s),S(x+(bx+7)*s),S(sh_y+54*s)], fill=TEAL, outline=BROWN, width=int(S(2.5*s)))
    d.rounded_rectangle([S(x-20*s),S(hip_y-46*s),S(x+20*s),S(hip_y-8*s)], radius=S(8*s), outline=BROWN, width=int(S(3*s)))
    # lengan
    def arm(side, ang):
        if ang is None: ang = (0.5 + (math.sin(t*7)*0.55 if walk else math.sin(t*2.2)*0.08)) * side
        ex = x + side*44*s + math.sin(ang)*62*s; ey = sh_y + 18*s + math.cos(ang)*62*s
        limb(d, x+side*42*s, sh_y+16*s, ex, ey, (255,248,230), 21*s)
        d.ellipse([S(ex-11*s),S(ey-11*s),S(ex+11*s),S(ey+11*s)], fill=SKIN, outline=BROWN, width=int(S(2.5*s)))
        return ex, ey
    hl = arm(-1, arm_l); hr = arm(1, arm_r)
    # kepala
    d.ellipse([S(x-r),S(head_y-r),S(x+r),S(head_y+r)], fill=SKIN, outline=BROWN, width=int(S(4*s)))
    d.pieslice([S(x-r),S(head_y-r-6*s),S(x+r),S(head_y+r*0.55)], 180, 360, fill=BROWN)
    d.ellipse([S(x-r),S(head_y-r*0.62),S(x-r*0.55),S(head_y-r*0.1)], fill=BROWN)
    d.ellipse([S(x+r*0.55),S(head_y-r*0.62),S(x+r),S(head_y-r*0.1)], fill=BROWN)
    # tunas daun unik, bergoyang
    wig = math.sin(t*3.2)*7*s
    d.line([S(x),S(head_y-r+4*s),S(x+wig),S(head_y-r-34*s)], fill=GREEN_D, width=int(S(6*s)))
    for side in (-1,1):
        lx, ly = x+wig+side*26*s, head_y-r-44*s
        d.polygon([(S(x+wig),S(head_y-r-30*s)),(S(lx),S(ly-16*s)),(S(lx+side*16*s),S(ly+8*s)),(S(x+wig+side*8*s),S(head_y-r-20*s))],
                  fill=GREEN, outline=GREEN_D)
    face(d, x, head_y+8*s, r, t, smile=smile, look=look)
    for i,fx in enumerate((-30,-18,20,32)):
        d.ellipse([S(x+fx*s-2.5*s),S(head_y+20*s+(i%2)*7*s),S(x+fx*s+2.5*s),S(head_y+25*s+(i%2)*7*s)], fill=(210,140,90))
    return hl, hr

def mom(d, x, gy, t, s=1.0, arm_l=None, arm_r=None, smile=1.0, kneel=0.0, look=0):
    """Ibu Nara: sanggul + syal oranye, gaun teal, celemek krem."""
    drop = kneel*70*s
    bob = math.sin(t*2.0)*2*s
    hip_y = gy - 215*s + drop - bob; sh_y = gy - 345*s + drop - bob; head_y = gy - 425*s + drop - bob; r = 62*s
    # gaun
    d.polygon([(S(x-52*s),S(sh_y)),(S(x+52*s),S(sh_y)),(S(x+92*s),S(gy-8*s)),(S(x-92*s),S(gy-8*s))], fill=TEAL, outline=TEAL_D)
    d.polygon([(S(x-38*s),S(sh_y+70*s)),(S(x+38*s),S(sh_y+70*s)),(S(x+58*s),S(gy-16*s)),(S(x-58*s),S(gy-16*s))], fill=(255,248,230))
    d.ellipse([S(x-16*s),S(hip_y+58*s),S(x+16*s),S(hip_y+90*s)], outline=PINK, width=int(S(4*s)))
    for side in (-1,1):
        d.rounded_rectangle([S(x+side*44*s-20*s),S(gy-18*s),S(x+side*44*s+26*s),S(gy)], radius=S(9*s), fill=BROWN)
    def arm(side, ang):
        if ang is None: ang = (0.55 + math.sin(t*2.0)*0.07) * side
        ex = x + side*50*s + math.sin(ang)*105*s; ey = sh_y + 26*s + math.cos(ang)*105*s
        limb(d, x+side*48*s, sh_y+22*s, ex, ey, TEAL, 26*s)
        d.ellipse([S(ex-13*s),S(ey-13*s),S(ex+13*s),S(ey+13*s)], fill=SKIN, outline=BROWN, width=int(S(2.5*s)))
        return ex, ey
    hl = arm(-1, arm_l); hr = arm(1, arm_r)
    # kepala + sanggul + syal
    d.ellipse([S(x-30*s),S(head_y-r-38*s),S(x+30*s),S(head_y-r+22*s)], fill=BROWN, outline=DARK, width=int(S(3*s)))
    d.ellipse([S(x-r),S(head_y-r),S(x+r),S(head_y+r)], fill=SKIN, outline=BROWN, width=int(S(4*s)))
    d.pieslice([S(x-r),S(head_y-r-4*s),S(x+r),S(head_y+r*0.5)], 180, 360, fill=BROWN)
    d.arc([S(x-r),S(head_y-r-10*s),S(x+r),S(head_y+r*0.35)], 185, 355, fill=ORANGE, width=int(S(17*s)))
    d.polygon([(S(x+r*0.72),S(head_y-r*0.55)),(S(x+r*1.05),S(head_y-r*0.1)),(S(x+r*0.6),S(head_y-r*0.05))], fill=ORANGE, outline=BROWN)
    face(d, x, head_y+10*s, r, t+0.7, smile=smile, look=look)
    return hl, hr

def friend(d, x, gy, t, s=1.0, arm_l=None, arm_r=None, smile=1.0):
    bob = math.sin(t*2.4+1)*2.5*s
    hip_y=gy-112*s-bob; sh_y=gy-196*s-bob; head_y=gy-250*s-bob; r=53*s
    for side in (-1,1):
        limb(d, x+side*17*s, hip_y, x+side*23*s, gy-12*s, (90,110,170), 23*s)
        d.rounded_rectangle([S(x+side*23*s-16*s),S(gy-16*s),S(x+side*23*s+23*s),S(gy)], radius=S(9*s), fill=TEAL_D, outline=BROWN, width=int(S(3*s)))
    d.rounded_rectangle([S(x-44*s),S(sh_y),S(x+44*s),S(hip_y+14*s)], radius=S(22*s), fill=PURPLE, outline=BROWN, width=int(S(4*s)))
    d.ellipse([S(x-17*s),S(sh_y+34*s),S(x+17*s),S(sh_y+68*s)], fill=(255,220,120))
    def arm(side, ang):
        if ang is None: ang=0.5*side
        ex=x+side*42*s+math.sin(ang)*58*s; ey=sh_y+16*s+math.cos(ang)*58*s
        limb(d, x+side*40*s, sh_y+14*s, ex, ey, PURPLE, 20*s)
        d.ellipse([S(ex-10*s),S(ey-10*s),S(ex+10*s),S(ey+10*s)], fill=SKIN2, outline=BROWN, width=int(S(2.5*s)))
        return ex,ey
    hl=arm(-1,arm_l); hr=arm(1,arm_r)
    d.ellipse([S(x-r),S(head_y-r),S(x+r),S(head_y+r)], fill=SKIN2, outline=BROWN, width=int(S(4*s)))
    for i in range(7):
        a=math.pi*(0.05+i*0.15); cx=x+math.cos(a)*r*0.82; cy=head_y-math.sin(a)*r*0.82
        d.ellipse([S(cx-19*s),S(cy-19*s),S(cx+19*s),S(cy+19*s)], fill=DARK)
    face(d, x, head_y+8*s, r, t+1.3, skin=SKIN2, smile=smile)
    return hl,hr

def ball(d, x, y, r, t):
    d.ellipse([S(x-r),S(y-r),S(x+r),S(y+r)], fill=RED, outline=BROWN, width=int(S(4)))
    d.arc([S(x-r),S(y-r),S(x+r),S(y+r)], int(t*140)%360, int(t*140)%360+140, fill=WHITE, width=int(S(9)))
    d.arc([S(x-r*0.6),S(y-r),S(x+r*0.6),S(y+r)], 90, 270, fill=WHITE, width=int(S(6)))

def plant(d, x, gy, t, grow=1.0, wilt=0.0):
    d.polygon([(S(x-42),S(gy-64)),(S(x+42),S(gy-64)),(S(x+32),S(gy)),(S(x-32),S(gy))], fill=(206,116,74), outline=BROWN)
    d.rounded_rectangle([S(x-48),S(gy-80),S(x+48),S(gy-56)], radius=S(8), fill=(224,138,92), outline=BROWN, width=int(S(3)))
    h = 130*grow; lean = wilt*36
    d.line([S(x),S(gy-76),S(x+lean),S(gy-76-h)], fill=GREEN_D, width=int(S(7)))
    for i in range(5):
        fy = gy-96-i*26*grow; side = -1 if i%2==0 else 1
        lx = x+lean*(i/5)+side*(44-6*i)*grow; droop = wilt*26
        d.polygon([(S(x+lean*(i/5)),S(fy)),(S(lx),S(fy-20+droop)),(S(lx+side*14),S(fy+12+droop))], fill=GREEN, outline=GREEN_D)
    if grow > 0.75:
        fx, fy = x+lean, gy-86-h
        for a in range(6):
            px=fx+math.cos(a*1.047+t*0.6)*20; py=fy+math.sin(a*1.047+t*0.6)*20
            d.ellipse([S(px-15),S(py-15),S(px+15),S(py+15)], fill=PINK, outline=(220,110,130), width=int(S(3)))
        d.ellipse([S(fx-14),S(fy-14),S(fx+14),S(fy+14)], fill=(255,220,110), outline=BROWN, width=int(S(3)))

# ---------- teks ----------
def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        trial = (cur+" "+w_).strip()
        if draw.textlength(trial, font=fnt) <= S(max_w): cur = trial
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

def texts(img, scene, t, dur):
    d = ImageDraw.Draw(img, "RGBA")
    # label atas
    f = font(30); tw = d.textlength(scene["label"], font=f)
    while tw > S(610):
        f = font(f.size/SS-2); tw = d.textlength(scene["label"], font=f)
    pad = 26; x0 = (CW-tw)/2 - S(pad)
    d.rounded_rectangle([x0, S(54), x0+tw+S(pad*2), S(54+62)], radius=S(31), fill=(62,44,34,215))
    d.text(((CW-tw)/2, S(68)), scene["label"], font=f, fill=(255,226,160))
    # subtitle bawah, berganti di tengah scene
    idx = 0 if t < dur*0.52 else 1
    sub = scene["subs"][min(idx, len(scene["subs"])-1)]
    f2 = font(37); lines = wrap(d, sub, f2, 600)
    lh = 50; box_h = lh*len(lines)+36; y0 = CH - S(70+box_h)
    d.rounded_rectangle([S(38), y0, CW-S(38), y0+S(box_h)], radius=S(26), fill=(255,253,248,232), outline=(96,62,42,255), width=int(S(3)))
    for i, ln in enumerate(lines):
        lw = d.textlength(ln, font=f2)
        d.text(((CW-lw)/2, y0+S(18+i*lh)), ln, font=f2, fill=DARK)
    return img

# ---------- adegan ----------
def render_scene(idx, t, dur):
    day, sunset, room = backgrounds()
    p = clamp(t/dur)
    if idx == 0:
        img = room.copy(); d = ImageDraw.Draw(img, "RGBA")
        # jendela + tirai
        d.rounded_rectangle([S(70),S(210),S(650),S(660)], radius=S(28), fill=(190,226,240), outline=BROWN, width=int(S(8)))
        sun(d, 540, 330, 52, t); cloud(d, 220+math.sin(t*0.5)*18, 330, 0.8); cloud(d, 400, 470, 0.6)
        d.line([S(360),S(210),S(360),S(660)], fill=BROWN, width=int(S(7)))
        for cx in (70,650):
            d.polygon([(S(cx),S(200)),(S(cx+(90 if cx<360 else -90)),S(200)),(S(cx+(55 if cx<360 else -55)),S(680)),(S(cx),S(680))], fill=PINK, outline=(220,110,130))
        d.rectangle([0,S(930),CW,CH], fill=(238,196,150))
        d.ellipse([S(90),S(960),S(630),S(1110)], fill=(250,214,190), outline=PINK, width=int(S(6)))
        # ibu jongkok memeluk Kiko, hati melayang
        hug = ease(clamp(t/1.2))
        mom(d, 300, 1035, t, 1.05, arm_l=lerp(0.6,-0.85,hug), arm_r=lerp(-0.6,0.95,hug), kneel=0.55)
        kiko(d, 470, 1035, t, 1.0, arm_l=lerp(-0.5,-1.25,hug), arm_r=lerp(0.5,0.85,hug))
        for i in range(6):
            hy = 640 - ((t*55 + i*95) % 330); hx = 385 + math.sin(t*2+i*1.7)*55
            heart(d, hx, hy, 0.8+0.25*math.sin(t*3+i), PINK if i%2 else RED)
    elif idx == 1:
        img = room.copy(); d = ImageDraw.Draw(img, "RGBA")
        # jendela dibuka: cahaya masuk makin terang
        light = ease(clamp((t-0.8)/2.0))
        d.rounded_rectangle([S(330),S(200),S(660),S(600)], radius=S(24), fill=tuple(int(lerp((120,140,170)[i],(190,226,240)[i],light)) for i in range(3)), outline=BROWN, width=int(S(8)))
        sun(d, 545, lerp(520,330,light), 48, t)
        if light > 0.1:
            d.polygon([(S(345),S(590)),(S(650),S(590)),(S(560),S(930)),(S(210),S(930))], fill=(255,230,150,int(90*light)))
        # jam dinding
        d.ellipse([S(95),S(235),S(215),S(355)], fill=WHITE, outline=BROWN, width=int(S(7)))
        d.line([S(155),S(295),S(155),S(255)], fill=DARK, width=int(S(7)))
        d.line([S(155),S(295),S(190),S(310)], fill=RED, width=int(S(6)))
        d.rectangle([0,S(930),CW,CH], fill=(238,196,150))
        # kasur + Kiko bangun lalu jalan membawa tas
        d.rounded_rectangle([S(55),S(800),S(430),S(935)], radius=S(24), fill=TEAL, outline=TEAL_D, width=int(S(5)))
        d.rounded_rectangle([S(70),S(755),S(215),S(825)], radius=S(24), fill=WHITE, outline=BROWN, width=int(S(4)))
        d.rounded_rectangle([S(55),S(680),S(105),S(935)], radius=S(16), fill=BROWN)
        wake = ease(clamp((t-1.0)/1.6))
        if wake < 1:
            # masih mengantuk di kasur
            kiko(d, 300, lerp(825,1035,wake), t, 0.95, arm_l=-2.4+math.sin(t*2)*0.15, arm_r=2.4-math.sin(t*2)*0.15,
                 smile=lerp(-0.6,1.0,wake))
            d.text((S(400),S(640-((t*30)%60))), "z", font=font(44), fill=(120,120,170))
            d.text((S(445),S(590-((t*30)%60))), "z", font=font(58), fill=(120,120,170))
        else:
            wx = lerp(300, 560, ease(clamp((t-2.6)/max(dur-3.2,1))))
            walking = 1.0 if t < dur-0.7 else 0.0
            # tas sekolah di punggung (digambar sebelum Kiko)
            d.rounded_rectangle([S(wx-92),S(800),S(wx-40),S(915)], radius=S(20), fill=PURPLE, outline=BROWN, width=int(S(4)))
            d.rounded_rectangle([S(wx-82),S(862),S(wx-50),S(908)], radius=S(12), fill=PINK)
            kiko(d, wx, 1035, t, 1.0, walk=walking, arm_r=-2.6+math.sin(t*5)*0.35 if not walking else None)
        mom(d, 140, 1035, t, 0.92, arm_r=lerp(-0.6,-2.2,ease(clamp(t/1.5))))
    elif idx == 2:
        img = day.copy(); d = ImageDraw.Draw(img, "RGBA")
        sun(d, 600, 250, 55, t)
        cloud(d, (140+t*22)%820-60, 300, 0.9); cloud(d, (520+t*15)%820-60, 430, 0.65)
        hills(d, t); tree(d, 92, 1005, t, 0.95); house(d, 590, 985, 0.72)
        bird(d, (t*60)%820-50, 360+math.sin(t*2)*16, t)
        # Kiko & teman rebutan bola -> berdamai
        fight = 1-ease(clamp((t-dur*0.45)/1.4))
        kx = lerp(300, 245, 1-fight); fx = lerp(450, 505, 1-fight)
        shake = math.sin(t*16)*5*fight
        kiko(d, kx+shake, 1035, t, 1.0, arm_r=lerp(1.9,0.9,1-fight), smile=lerp(-0.7,1.0,1-fight), look=6)
        friend(d, fx-shake, 1035, t, 1.0, arm_l=lerp(-1.9,-0.9,1-fight), smile=lerp(-0.7,1.0,1-fight))
        if fight > 0.4:
            ball(d, 375, 800+math.sin(t*16)*4, 42, t)
            for i,a in enumerate((0.6,2.2,3.8,5.4)):
                d.line([S(375+math.cos(a)*62),S(800+math.sin(a)*62),S(375+math.cos(a)*82),S(800+math.sin(a)*82)], fill=ORANGE, width=int(S(6)))
        else:
            bx = 375+math.sin(t*2.2)*70; by = 965-abs(math.sin(t*3.4))*95
            d.ellipse([S(bx-34),S(1008),S(bx+34),S(1024)], fill=(0,0,0,50))
            ball(d, bx, by, 40, t)
            heart(d, 375, 700+math.sin(t*3)*10, 1.0, PINK)
        # ibu jongkok mendampingi di samping, tidak mengambil alih
        mom(d, 118, 1035, t, 0.9, kneel=0.5, arm_r=1.25+math.sin(t*2.5)*0.12)
    elif idx == 3:
        img = day.copy(); d = ImageDraw.Draw(img, "RGBA")
        sun(d, 110, 255, 52, t)
        cloud(d, (300+t*18)%820-60, 320, 0.85)
        hills(d, t); house(d, 610, 990, 0.66); tree(d, 655, 1005, t, 0.72)
        # tanaman layu -> Kiko menyiram -> tegak berbunga
        care = ease(clamp((t-dur*0.38)/2.2))
        plant(d, 485, 1045, t, grow=lerp(0.45,1.05,care), wilt=1-care)
        kiko(d, 285, 1035, t, 1.02, arm_r=lerp(0.5,1.55,care), smile=lerp(-0.3,1.0,care), look=6)
        if care > 0.05 and care < 0.98:
            # gayung + air
            gx, gy = 400, 775
            d.polygon([(S(gx-42),S(gy)),(S(gx+42),S(gy)),(S(gx+30),S(gy+62)),(S(gx-30),S(gy+62))], fill=TEAL, outline=TEAL_D)
            d.line([S(gx+38),S(gy+8),S(gx+86),S(gy-28)], fill=TEAL_D, width=int(S(13)))
            for i in range(14):
                dx = gx+86+ (i*37)%70; dy = gy-20+ ((t*260+i*53)%190)
                d.ellipse([S(dx-5),S(dy-9),S(dx+5),S(dy+9)], fill=(110,190,240))
        if care >= 0.98:
            for i in range(5):
                heart(d, 485+math.sin(t*2.4+i*1.9)*80, 690-((t*45+i*70)%190), 0.7, PINK)
        mom(d, 118, 1035, t, 0.9, arm_l=-0.35, arm_r=0.9+math.sin(t*2)*0.1)
    elif idx == 4:
        img = day.copy(); d = ImageDraw.Draw(img, "RGBA")
        sun(d, 605, 250, 55, t)
        cloud(d, (180+t*20)%820-60, 310, 0.9); cloud(d, (560+t*13)%820-60, 450, 0.6)
        hills(d, t); tree(d, 88, 1005, t, 1.0); house(d, 610, 985, 0.66)
        plant(d, 600, 1045, t, grow=1.0, wilt=0)
        plant(d, 150, 1050, t, grow=0.8, wilt=0)
        # Kiko berjalan membawa keranjang apel, lalu bangga
        pwalk = ease(clamp(t/(dur*0.62)))
        kx = lerp(170, 400, pwalk)
        proud = ease(clamp((t-dur*0.68)/1.0))
        if proud < 1:
            kiko(d, kx, 1035, t, 1.02, walk=1.0 if pwalk<1 else 0.0,
                 arm_l=-1.15, arm_r=1.15)
            # keranjang di depan
            bx, by = kx, 865+abs(math.sin(t*7))*6
            d.polygon([(S(bx-62),S(by)),(S(bx+62),S(by)),(S(bx+46),S(by+72)),(S(bx-46),S(by+72))], fill=(206,160,96), outline=BROWN)
            for i,ax in enumerate((-36,0,36)):
                d.ellipse([S(bx+ax-24),S(by-34),S(bx+ax+24),S(by+14)], fill=RED, outline=BROWN, width=int(S(3)))
                d.ellipse([S(bx+ax+2),S(by-46),S(bx+ax+26),S(by-28)], fill=GREEN)
            d.arc([S(bx-58),S(by-58),S(bx+58),S(by+30)], 180, 360, fill=BROWN, width=int(S(7)))
        else:
            kiko(d, 400, 1035-abs(math.sin(t*6))*16*proud, t, 1.05,
                 arm_l=lerp(-1.15,-2.75,proud), arm_r=lerp(1.15,2.75,proud))
            for i in range(8):
                a=i*0.785+t*0.8
                d.line([S(400+math.cos(a)*150),S(750+math.sin(a)*150),S(400+math.cos(a)*185),S(750+math.sin(a)*185)], fill=(250,190,80), width=int(S(8)))
        # ibu tepuk tangan
        clap = math.sin(t*9)*0.35
        mom(d, 205, 1035, t, 0.95, arm_l=-1.05+clap, arm_r=1.05-clap)
    else:
        img = sunset.copy(); d = ImageDraw.Draw(img, "RGBA")
        sun(d, 520, 430, 72, t)
        cloud(d, (150+t*14)%820-60, 300, 0.9, (255,230,205)); cloud(d, (520+t*10)%820-60, 420, 0.7, (255,230,205))
        hills(d, t, sunset=True); tree(d, 95, 1005, t, 1.0); house(d, 610, 990, 0.7)
        bird(d, (t*55)%820-50, 380+math.sin(t*2)*14, t)
        bird(d, (t*55+180)%820-50, 440+math.cos(t*2)*12, t+1)
        # jalan berdua bergandengan menuju rumah
        wx = lerp(215, 330, ease(p))
        mom(d, wx, 1035, t, 1.0, arm_r=1.05)
        kiko(d, wx+168, 1035, t, 1.0, walk=1.0 if p<0.92 else 0.0, arm_l=-1.25, arm_r=-2.5+math.sin(t*5)*0.4 if p>=0.92 else None)
        for i in range(5):
            heart(d, wx+85+math.sin(t*2+i*2.1)*45, 630-((t*42+i*80)%210), 0.75, PINK if i%2 else RED)
    # kamera: zoom pelan + geser halus
    zoom = 1.0 + 0.055*p
    nw, nh = int(CW*zoom), int(CH*zoom)
    big = img.resize((nw, nh), Image.LANCZOS)
    ox = int((nw-CW)/2 + math.sin(p*math.pi)*10*SS)
    oy = int((nh-CH)/2)
    img = big.crop((ox, oy, ox+CW, oy+CH))
    img = texts(img, SCENES[idx], t, dur)
    return img.resize((W, H), Image.LANCZOS)

# ---------- audio ----------
def make_music(path, seconds):
    sr = 44100; chords = [[261.6,329.6,392.0],[220.0,261.6,329.6],[174.6,220.0,261.6],[196.0,246.9,293.7]]
    frames = bytearray()
    total = int(seconds*sr)
    for n in range(total):
        tt = n/sr; bar = int(tt//2.4) % 4; step = int((tt%2.4)//0.6)
        f = chords[bar][step % 3] * (2 if step == 3 else 1)
        env = math.exp(-((tt%0.6))*3.2)
        v = (math.sin(2*math.pi*f*tt)*0.55 + math.sin(2*math.pi*f*2*tt)*0.18) * env
        bass = math.sin(2*math.pi*chords[bar][0]/2*tt) * 0.16 * math.exp(-((tt%2.4))*1.1)
        s = max(-1.0, min(1.0, (v+bass)*0.5))
        frames += struct.pack("<h", int(s*32767))
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(bytes(frames))

def probe_dur(path):
    try:
        out = subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration",
                                       "-of","csv=p=0",path], text=True)
        return float(out.strip())
    except Exception:
        return 0.0

def make_vo():
    """edge-tts per scene; return list of (path or None, duration)."""
    results = []
    exe = shutil.which("edge-tts")
    for i, sc in enumerate(SCENES):
        path = os.path.join(WORK, f"vo{i}.mp3")
        ok = False
        if exe:
            for voice in ("id-ID-GadisNeural", "id-ID-ArdiNeural"):
                try:
                    subprocess.run([exe,"--voice",voice,"--rate=-4%","--text",sc["vo"],
                                    "--write-media",path], check=True, timeout=90,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    if os.path.getsize(path) > 3000: ok = True; break
                except Exception:
                    pass
        if not ok:
            try:
                from gtts import gTTS
                gTTS(sc["vo"], lang="id").save(path)
                ok = os.path.getsize(path) > 3000
            except Exception:
                ok = False
        dur = probe_dur(path) if ok else 0.0
        print(f"scene {i}: vo={'ok' if ok else 'GAGAL'} dur={dur:.1f}s", flush=True)
        results.append((path if ok else None, dur))
    return results

def main():
    if SAMPLE:
        for i in range(6):
            render_scene(i, 3.4, 7.0).save(f"sample_{i}.png")
        print("sample selesai"); return
    vo = make_vo()
    durations = [max(6.5, d+1.1) if d else 7.0 for _, d in vo]
    total = sum(durations)
    print("durasi scene:", [round(x,1) for x in durations], "total", round(total,1), flush=True)
    music = os.path.join(WORK, "music.wav"); make_music(music, total+1)
    # gabung VO dengan jeda sesuai durasi scene
    inputs, filters = [], []
    for i,(path,d) in enumerate(vo):
        if path:
            start = sum(durations[:i]) + 0.45
            inputs += ["-i", path]
            filters.append(f"[{len(inputs)//2}:a]adelay={int(start*1000)}|{int(start*1000)},volume=1.15[vo{i}]")
    # musik sebagai input terakhir
    music_idx = sum(1 for p,_ in vo if p) + 1
    inputs += ["-i", music]
    filters.append(f"[{music_idx}:a]volume=0.32[mus]")
    labels = "".join(f"[vo{i}]" for i,(p,_) in enumerate(vo) if p) + "[mus]"
    n_in = sum(1 for p,_ in vo if p) + 1
    filters.append(f"{labels}amix=inputs={n_in}:duration=first:dropout_transition=0,alimiter=limit=0.95[aout]")
    cmd = ["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),
           "-i","-"] + inputs + ["-filter_complex",";".join(filters),
           "-map","0:v","-map","[aout]","-c:v","libx264","-pix_fmt","yuv420p","-crf","20",
           "-preset","medium","-c:a","aac","-b:a","160k","-t",f"{total:.2f}",
           "-movflags","+faststart", OUT]
    print("ffmpeg:", " ".join(cmd), flush=True)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    prev = None; frame_no = 0
    for i, dur in enumerate(durations):
        n = int(dur*FPS)
        for f in range(n):
            t = f/FPS
            img = render_scene(i, t, dur)
            if prev is not None and f < 12:  # crossfade 0,4 detik
                img = Image.blend(prev, img, (f+1)/13)
            proc.stdin.write(img.tobytes()); frame_no += 1
            if f == n-1: prev = img
        print(f"scene {i} selesai ({frame_no} frame)", flush=True)
    proc.stdin.close(); proc.wait()
    if proc.returncode != 0: sys.exit(proc.returncode)
    print("SELESAI:", OUT, os.path.getsize(OUT), "bytes")

if __name__ == "__main__":
    main()
