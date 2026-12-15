#!/usr/bin/env python3
"""pemu(pFBNeo) 를 최신 FBNeo 코어로 빌드할 수 있게 고치는 스크립트.

사용법:
    python3 patch_newcore.py <pemu 저장소 루트>

하는 일
  1. src/cores/pfbneo/CMakeLists.txt
       - 새 FBNeo 가 쓰는 CPU 코어/외부 라이브러리 include 경로 추가
       - 외부 라이브러리 소스(libspng, libchdr, lzma, zstd, plutosvg) 빌드 목록에 추가
       - 단독 컴파일하면 안 되는 파일(hmcs40op.cpp, luagd.cpp)과 PC용 JIT(cpu/drc, Vita에 sys/mman.h 없음) 제외
       - (PFBN_SEPARATE_APP=1 일 때만) 앱 ID 를 PFBN00002 로 변경
  2. sources/fbneo/paths.cpp, drv.cpp
       - 새 코어가 요구하는 전역 변수/함수 (szAppOstPath, szAppArtworkPath, ReinitialiseVideo)
  3. sources/cpu/c68000_intf.cpp (Vita 전용 Cyclone 68000 연결 파일)
       - 새 코어 헤더에는 있지만 이 파일에는 없는 함수 3개 추가
  4. (PFBN_SEPARATE_APP=1 일 때만) external/libcross2d/cmake/targets.cmake
       - LiveArea 표시 이름을 "pFBNeo NEW" 로 변경
여러 번 실행해도 안전하다.
"""
import os
import re
import sys

# 환경변수 PFBN_SEPARATE_APP=1 이면 기존 pFBNeo 와 따로 설치되는 별도 앱(PFBN00002)으로 만든다.
# 기본값(없음)은 기존 앱과 같은 앱 ID(PFBN00001)라서 덮어써진다 (앱이 하나만 남음).
SEPARATE_APP = os.environ.get('PFBN_SEPARATE_APP') == '1'


def rw(path, fn):
    with open(path, 'r', encoding='utf-8', errors='surrogateescape', newline='') as f:
        s = f.read()
    crlf = '\r\n' in s
    s = s.replace('\r\n', '\n')
    out = fn(s)
    if out is None or out == s:
        return False
    if crlf:
        out = out.replace('\n', '\r\n')
    with open(path, 'w', encoding='utf-8', errors='surrogateescape', newline='') as f:
        f.write(out)
    return True


def patch_cmake(s):
    if 'NEWCORE_LIBS_C' in s:
        return s
    anchor = 'set(SRC ${SRC_PFBA} ${SRC_CPU} ${SRC_DRV} ${SRC_BURN} ${SRC_BURNER} ${SRC_INTF} ${SRC_7Z})'
    if s.count(anchor) != 1:
        sys.exit('CMakeLists.txt 에서 set(SRC ...) 줄을 찾지 못했습니다.')
    block = anchor + '''

# --- 최신 FBNeo 코어 지원 (patch_newcore.py) ---
set(FBN ${CMAKE_SOURCE_DIR}/external/cores/FBNeo/src)
set(FBL ${FBN}/dep/libs)
list(FILTER SRC EXCLUDE REGEX "hmcs40op[.]cpp$")
list(FILTER SRC EXCLUDE REGEX "/cpu/drc/")
list(FILTER SRC EXCLUDE REGEX "/burner/luagd[.]cpp$")
file(GLOB NEWCORE_LIBS_C ${FBL}/libspng/spng.c ${FBL}/libchdr/*.c ${FBL}/lzma/libchdr_lzma.c
        ${FBL}/zstd/zstddeclib.c ${FBL}/plutosvg/plutosvg_all.c)
list(APPEND SRC ${NEWCORE_LIBS_C})
list(APPEND INC
        ${FBN}/cpu/t11 ${FBN}/cpu/xa ${FBN}/cpu/tms57002 ${FBN}/cpu/tms32025 ${FBN}/cpu/i8085
        ${FBN}/cpu/rv32 ${FBN}/cpu/hmcs40 ${FBN}/burn/devices
        ${FBL}/dr_libs ${FBL}/libspng ${FBL}/libchdr ${FBL}/libchdr/include
        ${FBL}/lzma ${FBL}/lzma/include ${FBL}/lzma/src ${FBL}/zstd ${FBL}/plutosvg)
list(APPEND FLAGS -DCHDR_SYSTEM_ZLIB)
'''
    s = s.replace(anchor, block, 1)
    if SEPARATE_APP:
        s = s.replace('set(TITLE_ID "PFBN00001" CACHE STRING "" FORCE)',
                      'set(TITLE_ID "PFBN00002" CACHE STRING "" FORCE)', 1)
    return s


def patch_paths(s):
    if 'szAppOstPath' in s:
        return s
    a = 'char szAppHDDPath[MAX_PATH];'
    if s.count(a) != 1:
        sys.exit('paths.cpp 에서 szAppHDDPath 줄을 찾지 못했습니다.')
    return s.replace(a, a + '\nchar szAppOstPath[MAX_PATH];\nchar szAppArtworkPath[MAX_PATH];', 1)


def patch_drv(s):
    if 'void ReinitialiseVideo()' in s:
        return s
    return s.rstrip('\n') + '\n\nvoid ReinitialiseVideo() {}\n'


C68K_ADD = '''

// --- 최신 FBNeo 코어용 추가 함수 (patch_newcore.py) ---
INT32 SekCPUGetStackNum()
{
    return 0;
}

UINT32 SekGetDAR(INT32)
{
    return 0;
}

INT32 SekGetIRQLevel()
{
#ifdef EMU_C68K
    if ((nSekCpuCore == SEK_CORE_C68K) && nSekCPUType[nSekActive] == 0x68000) {
        return c68k[nSekActive].irq;
    }
#endif
#ifdef EMU_M68K
    return m68k_get_irq();
#else
    return 0;
#endif
}
'''


def patch_c68k(s):
    if 'SekGetIRQLevel()' in s and 'patch_newcore.py' in s:
        return s
    if re.search(r'^INT32 SekGetIRQLevel\(', s, re.M):
        return s
    return s.rstrip('\n') + '\n' + C68K_ADD


def patch_targets(s):
    old = '"${PROJECT_NAME}" ${CMAKE_CURRENT_BINARY_DIR}/vpk/sce_sys/param.sfo'
    if old not in s:
        return s
    return s.replace(old, '"pFBNeo NEW" ${CMAKE_CURRENT_BINARY_DIR}/vpk/sce_sys/param.sfo', 1)


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    root = sys.argv[1]
    jobs = [
        ('src/cores/pfbneo/CMakeLists.txt', patch_cmake),
        ('src/cores/pfbneo/sources/fbneo/paths.cpp', patch_paths),
        ('src/cores/pfbneo/sources/fbneo/drv.cpp', patch_drv),
        ('src/cores/pfbneo/sources/cpu/c68000_intf.cpp', patch_c68k),
    ]
    if SEPARATE_APP:
        jobs.append(('external/libcross2d/cmake/targets.cmake', patch_targets))
    for rel, fn in jobs:
        p = os.path.join(root, rel)
        if not os.path.exists(p):
            sys.exit('파일이 없습니다: ' + p)
        print(('수정함: ' if rw(p, fn) else '변경 없음: ') + rel)


if __name__ == '__main__':
    main()
