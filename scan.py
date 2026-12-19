import os, time, json, ctypes, shutil
from ctypes import wintypes as w

size = ctypes.WinDLL("kernel32").GetCompressedFileSizeW
size.argtypes = [w.LPCWSTR, ctypes.POINTER(w.DWORD)]
size.restype = w.DWORD


def scan():
    rows = []
    seen = set()
    counts = [0] * 5
    start = time.time()

    def visit(p):
        total = latest = n = 0
        try:
            with os.scandir(p) as it:
                for e in it:
                    try:
                        s = e.stat(follow_symlinks=False)
                        a = s.st_file_attributes
                        if a & (1024 | 4096 | 0x400000):
                            counts[1] += 1
                            continue
                        if a & 16:
                            b, t, k = visit(e.path)
                        else:
                            b = s.st_size
                            t = int(s.st_mtime)
                            k = 1
                            if b >= 1000000:
                                try:
                                    st = os.stat(e.path, follow_symlinks=False)
                                    if st.st_nlink > 1:
                                        if st.st_ino in seen:
                                            counts[2] += b
                                            continue
                                        seen.add(st.st_ino)
                                        counts[4] += b
                                except OSError:
                                    counts[3] += b
                            if a & (512 | 2048):
                                h = w.DWORD()
                                l = size(e.path, ctypes.byref(h))
                                if l != 4294967295:
                                    b = l + (h.value << 32)
                            if b >= 50000000 or (
                                b >= 1000000
                                and e.name.lower().endswith(
                                    (
                                        ".part",
                                        ".partial",
                                        ".crdownload",
                                        ".tmp",
                                        ".download",
                                    )
                                )
                            ):
                                rows.append([e.path[4:], b, t, 0])
                        n += k
                        total += b
                        latest = max(latest, t)
                    except OSError:
                        counts[0] += 1
        except OSError:
            counts[0] += 1
        if total >= 50000000 or len(p) == 7:
            rows.append([p[4:], total, latest, n])
        if len(p.split("\\")) == 4:
            print(p, total // 10**6, round(time.time() - start), flush=True)
        return total, latest, n

    visit("\\\\?\\C:\\")
    with open("next.json", "w") as f:
        json.dump(
            dict(
                rows=sorted(rows, key=lambda r: -r[1]),
                counts=counts,
                stamp=int(time.time()),
                duration=round(time.time() - start),
            ),
            f,
        )
    os.replace("next.json", "data.json")


if __name__ == "__main__":
    scan()
