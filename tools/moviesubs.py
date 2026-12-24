r"""Movie subtitles, laid over the picture while the movie plays (the movie data is never touched). NOTES.md
"Movie subtitles".

The player (loop $80051C90, frame reader $80052560, MDEC strip callback $80052224) shows 24-bit pictures: each frame
is decoded in 20 strips of 16 x 160 pixels (48 bytes a row), and the callback uploads each strip with LoadImage.
The graphics chip cannot draw on a 24-bit screen, so the letters are written into each strip in RAM just before
its upload.

  LOADER (in the program, in an unused library function, $8005B92C): replaces `jal $80054244` at $800519C4 (start-up,
         CD ready): reads our block (code, font, texts; free sectors at the end of track 1) to $80010000, which the
         game never uses (the program starts at $80040000), then puts the two hooks below into the program and
         clears the instruction cache. If the read fails the game simply runs without subtitles.
  FRAME  $80052A60 lw v0,20(sp) / nop -> jal FRAME / lw v0,20(sp): v0 = frame header; +8 = the frame number in the
         movie file, so the timing follows the movie at any CD speed and through every branch of the story.
         Movie = gp+$2C (or gp+$124 in Playback mode, gp+$46 != 0). When the subtitle changes it is rendered into
         the mask not in use.
  STRIP  $80052440 jal LoadImage -> jal STRIP: on a frame's first strip switches to the newest mask, then writes the
         mask's pixels (white letters, black outline or black box) into rows BANDY.. of the strip.

Mask: for each strip, 32 rows of one word: outline bits << 16 | letter bits (bit 15 = left pixel).
Subtitles: script/movies.json {"PART1": [[start, end, "English"], ...]}: seconds in the movie file (15 frames a
second); "\n" = line break (else wrapped here, at most 2 lines); "[box]" first = on a black box (over burned-in text).
"""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, subfont
from mipsasm import assemble

SUBS = os.environ.get("WFE_SUBS") or os.path.join(paths.ROOT, "script", "movies.json")
FPS = 15
RES = 0x80010000
MAXRES = 0x18000                      # 96 KB allowed ($80010000-$80028000)
LOADER = 0x8005B92C
LOADER_END = 0x8005BBD8
MOVIES = {1: "OPENING", 4: "PART1", 5: "PART2", 6: "PART3", 7: "PART4", 8: "PART4", 9: "PART5", 10: "PART6",
          11: "PART7", 12: "VEGAS"}
LIBS = dict(CDINTTOPOS=0x8005D774, CDCONTROL=0x8005D340, CDSYNC=0x8005D2D0, CDREAD=0x8005FEF4,
            CDREADSYNC=0x8005FFFC, LOADFILE=0x80054244, LOADIMAGE=0x800591DC)
HOOK_START = 0x800519C4               # jal LOADFILE
HOOK_FRAME = 0x80052A60
HOOK_STRIP = 0x80052440
PICH = 160
BANDH = 32
BANDY = 128                           # first picture row of the band (128-159: down to the last row of the picture)
MAXW = 304
MAGIC = 0x30425553                    # "SUB0"

