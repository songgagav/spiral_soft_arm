"""校验 V59 文件。指定 --output 后，同时按原始目录和顺序复原所选 ZIP。"""

import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
COUNTS = {"首件制作": 190, "工程复查": 83, "运动复查": 687}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def payload(group, name, row):
    path = ROOT / group / name
    if row.get("zipped"):
        with ZipFile(path.with_suffix(".step.zip")) as archive:
            require(archive.namelist() == [path.name], f"总装压缩包内容异常 {path}")
            data = archive.read(path.name)
    else:
        data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == row["sha256"], f"文件内容已变化 {path}")
    return data


def read_group(group, entry):
    files = entry["files"]
    require(len(files) == COUNTS[group], f"{group} 文件数不符")
    prefix = "" if group == "运动复查" else f"SpiRobs_v59_{group}/"
    require(entry["prefix"] == prefix, f"{group} 目录前缀不符")
    for name, row in files.items():
        p = PurePosixPath(name)
        require(not p.is_absolute() and ".." not in p.parts and "\\" not in name
                and ":" not in name and name == p.as_posix(), f"路径异常 {name}")
        yield prefix + name, row, payload(group, name, row)


def restore(group, entry, output):
    # 原始 ZIP 保存了 Windows 文件属性、本地时间和写入顺序。
    output.mkdir(parents=True, exist_ok=True)
    destination = output / f"SpiRobs_v59_双机型{group}包.zip"
    require(not destination.exists(), f"目标已存在，请另选输出目录 {destination}")
    with TemporaryDirectory(dir=output) as tmp:
        result = Path(tmp) / destination.name
        with ZipFile(result, "x", ZIP_DEFLATED) as archive:
            for name, row, data in read_group(group, entry):
                stamp = datetime.strptime(row["time"], "%Y%m%d%H%M%S")
                info = ZipInfo(name, stamp.timetuple()[:6])
                info.create_system = 0
                info.external_attr = entry["attr"]
                archive.writestr(info, data, ZIP_DEFLATED, compresslevel=entry["level"])
        with ZipFile(result) as archive:
            expected = [entry["prefix"] + n for n in entry["files"]]
            require(archive.namelist() == expected and archive.testzip() is None,
                    f"{group} ZIP 回读失败")
            for name, row in entry["files"].items():
                with archive.open(entry["prefix"] + name) as stream:
                    require(hashlib.sha256(stream.read()).hexdigest() == row["sha256"],
                            f"压缩后内容有误 {name}")
        digest = sha256(result)
        result.rename(destination)
        print(destination, digest)
        if digest != entry["sha256"]:
            print("压缩包字节与原包不同，可能由压缩库版本引起。已核实包内每个文件的 SHA-256。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=COUNTS, help="仅处理指定的交付包")
    parser.add_argument("--output", type=Path, help="生成 ZIP 的目录，省略时只校验")
    args = parser.parse_args()
    entries = json.loads((ROOT / "交付索引.json").read_text(encoding="utf-8"))
    for group in ([args.only] if args.only else COUNTS):
        if args.output:
            restore(group, entries[group], args.output)
        else:
            for _ in read_group(group, entries[group]):
                pass
        print(f"{group} 校验通过，共 {COUNTS[group]} 个文件")


if __name__ == "__main__":
    main()
