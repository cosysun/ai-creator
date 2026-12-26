"""Native Remotion episode render and knowledge demonstration review metadata."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import shutil

import creator as ws
from narration import FPS, srt

FIELDS = ("知识点", "观众要理解", "视觉机制", "组件或自定义理由", "数据和假设", "静音验收问题")


def load(p, count):
    plan = json.loads(ws.regular(p / "knowledge-plan.json").read_text(encoding="utf8"))
    if not isinstance(plan, list) or not plan:
        raise ValueError("知识演示计划必须有至少一个知识点")
    for item in plan:
        if not isinstance(item, dict) or any(not isinstance(item.get(k), str) or not item[k].strip() for k in FIELDS):
            raise ValueError("请补全知识演示计划")
        a,b = item.get("起始句"),item.get("截至句")
        if type(a) is not int or type(b) is not int or not 1 <= a <= b <= count:
            raise ValueError("知识演示计划句序越界")
    return plan


def checks(plan):
    return [f"知识演示 {i+1}｜{item['知识点']}：{item['静音验收问题']}" for i,item in enumerate(plan)]


def fingerprint(root, entry):
    engine = root / "motion"
    src = (engine / "src").resolve()
    path = ws.regular(entry).resolve()
    if not path.is_relative_to(src) or path.suffix != ".tsx":
        raise ValueError("React 场景必须是 motion/src 内可信 TSX 入口")
    # Bind all local TSX imports and tool settings, not just the entry file.
    h=hashlib.sha256()
    files=sorted(p for p in src.rglob("*") if p.is_file() or p.is_symlink())
    files += [engine / k for k in ("package.json","package-lock.json","tsconfig.json","remotion.config.ts","remotion-ui-lock.json")]
    for p in files:
        h.update(str(p.relative_to(engine)).encode()+b"\0")
        h.update(hashlib.sha256(ws.regular(p).read_bytes()).digest())
    return h.hexdigest()


def render(root, entry, dest, public, cues, frames, credit, full):
    engine=root/"motion"
    fonts=[]
    for name in ("ink","space"):
        font=engine/"fonts"/f"{name}.ttf"
        if font.is_file():
            shutil.copyfile(font,public/font.name); fonts.append(name)
    props=dict(cues=cues,frames=frames,fps=FPS,width=1080 if full else 720,audio=True,credit=credit,fonts=fonts)
    ws.save_json(dest/"props.json",props)
    ws.save_json(dest/"timeline.json",props)
    (dest/"captions.srt").write_text(srt(cues),encoding="utf8")
    cli=engine/"node_modules/.bin/remotion"
    if not cli.is_file():
        raise ValueError("请先 npm --prefix motion ci")
    options=[str(cli),"render",str(entry.resolve()),"Knowledge",str((dest/"film.mp4").resolve()),
                    "--props="+str((dest/"props.json").resolve()),"--public-dir="+str(public.resolve()),
                    "--codec=h264","--crf=16","--concurrency=3"]
    if os.environ.get("CREATOR_BROWSER_EXECUTABLE"):
        options.append("--browser-executable="+os.environ["CREATOR_BROWSER_EXECUTABLE"])
    subprocess.run(options,cwd=engine,check=True)
    return dict(renderer="remotion-react")