LOADER_ASM = r"""
START:                      # a0 = the game's file name argument: keep
    addiu sp, sp, -48
    sw ra, 40(sp)
    sw a0, 36(sp)
    sw s0, 32(sp)
    addiu s0, zero, 4       # tries
TRY:
    li a0, BLOCKLBA
    jal CDINTTOPOS
    addiu a1, sp, 16
    addiu a0, zero, 2       # CdlSetloc
    addiu a1, sp, 16
    jal CDCONTROL
    move a2, zero
    move a0, zero
    jal CDSYNC
    move a1, zero
    addiu a0, zero, 0x15    # CdlSeekL: go there first (long seek), so that CdRead's own time limit is not used up
    move a1, zero
    jal CDCONTROL
    move a2, zero
    move a0, zero
    jal CDSYNC
    move a1, zero
    addiu a0, zero, NSECT
    lui a1, 0x8001
    jal CDREAD
    addiu a2, zero, 0x80
    beq v0, zero, NEXT
    nop
WAIT:
    move a0, zero
    jal CDREADSYNC
    move a1, zero
    bgtz v0, WAIT
    nop
    bne v0, zero, NEXT
    lui t0, 0x8001
    lw t1, 0(t0)
    li t2, MAGIC
    bne t1, t2, NEXT
    lui t0, 0x8001
    lw t3, 4(t0)            # our jals
    lui t1, 0x8005
    sw t3, FRAMELO(t1)
    lw t4, 8(t0)
    lw t5, 12(t0)
    sw t4, FRAMELO+4(t1)
    sw t5, STRIPLO(t1)
    addiu t2, zero, 0xA0    # FlushCache
    jalr t2
    addiu t1, zero, 0x44
    b DONE
    nop
NEXT:
    addiu s0, s0, -1
    bne s0, zero, TRY
    nop
DONE:
    lw a0, 36(sp)
    lw s0, 32(sp)
    lw ra, 40(sp)
    j LOADFILE
    addiu sp, sp, 48
"""

