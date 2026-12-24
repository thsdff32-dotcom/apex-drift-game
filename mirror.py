import concurrent.futures, hashlib, pathlib, re, subprocess, sys
root=pathlib.Path("_site")
origin="https://apex-drift-aurora.sassymandrill64.chatgpt.site/"
manifest=pathlib.Path("release.sha256")
entries={}
for line in manifest.read_text().splitlines():
    expected, path=line.split("  ",1)
    if not re.fullmatch(r"[0-9a-f]{64}",expected) or not re.fullmatch(r"[A-Za-z0-9._/-]+",path) or any(p in ("",".","..") for p in path.split("/")) or path in entries:
        raise SystemExit("Invalid release manifest")
    entries[path]=expected
if not 1 <= len(entries) <= 1500 or "index.html" not in entries:
    raise SystemExit("Invalid release manifest size or entry")
def download(pair):
    path,expected=pair
    dest=root.joinpath(*path.split("/"))
    dest.parent.mkdir(parents=True,exist_ok=True)
    url=origin+("" if path=="index.html" else path)+"?v=09"
    subprocess.run(["curl","--location","--max-redirs","3","--proto-redir","=https","--fail","--silent","--show-error","--retry","2","--max-time","120","--proto","=https","--output",str(dest),url],check=True)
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
