"""Audit relative Markdown links, archived sources and naming."""
from pathlib import Path
import re
import subprocess as sp
import tempfile

ROOT=Path(__file__).resolve().parents[1]
def main():
    for path in ROOT.rglob("*.md"):
        if ".git" in path.parts:
            continue
        text=path.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)]+)\)",text):
            if target.startswith(("http:","https:","#","mailto:")):
                continue
            local=target.split("#",1)[0]
            assert not local or (path.parent/local).exists(),(path.relative_to(ROOT),target)
    for path in ROOT.rglob("*"):
        if not path.is_file() or ".git" in path.parts:
            continue
        assert not re.search(r"(^|[_.-])nce([_.-]|$)",path.name,re.I),path.relative_to(ROOT)
        if path.suffix in (".md",".S",".nas0",".nas1",".nas2",".nas3",".py",".yml"):
            if path.name=="test_repository_layout.py":
                continue
            assert not re.search(r"\bNCE\b",path.read_text(encoding="utf-8")),path.relative_to(ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        for name,size in (("nice/planes/x86_64-linux.S",3806),
                          ("nice/escape/x86_64-linux.S",3642),
                          ("dispatch/direct.S",3640),("dispatch/string.S",3635),
                          ("dispatch/sign.S",3642)):
            src=ROOT/"archive/research"/name
            sp.run(["as","--64","-o",str(folder/"audit.o"),str(src)],check=True)
            assert not sp.check_output(["nm","-u",str(folder/"audit.o")],text=True).strip()
            sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
            assert (folder/"audit").stat().st_size==size
    print("Repository layout: links, NiCE naming and five archived source sizes passed")

if __name__=="__main__":
    main()