ASM = r"""
HEAD:
    .word MAGIC
    .word JFRAME, 0x8FA20014, JSTRIP
CUR:    .word 0             # entry on show (its address) or 0
WANT:   .word 0             # mask to use from the next frame on: 0 none, else its address
ACT:    .word 0             # mask in use
FRAME:                      # v0 = frame header (kept); it is loaded in the jal's delay slot, so not usable yet
    nop
    lhu t0, 8(v0)           # frame number (halfword: always below the end mark 0xFFFF's scan stop)
    lbu t1, 0x46(gp)
    lw t2, 0x2C(gp)
    beq t1, zero, F_NORM
    nop
    lbu t2, 0x124(gp)
    nop
F_NORM:
    sltiu t1, t2, 13
    beq t1, zero, F_NONE
    move t3, zero
    sll t2, t2, 2
    la t1, LISTS
    addu t1, t1, t2
    lw t3, 0(t1)            # list: start, end (halfwords), text address (word); start 0xFFFF = end of list
    nop
    beq t3, zero, F_NONE
    nop
F_SCAN:
    lhu t1, 0(t3)
    lhu t2, 2(t3)
    sltu t4, t0, t1
    bne t4, zero, F_NONE    # sorted: nothing yet
    sltu t4, t0, t2
    bne t4, zero, F_GOT
    nop
    b F_SCAN
    addiu t3, t3, 8
F_NONE:
    move t3, zero
F_GOT:
    la t1, CUR
    lw t2, 0(t1)
    nop
    bne t2, t3, F_NEW
    nop
    jr ra
    nop
F_NEW:
    sw t3, 0(t1)
    bne t3, zero, F_DRAW
    nop
    sw zero, 4(t1)          # WANT = none
    jr ra
    nop
F_DRAW:
    addiu sp, sp, -56
    sw ra, 48(sp)
    sw v0, 44(sp)
    sw s0, 16(sp)
    sw s1, 20(sp)
    sw s2, 24(sp)
    sw s3, 28(sp)
    sw s4, 32(sp)
    sw s5, 36(sp)
    lw s0, 4(t3)            # text
    lw t2, 8(t1)            # ACT
    la s1, MASKA
    bne t2, s1, F_BUF       # render into the one not in use
    nop
    la s1, MASKB
F_BUF:
    addiu t4, s1, 2560
    move t5, s1
F_CLR:
    sw zero, 0(t5)
    addiu t5, t5, 4
    bne t5, t4, F_CLR
    nop
    lbu s5, 0(s0)           # box flag
    addiu s0, s0, 1
L_LINE:                     # line: x (halfword, bytes), row, characters, 0; x lo = 255 and hi = 255: end
    lbu s2, 0(s0)
    lbu t0, 1(s0)
    lbu s3, 2(s0)           # row
    sll t0, t0, 8
    or s2, s2, t0
    li t1, 0xFFFF
    beq s2, t1, L_END
    nop
    addiu s0, s0, 3
C_NEXT:
    lbu t0, 0(s0)
    addiu s0, s0, 1
    beq t0, zero, L_LINE
    addiu t0, t0, -32
    la t1, ADV
    addu t1, t1, t0
    lbu s4, 0(t1)           # advance
    sll t2, t0, 5
    sll t3, t0, 2
    subu t2, t2, t3         # x 28
    la t1, GLYPHS
    addu t1, t1, t2
    addiu t0, s2, -1        # glyph pictures start 1 pixel left of the pen
    srl t2, t0, 4           # strip
    sll t2, t2, 7           # x 128 bytes
    addu t2, t2, s1
    sll t3, s3, 2
    addu t2, t2, t3         # word of the first row
    andi t0, t0, 15
    addiu t3, zero, 16
    subu t3, t3, t0         # shift left within 32 bits
    addiu t4, zero, 14
G_ROW:
    lhu t5, 0(t1)
    addiu t1, t1, 2
    beq t5, zero, G_SKIP
    addiu t4, t4, -1
    sllv t5, t5, t3
    srl t6, t5, 16
    andi t5, t5, 0xFFFF
    lw t7, 0(t2)
    nop
    or t7, t7, t6
    sw t7, 0(t2)
    lw t7, 128(t2)
    nop
    or t7, t7, t5
    sw t7, 128(t2)
G_SKIP:
    bne t4, zero, G_ROW
    addiu t2, t2, 4
    b C_NEXT
    addu s2, s2, s4
L_END:
    bne s5, zero, O_BOX
    nop
    move t0, zero           # outline: letters spread 1 pixel each way, minus the letters
O_STRIP:
    sll t1, t0, 7
    addu t1, t1, s1
    move t2, zero
O_ROW:
    move t3, zero           # t3 = letters of rows r-1, r, r+1 with a pixel each side (18 bits)
    addiu t4, t2, -1
O_THREE:
    sltiu t5, t4, 32
    beq t5, zero, O_NEXT
    sll t5, t4, 2
    addu t5, t5, t1
    lhu t6, 0(t5)           # this strip (letters = low half)
    nop
    sll t6, t6, 1
    or t3, t3, t6
    beq t0, zero, O_NOL
    nop
    lhu t6, -128(t5)        # left neighbour's last pixel
    nop
    andi t6, t6, 1
    sll t6, t6, 17
    or t3, t3, t6
O_NOL:
    sltiu t6, t0, 19
    beq t6, zero, O_NEXT
    nop
    lhu t6, 128(t5)         # right neighbour's first pixel
    nop
    srl t6, t6, 15
    or t3, t3, t6
O_NEXT:
    addiu t4, t4, 1
    subu t5, t4, t2
    slti t5, t5, 2
    bne t5, zero, O_THREE
    nop
    sll t4, t3, 1
    srl t5, t3, 1
    or t3, t3, t4
    or t3, t3, t5
    srl t3, t3, 1
    sll t5, t2, 2
    addu t5, t5, t1
    sh t3, 2(t5)
    addiu t2, t2, 1
    sltiu t5, t2, 32
    bne t5, zero, O_ROW
    nop
    addiu t0, t0, 1
    sltiu t5, t0, 20
    bne t5, zero, O_STRIP
    nop
    b F_READY
    nop
O_BOX:                      # box: x0, x1, first row, last row + 1 in the text's tail
    lbu t0, 3(s0)           # s0 -> 0xFF 0xFF 0xFF, then x0 / 2, x1 / 2, row0, row1
    lbu t1, 4(s0)
    lbu t2, 5(s0)
    lbu t3, 6(s0)
    sll t0, t0, 1
    sll t1, t1, 1
B_ROW:
    move t4, t0
B_PIX:
    srl t5, t4, 4
    sll t5, t5, 7
    addu t5, t5, s1
    sll t6, t2, 2
    addu t5, t5, t6
    andi t6, t4, 15
    li t7, 0x8000
    srlv t7, t7, t6
    lhu t6, 2(t5)
    addiu t4, t4, 1
    or t6, t6, t7
    sh t6, 2(t5)
    bne t4, t1, B_PIX
    nop
    addiu t2, t2, 1
    bne t2, t3, B_ROW
    nop
F_READY:
    la t1, CUR
    sw s1, 4(t1)            # WANT
    lw ra, 48(sp)
    lw v0, 44(sp)
    lw s0, 16(sp)
    lw s1, 20(sp)
    lw s2, 24(sp)
    lw s3, 28(sp)
    lw s4, 32(sp)
    lw s5, 36(sp)
    jr ra
    addiu sp, sp, 56

STRIP:                      # LoadImage(a0 = rect, a1 = pixels), from the MDEC callback: keep a0, a1
    lh t0, 0(a0)            # x in halfwords: 0, 24 ... 456
    la t1, CUR
    bne t0, zero, S_GO
    nop
    lw t2, 4(t1)            # first strip of a frame: newest mask
    nop
    sw t2, 8(t1)
S_GO:
    lw t2, 8(t1)
    lhu t3, 6(a0)           # only 160-line movies
    beq t2, zero, S_OUT
    addiu t3, t3, -160
    bne t3, zero, S_OUT
    sltiu t3, t0, 457
    beq t3, zero, S_OUT
    sll t3, t0, 4           # strip * 128 = x / 24 * 128 = x * 16 / 3
    li t4, 0x55555556
    mult t3, t4
    addiu t5, a1, BANDY*48
    mfhi t3
    addu t2, t2, t3         # mask words of this strip
    addiu t6, t2, 128
S_ROW:
    lw t0, 0(t2)
    addiu t2, t2, 4
    beq t0, zero, S_NEXT
    move t1, t5
    srl t3, t0, 16          # outline (t3) including the letters
    sll t3, t3, 16
    sll t4, t0, 16          # letters
    or t3, t3, t4
S_PIX:
    bgez t3, S_SKIP         # sign = this pixel is ours
    nop
    bgez t4, S_PUT
    move t7, zero
    addiu t7, zero, 0xEB
S_PUT:
    sb t7, 0(t1)
    sb t7, 1(t1)
    sb t7, 2(t1)
S_SKIP:
    sll t3, t3, 1
    sll t4, t4, 1
    bne t3, zero, S_PIX
    addiu t1, t1, 3
S_NEXT:
    bne t2, t6, S_ROW
    addiu t5, t5, 48
S_OUT:
    j LOADIMAGE
    nop
    .align 4
"""


