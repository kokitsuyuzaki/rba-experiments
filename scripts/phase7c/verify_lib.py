"""Phase 7c: マニフェストと S3 を突き合わせる補助。

sha256sum の出力は `<64 桁の 16 進><空白 2 文字><パス>` なので、空白を含むパス
（/data/rba に 9 件ある）を壊さないよう、フィールド分割ではなく先頭 66 文字で切る。
"""
import pathlib


def load_sha256(path="/data/tmp/phase7c_backup/sha256_raw.txt"):
    """{相対パス: sha256} を返す。"""
    out = {}
    with open(path, encoding="utf-8", errors="surrogateescape") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if len(line) < 67:
                continue
            digest, rel = line[:64], line[66:]
            out[rel] = digest
    return out


def load_meta(path="/data/tmp/phase7c_backup/files_meta.tsv"):
    """{相対パス: (バイト数, mtime)} を返す。"""
    out = {}
    with open(path, encoding="utf-8", errors="surrogateescape") as fh:
        for line in fh:
            rel, size, mtime = line.rstrip("\n").split("\t")
            out[rel] = (int(size), mtime)
    return out


if __name__ == "__main__":
    import sys
    sha, meta = load_sha256(), load_meta()
    print(f"sha256 rows: {len(sha)}")
    print(f"meta rows:   {len(meta)}")
    missing = sorted(set(meta) - set(sha))
    extra = sorted(set(sha) - set(meta))
    print(f"meta にあって sha256 に無い: {len(missing)}")
    for m in missing[:20]:
        print("   ", m)
    print(f"sha256 にあって meta に無い: {len(extra)}")
    for m in extra[:20]:
        print("   ", m)
    total = sum(s for s, _ in meta.values())
    print(f"total bytes: {total}  ({total/1e9:.1f} GB, {total/2**30:.1f} GiB)")
    sys.exit(1 if (missing or extra) else 0)
