import concurrent.futures, hashlib, pathlib, re, subprocess, urllib.parse
root=pathlib.Path("_site")
origin="https://apex-drift-aurora.sassymandrill64.chatgpt.site/"
manifest=pathlib.Path("release.sha256")
entries={}
for n,line in enumerate(manifest.read_text(encoding="utf-8").splitlines(),1):
    expected, sep, path=line.partition("  ")
    parts=path.split("/")
    unsafe=(not sep or not re.fullmatch(r"[0-9a-f]{64}",expected) or not path or any(p in ("",".","..") or p.lower() in (".git",".github") for p in parts) or any(not c.isprintable() or c in "\\%:?#" for c in path) or path in entries)
    if unsafe:
        raise SystemExit(f"Invalid release manifest on line {n}: {path!r}")
    entries[path]=expected
if not 1 <= len(entries) <= 1500 or "index.html" not in entries:
    raise SystemExit("Invalid release manifest size or entry")
def download(pair):
    path,expected=pair
    dest=root.joinpath(*path.split("/"))
    dest.parent.mkdir(parents=True,exist_ok=True)
    url=origin+("" if path=="index.html" else urllib.parse.quote(path,safe="/"))+"?v=09"
    subprocess.run(["curl","--globoff","--location","--max-redirs","3","--proto-redir","=https","--fail","--silent","--show-error","--retry","2","--max-time","120","--proto","=https","--output",str(dest),url],check=True)
    data=dest.read_bytes()
    if path=="index.html" and hashlib.sha256(data).hexdigest()!=expected:
        # Host-specific injected script is not part of the original game.
        data=re.sub(rb'<script>\(function\(\)\{function c\(\)\{var b=a\.contentDocument.*?__CF\$cv\$?params.*?</script>(?=</body></html>)',b'',data,count=1,flags=re.S)
    if hashlib.sha256(data).hexdigest()!=expected:
        if path=="index.html":
            print(f"Index mismatch: bytes={len(data)}, hash={hashlib.sha256(data).hexdigest()}, prefix={data[:120].hex()}",flush=True)
        raise RuntimeError("SHA256 mismatch: "+path)
    dest.write_bytes(data)
    return len(data)
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as workers:
    total=sum(workers.map(download,entries.items()))
(root/".nojekyll").touch()
print(f"Verified {len(entries)} release files, {total} bytes")