def glyphs():
    """(advances, 14 halfword rows for each of the 95 characters; picture starts 1 pixel left of the pen)."""
    adv, rects = subfont.build(False)
    rows = []
    for rs in rects:
        g = [0] * 14
        for x, y, w, h in rs:
            for yy in range(y, y + h):
                for xx in range(x + 1, x + 1 + w):
                    if not 0 <= xx < 16:
                        raise SystemExit("glyph too wide")
                    g[yy] |= 0x8000 >> xx
        rows.append(g)
    return adv, rows


def wrap(text, adv, maxw=MAXW):
    w = lambda s: sum(adv[ord(c) - 32] for c in s)
    if "\n" in text:
        lines = text.split("\n")
    elif w(text) <= maxw:
        lines = [text]
    else:                                     # two lines, as even as possible, lower one longer if anything
        ws = text.split(" ")
        best = min(range(1, len(ws)), key=lambda k: (max(w(" ".join(ws[:k])), w(" ".join(ws[k:]))),))
        lines = [" ".join(ws[:best]), " ".join(ws[best:])]
    if len(lines) > 2 or any(w(l) > maxw for l in lines):
        raise SystemExit(f"subtitle too long: {text!r} {[w(l) for l in lines]}")
    return lines, [w(l) for l in lines]


