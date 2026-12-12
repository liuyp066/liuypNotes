# -*- coding: utf-8 -*-
"""
Kinetik Notes 3.0 汉化补丁引擎 (zh-CN)

原理
----
KinetikNotes.exe 是 .NET 10 单文件包 (single-file bundle)，内嵌 KinetikNotes.dll。
界面文案分布在两处：
  1. CLI 元数据 #US 堆（C# 里的字符串字面量，UTF-16LE + 7bit 长度前缀）
  2. BAML 文本记录（XAML 编译产物，UTF-8 + 1 字节记录长度）

补丁采用「原地/字节守恒」方式，不改变 exe 总长度、不改变任何 offset：
  * #US：中文 UTF-16 通常比英文短，缩短长度前缀并用 0 填充剩余字节，堆大小不变，
         因此所有 ldstr token 仍然有效。
  * BAML：文本记录长度可变。按每个 .baml 资源块分组，组内中文变长/变短的差额
         互相抵消，剩余差额由该组最后一条译文用空格补齐，保证每块长度不变。

因此 bundle manifest、PE 头、CLI 头、资源目录、强名/校验都不需要改动，可随时还原。

用法: python localize.py [--install | --restore | --output FILE | --check]
"""
import argparse
import hashlib
import json
import os
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXE = os.path.join(ROOT, "KinetikNotes.exe")
BAK = os.path.join(ROOT, "KinetikNotes.exe.bak")
DICT = os.path.join(HERE, "zh-CN.json")
MANIFEST = os.path.join(ROOT, "release-manifest.json")
ORIGINAL_SHA256 = "adaeeab1afc04f831fdcfa2d1e5a67d18ae659b35c5b6d18d39189d97b373040"


# ---------------------------------------------------------------- PE / CLI
def pe_sections(d, base):
    pe = base + struct.unpack_from("<I", d, base + 0x3c)[0]
    if d[pe:pe + 4] != b"PE\0\0":
        return None
    opt = pe + 24
    dd = opt + (112 if struct.unpack_from("<H", d, opt)[0] == 0x20b else 96)
    cli_rva, cli_size = struct.unpack_from("<II", d, dd + 14 * 8)
    nsec = struct.unpack_from("<H", d, pe + 6)[0]
    szopt = struct.unpack_from("<H", d, pe + 20)[0]
    secs = []
    for i in range(nsec):
        o = opt + szopt + i * 40
        vs, va, rs, ro = struct.unpack_from("<IIII", d, o + 8)
        secs.append((va, vs, ro, rs))
    def r2o(rva):
        for va, vs, ro, rs in secs:
            if va <= rva < va + max(vs, rs):
                return base + ro + (rva - va)
        return None
    return dict(base=base, cli_rva=cli_rva, cli_size=cli_size, r2o=r2o)


