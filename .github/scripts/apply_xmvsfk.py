#!/usr/bin/env python3
"""FBNeo d_cps2.cpp 에 xmvsfk(한글패치) 드라이버를 추가하는 스크립트.

사용법:
    python3 apply_xmvsfk.py <d_cps2.cpp 경로>

pemu 저장소 기준 경로:
    external/cores/FBNeo/src/burn/drv/capcom/d_cps2.cpp

xmvsfj(Japan 970113) 항목 바로 뒤에 xmvsfk 항목을 끼워 넣는다.
이미 적용돼 있으면 아무것도 하지 않는다.
"""
import sys

ROMDESC = '''
static struct BurnRomInfo XmvsfkRomDesc[] = {
\t{ "xvsk.03m",      0x080000, 0x85d86de0, CPS2_PRG_68K | BRF_ESS | BRF_PRG },
\t{ "xvsk.04m",      0x080000, 0x39936b17, CPS2_PRG_68K | BRF_ESS | BRF_PRG },
\t{ "xvsk.05a",      0x080000, 0x77d0a0e3, CPS2_PRG_68K | BRF_ESS | BRF_PRG },
\t{ "xvsk.06a",      0x080000, 0x2bb89c3a, CPS2_PRG_68K | BRF_ESS | BRF_PRG },
\t{ "xvs.07",        0x080000, 0x08f0abed, CPS2_PRG_68K | BRF_ESS | BRF_PRG },
\t{ "xvs.08",        0x080000, 0x81929675, CPS2_PRG_68K | BRF_ESS | BRF_PRG },
\t{ "xvsk.09",       0x080000, 0x125aa017, CPS2_PRG_68K | BRF_ESS | BRF_PRG },

\t{ "xvsk.13m",      0x400000, 0xdcf0f037, CPS2_GFX | BRF_GRA },
\t{ "xvsk.15m",      0x400000, 0x4718efe3, CPS2_GFX | BRF_GRA },
\t{ "xvsk.17m",      0x400000, 0x23543959, CPS2_GFX | BRF_GRA },
\t{ "xvsk.19m",      0x400000, 0xf871c58c, CPS2_GFX | BRF_GRA },
\t{ "xvs.14m",       0x400000, 0xbcac2e41, CPS2_GFX | BRF_GRA },
\t{ "xvs.16m",       0x400000, 0xea04a272, CPS2_GFX | BRF_GRA },
\t{ "xvs.18m",       0x400000, 0xb0def86a, CPS2_GFX | BRF_GRA },
\t{ "xvs.20m",       0x400000, 0x4b40ff9f, CPS2_GFX | BRF_GRA },

\t{ "xvs.01",        0x020000, 0x3999e93a, CPS2_PRG_Z80 | BRF_ESS | BRF_PRG },
\t{ "xvs.02",        0x020000, 0x101bdee9, CPS2_PRG_Z80 | BRF_ESS | BRF_PRG },

\t{ "xvs.11m",       0x200000, 0x9cadcdbc, CPS2_QSND | BRF_SND },
\t{ "xvs.12m",       0x200000, 0x7b11e460, CPS2_QSND | BRF_SND },

\t{ "xmvsfj.key",    0x000014, 0x87576cda, CPS2_ENCRYPTION_KEY },
};

STD_ROM_PICK(Xmvsfk)
STD_ROM_FN(Xmvsfk)
'''

DRIVER = '''
struct BurnDriver BurnDrvCpsXmvsfk = {
\t"xmvsfk", "xmvsf", NULL, NULL, "1996",
\t"X-Men Vs. Street Fighter (Japan 970113, Korean patch)\\\\0", NULL, "hack", "CPS2",
\tNULL, NULL, NULL, NULL,
\tBDF_GAME_WORKING | BDF_CLONE | BDF_HACK | BDF_HISCORE_SUPPORTED, 2, HARDWARE_CAPCOM_CPS2, GBF_VSFIGHT, FBF_SF,
\tNULL, XmvsfkRomInfo, XmvsfkRomName, NULL, NULL, NULL, NULL, Cps2FightingInputInfo, NULL,
\tCps2Init, DrvExit, Cps2Frame, CpsRedraw, CpsAreaScan,
\t&CpsRecalcPal, 0x1000, 384, 224, 4, 3
};
'''.replace('\\\\0', '\\0')

ANCHOR_ROM = 'STD_ROM_PICK(Xmvsfj)\nSTD_ROM_FN(Xmvsfj)\n'
ANCHOR_DRV_START = 'struct BurnDriver BurnDrvCpsXmvsfj = {'


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    path = sys.argv[1]
    with open(path, 'r', encoding='utf-8', errors='surrogateescape', newline='') as f:
        src = f.read()

    crlf = '\r\n' in src
    if crlf:
        src = src.replace('\r\n', '\n')

    if 'BurnDrvCpsXmvsfk' in src:
        print('이미 적용되어 있습니다. 변경 없음.')
        return

    if src.count(ANCHOR_ROM) != 1:
        sys.exit('앵커(XmvsfjRomDesc 끝)를 찾지 못했습니다. FBNeo 버전을 확인하세요.')
    src = src.replace(ANCHOR_ROM, ANCHOR_ROM + ROMDESC, 1)

    i = src.find(ANCHOR_DRV_START)
    if i < 0:
        sys.exit('앵커(BurnDrvCpsXmvsfj)를 찾지 못했습니다.')
    j = src.find('\n};\n', i)
    if j < 0:
        sys.exit('BurnDrvCpsXmvsfj 블록 끝을 찾지 못했습니다.')
    j += len('\n};\n')
    src = src[:j] + DRIVER + src[j:]

    if crlf:
        src = src.replace('\n', '\r\n')
    with open(path, 'w', encoding='utf-8', errors='surrogateescape', newline='') as f:
        f.write(src)
    print('xmvsfk 드라이버를 추가했습니다:', path)


if __name__ == '__main__':
    main()
