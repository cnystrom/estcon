"""Headless DOSBox driver for black-box observation of the original game.
Runs only on our own X display :197. Never touches the EXEs' bytes."""
import os, subprocess, time, shutil, hashlib, json, signal
DISPLAY = ":197"
ENV = dict(os.environ, DISPLAY=DISPLAY)
ROOT = "/workspace/ec-run"
CONF = """[sdl]
output=surface
[dosbox]
machine=svga_s3
memsize=16
[cpu]
core=normal
cputype=386
cycles=fixed 3000
[render]
scaler=none
[mixer]
nosound=true
[speaker]
pcspeaker=false
[serial]
serial1=disabled
serial2=disabled
[autoexec]
mount c {root}
c:
cd {gamedir}
"""
class Dos:
    def __init__(self):
        self.proc = None
    def start(self, gamedir, cmd, wait=4):
        self.stop()
        conf = "/tmp/lab-dosbox.conf"
        open(conf, "w").write(CONF.format(root=ROOT, gamedir=gamedir) + cmd + "\n")
        self.proc = subprocess.Popen(["dosbox", "-conf", conf], env=ENV,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(wait)
        self.win = None
        for _ in range(20):
            out = subprocess.run(["xdotool", "search", "--pid", str(self.proc.pid)],
                                 env=ENV, capture_output=True, text=True).stdout.split()
            if out:
                self.win = out[-1]; break
            time.sleep(0.5)
    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try: self.proc.wait(5)
            except Exception: self.proc.kill()
        self.proc = None
    def _focus(self):
        subprocess.run(["xdotool", "windowactivate", "--sync", self.win], env=ENV, capture_output=True)
        subprocess.run(["xdotool", "windowfocus", "--sync", self.win], env=ENV, capture_output=True)
    def key(self, *keys, pause=0.6):
        self._focus()
        for k in keys:
            if k.startswith("T:"):
                subprocess.run(["xdotool", "type", "--delay", "70", k[2:]], env=ENV)
            else:
                subprocess.run(["xdotool", "key", "--delay", "70", k], env=ENV)
            time.sleep(pause)
    def line(self, text, pause=1.2):
        """type text then Enter"""
        if text: self.key("T:" + text, pause=0.2)
        self.key("Return", pause=pause)
    def shot(self, path):
        subprocess.run(["import", "-window", self.win, path], env=ENV)
        return path

def snapshot(gamedir_host, dest):
    if os.path.exists(dest): shutil.rmtree(dest)
    shutil.copytree(gamedir_host, dest)
    return dest

# files and directories only EC 2.0 writes (the original ignores them;
# FORMATS.md, "EC 2.0's own files")
EC2_ONLY = {"EC2TURNS", "EC2SYSOP.MSG", "EC2.LCK", "EC2.CFG"}

def diff_dirs(a, b):
    """report changed byte offsets per file"""
    out = {}
    for f in sorted(set(os.listdir(a)) | set(os.listdir(b))):
        if f.upper() in EC2_ONLY:
            continue
        pa, pb = os.path.join(a, f), os.path.join(b, f)
        if not (os.path.isfile(pa) and os.path.isfile(pb)):
            out[f] = "added" if os.path.isfile(pb) else "removed"; continue
        da, db = open(pa, "rb").read(), open(pb, "rb").read()
        if da == db: continue
        ch = [(i, da[i] if i < len(da) else None, db[i] if i < len(db) else None)
              for i in range(max(len(da), len(db)))
              if (da[i] if i < len(da) else None) != (db[i] if i < len(db) else None)]
        out[f] = {"len": (len(da), len(db)), "changes": ch}
    return out

def fmt_diff(d, recsize=None):
    lines = []
    for f, v in d.items():
        if isinstance(v, str):
            lines.append(f"{f}: {v}"); continue
        rs = (recsize or {}).get(f)
        lines.append(f"{f}: len {v['len'][0]}->{v['len'][1]}, {len(v['changes'])} bytes changed")
        for off, x, y in v["changes"][:80]:
            loc = f"rec{off//rs}+{off%rs}" if rs else ""
            fx = "--" if x is None else f"{x:02x}"
            fy = "--" if y is None else f"{y:02x}"
            lines.append(f"  @{off:5d} {loc:10s} {fx} -> {fy}")
        if len(v["changes"]) > 80: lines.append("  ...")
    return "\n".join(lines)

EXE = "/workspace/ec-run/v150u"
SNAPS = "/workspace/esterian-conquest/lab/snaps"
DORINFO = ("TEST BBS\r\nCHRIS\r\nSYSOP\r\nCOM0\r\n0 BAUD,N,8,1\r\n0\r\n{first}\r\n{last}\r\n"
           "DENVER, CO\r\n{ansi}\r\n100\r\n60\r\n")
def gdir(name): return os.path.join(EXE, name)
def dosdir(name): return "\\v150u\\" + name
def new_game(d, name, players="a", setup_src=None):
    G = gdir(name); os.makedirs(G, exist_ok=True)
    for f in os.listdir(G): os.remove(os.path.join(G, f))
    d.start(dosdir(name), r"..\ECUTIL")
    d.key("F4"); d.key("x"); d.key("y", pause=1.5)
    d.key("F1"); d.key("y"); d.key(players); d.key("n", pause=1); d.key("Return", pause=4)
    d.key("F10", pause=1.5)
    return G
def dorinfo(name, first="CHRIS", last="TEST", ansi=0):
    open(os.path.join(gdir(name), "DORINFO1.DEF"), "w", newline="").write(
        DORINFO.format(first=first, last=last, ansi=ansi))
def game(d, name, first="CHRIS", last="TEST", ansi=0, restart=True):
    """start ECGAME at DOS prompt (dosbox already in that dir)"""
    dorinfo(name, first, last, ansi)
    if restart: d.start(dosdir(name), "")
    d.line(r"..\ECGAME DORINFO1.DEF", pause=4)
    d.line("y" if ansi else "n", pause=3)   # ANSI?
def maint(d, args="/I /R"):
    d.line(r"..\ECMAINT " + args, pause=12)

def restore(snap, name):
    G = gdir(name)
    for f in os.listdir(G): os.remove(os.path.join(G, f))
    for f in os.listdir(os.path.join(SNAPS, snap)):
        shutil.copy2(os.path.join(SNAPS, snap, f), G)
RS = {'PLANETS.DAT':97,'FLEETS.DAT':54,'PLAYER.DAT':110,'DATABASE.DAT':100,'BASES.DAT':35}
def experiment(d, eid, base, name, steps, desc, after_login_returns=3):
    """restore base, log in as CHRIS TEST, run steps(d), quit, snapshot, diff, log"""
    restore(base, name)
    game(d, name)
    for i in range(after_login_returns): d.key("Return", pause=1.5)
    steps(d)
    d.shot(f"/workspace/esterian-conquest/lab/log/{eid}.png")
    for _ in range(4): d.line("q", pause=0.8)
    d.line("y", pause=3)
    out = SNAPS + "/" + eid
    snapshot(gdir(name), out)
    txt = f"# {eid}: {desc}\nbase={base}\n" + fmt_diff(diff_dirs(SNAPS + "/" + base, out), RS) + "\n"
    open(f"/workspace/esterian-conquest/lab/log/{eid}.txt", "w").write(txt)
    return txt