def metadata_streams(d, cli):
    co = cli["r2o"](cli["cli_rva"])
    md_rva = struct.unpack_from("<I", d, co + 8)[0]
    mo = cli["r2o"](md_rva)
    if d[mo:mo + 4] != b"BSJB":
        raise RuntimeError("CLI 元数据签名未找到")
    vlen = struct.unpack_from("<I", d, mo + 12)[0]
    p = mo + 16 + ((vlen + 3) // 4 * 4)
    nstreams = struct.unpack_from("<H", d, p + 2)[0]
    p += 4
    streams = {}
    for _ in range(nstreams):
        off, size = struct.unpack_from("<II", d, p)
        p += 8
        e = d.index(b"\0", p)
        name = d[p:e].decode("ascii")
        p += (e - p + 1 + 3) // 4 * 4
        streams[name] = (mo + off, size)
    return streams


def find_main_assembly(d):
    """定位内嵌的 KinetikNotes.dll（第一个嵌入程序集），返回其 #US 堆范围。"""
    for base in range(0x1000, len(d), 0x1000):
        if d[base:base + 2] != b"MZ":
            continue
        cli = pe_sections(d, base)
        if not cli or not cli["cli_rva"]:
            continue
        try:
            st = metadata_streams(d, cli)
        except Exception:
            continue
        if "#US" not in st:
            continue
        off, size = st["#US"]
        heap = d[off:off + size]
        if heap[2:2 + 24] == "KinetikNotes".encode("utf-16-le"):
            return dict(base=base, cli=cli, streams=st, us_off=off, us_size=size)
    raise RuntimeError("未找到内嵌的 KinetikNotes.dll")


# ---------------------------------------------------------------- #US 补丁
def read_us_heap(blob):
    """返回 [(start, prefix_width, n, text, term)]"""
    out = []
    i = 1
    while i < len(blob):
        start = i
        b0 = blob[i]
        if b0 & 0x80 == 0:
            n, i, pw = b0, i + 1, 1
        elif b0 & 0xC0 == 0x80:
            n, i, pw = ((b0 & 0x3F) << 8) | blob[i + 1], i + 2, 2
        else:
            n = ((b0 & 0x1F) << 24) | (blob[i + 1] << 16) | (blob[i + 2] << 8) | blob[i + 3]
            i, pw = i + 4, 4
        if n == 0 or i + n > len(blob):
            break
        raw, term = blob[i:i + n - 1], blob[i + n - 1]
        i += n
        try:
            text = raw.decode("utf-16-le")
        except UnicodeDecodeError:
            continue
        out.append((start, pw, n, text, term))
    return out


def encode_fixed_width(n, pw):
    """用固定 pw 字节编码 7bit 整数（保持前缀宽度，元数据偏移才不会变）。"""
    if pw == 1:
        if n >= 0x80:
            return None
        return bytes([n])
    if pw == 2:
        if n >= 0x4000:
            return None
        return bytes([0x80 | (n >> 8), n & 0xFF])
    if pw == 4:
        if n >= 0x20000000:
            return None
        return bytes([0xC0 | (n >> 24), (n >> 16) & 0xFF, (n >> 8) & 0xFF, n & 0xFF])
    return None


def fill_us_gap(pad):
    """把缩短后空出的字节填成若干条合法的、无 token 引用的 #US 占位条目。

    这样顺序遍历 #US 堆仍能走到下一个真实字符串，符合 ECMA-335 要求。
    """
    out = bytearray()
    left = pad
    while left >= 2:
        chunk = min(left, 128)
        if left - chunk == 1:      # 避免最后只剩 1 字节（长度 0 的空条目）
            chunk -= 1
        L = chunk - 1              # 7bit 长度：内容 + 1 字节终止标志
        out += bytes([L]) + b"\0" * (L - 1) + b"\x01"
        left -= chunk
    if left:
        out += b"\0"
    return bytes(out)


def patch_us(d, info, us_dict):
    off, size = info["us_off"], info["us_size"]
    blob = bytearray(d[off:off + size])
    entries = read_us_heap(bytes(blob))
    hits, used, too_long = 0, set(), []
    for start, pw, n, text, term in entries:
        if text not in us_dict:
            continue
        zh = us_dict[text]
        raw = zh.encode("utf-16-le")
        new_n = len(raw) + 1
        prefix = encode_fixed_width(new_n, pw)
        if prefix is None or new_n > n:
            too_long.append((text, zh, n, new_n))
            continue
        blob[start:start + pw] = prefix
        blob[start + pw:start + pw + n] = raw + bytes([term]) + fill_us_gap(n - new_n)
        hits += 1
        used.add(text)
    d[off:off + size] = blob
    return hits, used, too_long, len(entries)


# ---------------------------------------------------------------- BAML 补丁
BAML_MAGIC = b"\x0c\x00\x00\x00" + "MSBAML".encode("utf-16-le")


def baml_text_records(d, start, end):
    """列出 [0x24, size, id(2), len, utf8, 0x99] 形式的 BAML 文本记录。"""
    out = []
    i = start
    while i + 7 <= end:
        if d[i] != 0x24:
            i += 1
            continue
        size = d[i + 1]
        n = d[i + 4]
        if size != n + 6 or i + size > end or d[i + size - 1] != 0x99:
            i += 1
            continue
        raw = d[i + 5:i + 5 + n]
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            i += 1
            continue
        out.append((i, size, bytes(d[i + 2:i + 4]), text))
        i += size
    return out


def patch_baml(d, info, baml_dict):
    """按 BAML 资源块做字节守恒替换，返回 (替换数, 命中键, 每块差额)。"""
    lo = info["cli"]["r2o"](0)  # 占位，稍后用资源区
    # 资源区：CLI 头 Resources 目录
    co = info["cli"]["r2o"](info["cli"]["cli_rva"])
    res_rva, res_size = struct.unpack_from("<II", d, co + 24)
    res_off = info["cli"]["r2o"](res_rva)
    reg_start, reg_end = res_off, res_off + res_size
    del lo

    headers = []
    p = reg_start
    while True:
        p = d.find(BAML_MAGIC, p, reg_end)
        if p < 0:
            break
        headers.append(p)
        p += len(BAML_MAGIC)
    if not headers:
        raise RuntimeError("未找到 BAML 资源")

    recs = baml_text_records(d, reg_start, reg_end)
    # 词典值可以是字符串，或按出现次序取用的字符串列表
    # （例如 ToolTip 用中文、AutomationProperties.Name 留空以节省字节）
    def translation(text):
        v = baml_dict[text]
        if isinstance(v, list):
            i = counter.get(text, 0)
            counter[text] = i + 1
            return v[min(i, len(v) - 1)]
        return v

    counter = {}
    targets = [r for r in recs if r[3] in baml_dict]
    values = {r[0]: translation(r[3]) for r in targets}
    # 按所属 BAML 块分组
    groups = {}
    for off, size, rid, text in targets:
        h = max((h for h in headers if h < off), default=headers[0])
        groups.setdefault(h, []).append([off, size, rid, text])

    deltas = {}
    new_records = {}  # off -> bytes
    used = set()
    for h, group in groups.items():
        group.sort(key=lambda r: r[0])
        delta = 0
        for off, size, rid, text in group:
            zh = values[off]
            raw = zh.encode("utf-8")
            new_len = len(raw)
            new_size = new_len + 6
            if new_size > 255:
                raise RuntimeError("译文过长，BAML 记录长度超过 255: " + text)
            rec = b"\x24" + bytes([new_size]) + rid + bytes([new_len]) + raw + b"\x99"
            new_records[off] = bytearray(rec)
            delta += new_size - size
            used.add(text)
        deltas[h] = delta
        if delta > 0:
            raise RuntimeError(
                "BAML 块 @%#x 译文净增长 %d 字节，请缩短该块译文：%s"
                % (h, delta, ", ".join(r[3] for r in group)))
        if delta < 0 and new_records:
            # 用空格补齐到原长度，补在最后一条译文尾部（视觉无影响）
            last = group[-1][0]
            rec = new_records[last]
            pad = -delta
            rec[-1:-1] = b" " * pad
            rec[1] = (rec[1] + pad) & 0xFF
            rec[4] = (rec[4] + pad) & 0xFF
            if rec[1] > 255:
                raise RuntimeError("补齐后 BAML 记录超长")

    # 在 [first_off, last_off+last_size] 区间内拼接，保证区间长度不变
    ordered = sorted(targets, key=lambda r: r[0])
    first, last = ordered[0], ordered[-1]
    a, b = first[0], last[0] + last[1]
    pieces = []
    cur = a
    for off, size, _, _ in ordered:
        pieces.append(d[cur:off])
        pieces.append(bytes(new_records[off]))
        cur = off + size
    pieces.append(d[cur:b])
    new_region = b"".join(pieces)
    if len(new_region) != b - a:
        raise RuntimeError("字节守恒失败：%d != %d" % (len(new_region), b - a))
    d[a:b] = new_region
    return len(targets), used, deltas, len(recs), len(headers)


# ---------------------------------------------------------------- 主流程
def load_dict():
    with open(DICT, encoding="utf-8") as f:
        d = json.load(f)
    return d["us"], d["baml"], d


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def read_original(path=None):
    path = path or (BAK if os.path.exists(BAK) else EXE)
    with open(path, "rb") as f:
        return bytearray(f.read()), path


def build_patch(verbose=True, source=None):
    us_dict, baml_dict, meta = load_dict()
    src, path = read_original(source)
    if source is None and sha(path) != ORIGINAL_SHA256:
        print("[警告] 原文件 SHA256 与发布清单不一致，可能不是官方 3.0.0 原版")
        print("       %s" % sha(path))
    d = bytearray(src)
    info = find_main_assembly(d)
    n_us, used_us, long_us, total_us = patch_us(d, info, us_dict)
    n_baml, used_baml, deltas, total_baml, n_bamls = patch_baml(d, info, baml_dict)
    if len(d) != len(src):
        raise RuntimeError("补丁改变了文件长度，已中止")

    missed_us = sorted(set(us_dict) - used_us)
    missed_baml = sorted(set(baml_dict) - used_baml)
    if verbose:
        print("原文件      : %s" % path)
        print("语言包      : %s %s" % (meta["name"], meta["version"]))
        print("#US 字符串  : 共 %d 条，汉化 %d 条" % (total_us, n_us))
        print("BAML 文本   : %d 个资源块，共 %d 条文本，汉化 %d 条" % (n_bamls, total_baml, n_baml))
        print("BAML 块差额 : %s (<=0 为正常，已用空格补齐)" %
              ", ".join("%#x:%+d" % (h, v) for h, v in deltas.items()))
        if long_us:
            print("[跳过] %d 条 #US 译文过长:" % len(long_us))
            for t, z, n, nn in long_us:
                print("   %r -> %r (%d > %d 字节)" % (t[:50], z, nn, n))
        if missed_us:
            print("[未命中] %d 个 #US 词条未在程序中出现:" % len(missed_us))
            for t in missed_us:
                print("   %r" % t[:90])
        if missed_baml:
            print("[未命中] %d 个 BAML 词条未在程序中出现:" % len(missed_baml))
            for t in missed_baml:
                print("   %r" % t[:90])
        changed = sum(1 for x, y in zip(src, d) if x != y)
        print("改动字节数  : %d / %d (%.2f%%)" % (changed, len(d), 100.0 * changed / len(d)))
    return bytes(d), dict(us=n_us, baml=n_baml, missed_us=missed_us,
                          missed_baml=missed_baml, long_us=long_us)


def main():
    ap = argparse.ArgumentParser(description="Kinetik Notes 3.0 简体中文汉化补丁")
    ap.add_argument("--install", action="store_true", help="备份原版并就地把 KinetikNotes.exe 汉化")
    ap.add_argument("--restore", action="store_true", help="从备份还原英文原版")
    ap.add_argument("--output", metavar="FILE", help="生成独立的汉化版文件，不改动原文件")
    ap.add_argument("--source", metavar="FILE", help="指定待汉化的英文 exe（默认上一级目录的官方原版）")
    ap.add_argument("--check", action="store_true", help="只校验并预览，不写文件")
    a = ap.parse_args()

    if a.restore:
        if not os.path.exists(BAK):
            print("没有找到备份文件 %s" % BAK)
            return 1
        shutil.copy2(BAK, EXE)
        print("已还原英文原版：%s" % EXE)
        return 0

    if not os.path.exists(EXE) and not os.path.exists(BAK):
        print("找不到 KinetikNotes.exe")
        return 1

    try:
        patched, stat = build_patch(source=a.source)
    except Exception as e:
        print("汉化失败：%s" % e)
        return 2

    if a.check:
        print("校验通过，未写入任何文件。")
        return 0

    if a.output:
        out = a.output if os.path.isabs(a.output) else os.path.join(ROOT, a.output)
        with open(out, "wb") as f:
            f.write(patched)
        print("已生成：%s" % out)
        return 0

    if a.install:
        if not os.path.exists(BAK):
            shutil.copy2(BAK if os.path.exists(BAK) else EXE, BAK)
            # 若 EXE 已被汉化过，优先用 .bak 作为源（上面 build_patch 已优先 .bak）
        with open(EXE, "wb") as f:
            f.write(patched)
        print("汉化完成，原版已备份为 KinetikNotes.exe.bak")
        print("直接运行 KinetikNotes.exe 即为中文版；运行 还原汉化.bat 可恢复。")
        return 0

    # 默认：生成独立汉化版
    out = os.path.join(HERE, "KinetikNotes.zh-CN.exe")
    with open(out, "wb") as f:
        f.write(patched)
    print("已生成：%s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
