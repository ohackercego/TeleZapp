"""Mede quanto cada biblioteca custa de memoria e de tempo SO por ser
importada (processo novo para cada uma, sem abrir janela nem conectar).
Ferramenta de desenvolvimento: NAO faz parte do aplicativo.
Uso: venv/Scripts/python.exe ferramentas/medicao/memoria_importacao.py"""
import ctypes
import json
import subprocess
import sys
from ctypes import wintypes
from pathlib import Path

SAIDA = Path(__file__).resolve().parent / "saida"

MODULOS = ["wx", "numpy", "cv2", "av", "livekit", "neonize", "telethon",
           "pytgcalls", "soundfile", "sounddevice", "soundcard", "emoji",
           "PIL", "comtypes", "winrt.windows.foundation", "segno",
           "pyzipper", "truststore", "cryptg", "sqlite3", "asyncio", "ssl"]

SONDA = r"""
import ctypes, json, sys, time
from ctypes import wintypes
class PMC(ctypes.Structure):
    _fields_=[("cb",wintypes.DWORD),("PageFaultCount",wintypes.DWORD),
    ("PeakWorkingSetSize",ctypes.c_size_t),("WorkingSetSize",ctypes.c_size_t),
    ("QuotaPeakPagedPoolUsage",ctypes.c_size_t),("QuotaPagedPoolUsage",ctypes.c_size_t),
    ("QuotaPeakNonPagedPoolUsage",ctypes.c_size_t),("QuotaNonPagedPoolUsage",ctypes.c_size_t),
    ("PagefileUsage",ctypes.c_size_t),("PeakPagefileUsage",ctypes.c_size_t),
    ("PrivateUsage",ctypes.c_size_t)]
def med():
    p=PMC(); p.cb=ctypes.sizeof(p)
    ctypes.windll.psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(PMC),wintypes.DWORD]
    ctypes.windll.kernel32.GetCurrentProcess.restype=wintypes.HANDLE
    ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(),ctypes.byref(p),p.cb)
    return p.WorkingSetSize, p.PrivateUsage
a=med(); t=time.perf_counter()
if sys.argv[1]!="-":
    __import__(sys.argv[1])
dt=time.perf_counter()-t
b=med()
print(json.dumps({"ws":b[0]-a[0],"priv":b[1]-a[1],"s":dt,"ws_total":b[0]}))
"""


def medir(mod, vezes=3):
    res = []
    for _ in range(vezes):
        r = subprocess.run([sys.executable, "-I", "-c", SONDA, mod],
                           capture_output=True, text=True, timeout=120)
        try:
            res.append(json.loads(r.stdout.strip().splitlines()[-1]))
        except Exception:
            return None
    res.sort(key=lambda x: x["ws"])
    return res[len(res) // 2]


def main():
    base = medir("-")
    linhas = [f"Processo Python vazio: {base['ws_total']/1e6:.1f} MB de memoria residente", "",
              f"{'biblioteca':28}{'memoria':>10}{'privada':>10}{'tempo':>9}"]
    itens = []
    for m in MODULOS:
        r = medir(m)
        itens.append((m, r))
    for m, r in sorted(itens, key=lambda x: -(x[1]["ws"] if x[1] else -1)):
        if r is None:
            linhas.append(f"{m:28}  (nao importou)")
        else:
            linhas.append(f"{m:28}{r['ws']/1e6:8.1f}MB{r['priv']/1e6:8.1f}MB{r['s']:8.2f}s")
    linhas += ["", "memoria = memoria residente que a importacao acrescenta;",
               "privada = memoria so deste processo; tempo = segundos para importar.",
               "Medianas de 3 execucoes; cada biblioteca em processo novo (inclui o que ela",
               "puxa junto, como numpy)."]
    SAIDA.mkdir(exist_ok=True)
    (SAIDA / "memoria_importacao.txt").write_text("\n".join(linhas), encoding="utf-8")
    print("\n".join(linhas))


if __name__ == "__main__":
    main()