def encode(text, adv):
    box = text.startswith("[box]")
    lines, ws = wrap(text[5:] if box else text, adv)
    out = bytes([box])
    n = len(lines)
    top = BANDH - 1 - 14 * n - (1 if box else 0)
    for i, (l, w) in enumerate(zip(lines, ws)):
        x = (320 - w) // 2
        out += struct.pack("<HB", x, top + 14 * i) + l.encode("ascii") + b"\0"
    out += b"\xff\xff\xff"
    if box:
        m = max(ws)
        out += bytes([((320 - m) // 2 - 6) // 2, ((320 + m) // 2 + 7) // 2, max(0, top - 2), BANDH])
    return out


def block():
    subs = json.load(open(SUBS, encoding="utf8"))
    adv, rows = glyphs()
    blobs, lists = {}, {}
    src = ASM + "\nLISTS: .word " + ", ".join(
        f"L_{MOVIES[k]}" if MOVIES.get(k) in subs and subs[MOVIES[k]] else "0" for k in range(13)) + "\n"
    texts = b""
    for name, rowsx in subs.items():
        ent = []
        prev = 0
        for s, e, t in rowsx:
            a, b = round(s * FPS) + 1, round(e * FPS) + 1
            if a < prev or b <= a:
                raise SystemExit(f"{name}: times out of order at {s} {t!r}")
            prev = b
            if t not in blobs:
                blobs[t] = len(texts)
                texts += encode(t, adv)
            ent.append((a, b, blobs[t]))
        lists[name] = ent
        if ent:
            src += f"L_{name}:\n" + "".join(f"    .word {a | b << 16}, TEXTS+{o}\n" for a, b, o in ent)
            src += "    .word 0xFFFFFFFF, 0\n"
    src += "ADV: .byte " + ", ".join(map(str, adv)) + "\n.align 4\nGLYPHS:\n"
    for g in rows:
        src += "    .half " + ", ".join(map(str, g)) + "\n"
    src += ".align 4\nMASKA: .space 2560\n    .space 128\nMASKB: .space 2560\n    .space 128\nTEXTS:\n"
    ext = dict(LIBS, MAGIC=MAGIC, PICH=PICH, JFRAME=0, JSTRIP=0)
    src = src.replace("BANDY*48", str(BANDY * 48))
    for _ in range(2):
        code, lab = assemble(src, RES, ext)
        jal = lambda a: 0x0C000000 | (a & 0x0FFFFFFF) >> 2
        ext["JFRAME"], ext["JSTRIP"] = jal(lab["FRAME"]), jal(lab["STRIP"])
    data = bytes(code) + texts
    data += b"\0" * (-len(data) % 2048)
    if len(data) > MAXRES:
        raise SystemExit("subtitle block too big")
    return data, lab


def patch_exe(exe, lba, nsect):
    """exe: bytearray of SLPS_008.15/.16 (file); adds the loader and its call."""
    off = lambda a: a - 0x80040000 + 0x800
    s16 = lambda v: v - 0x10000 if v & 0x8000 else v
    src = LOADER_ASM.replace("FRAMELO+4", str(s16((HOOK_FRAME + 4) & 0xFFFF))) \
        .replace("FRAMELO", str(s16(HOOK_FRAME & 0xFFFF))).replace("STRIPLO", str(s16(HOOK_STRIP & 0xFFFF)))
    code, _ = assemble(src, LOADER, dict(LIBS, BLOCKLBA=lba, NSECT=nsect, MAGIC=MAGIC))
    if LOADER + len(code) > LOADER_END:
        raise SystemExit("loader too big")
    exe[off(LOADER):off(LOADER) + len(code)] = code
    w = lambda a: struct.unpack_from("<I", exe, off(a))[0]
    assert w(HOOK_START) == 0x0C000000 | (LIBS["LOADFILE"] & 0x0FFFFFFF) >> 2
    assert w(HOOK_FRAME) == 0x8FA20014 and w(HOOK_FRAME + 4) == 0
    assert w(HOOK_STRIP) == 0x0C000000 | (LIBS["LOADIMAGE"] & 0x0FFFFFFF) >> 2
    struct.pack_into("<I", exe, off(HOOK_START), 0x0C000000 | (LOADER & 0x0FFFFFFF) >> 2)
    return exe


if __name__ == "__main__":
    d, lab = block()
    print(len(d), "bytes", len(d) // 2048, "sectors; code", lab["LISTS"] - RES)
