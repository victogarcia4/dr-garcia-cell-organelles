"""Build the timed English master and study audio. KOKORO_DIR contains Kokoro v1 weights."""

from pathlib import Path
import os
import json
import numpy as np
import soundfile as sf
import subprocess
import imageio_ffmpeg
import hashlib
from kokoro_onnx import Kokoro

os.chdir(Path(__file__).resolve().parent)
Path("cache").mkdir(exist_ok=True)
model = Path(os.environ["KOKORO_DIR"])
k = Kokoro(str(model / "kokoro-v1.0.onnx"), str(model / "voices-v1.0.bin"))
voice = "af_heart"
assert voice in k.get_voices()
scenes = [
    [
        "Cell organelles",
        "A composite cell",
        [
            "How does a cell make a protein and send it outside? Follow a milk protein as different parts of the cell work together.",
            "The plasma membrane controls what enters and leaves. Inside, the cytoplasm surrounds the nucleus.",
            "The fluid part of the cytoplasm is the cytosol. Suspended in it are specialized structures called organelles.",
        ],
    ],
    [
        "Inside the nucleus",
        "Genetic instructions",
        [
            "Look inside the nucleus. The long threads are chromatin, made of DNA and proteins.",
            "A gene in the DNA provides the instructions for our milk protein. The cell copies those instructions into messenger RNA.",
            "The message exits through a pore in the double membrane called the nuclear envelope. The DNA stays inside.",
            "The dense body is the nucleolus. Here, the cell makes ribosomal RNA and assembles ribosome subunits.",
        ],
    ],
    [
        "Ribosomes and ER",
        "Making proteins and lipids",
        [
            "A ribosome reads the message and links amino acids into a protein. Many proteins used in the cytosol are made on free ribosomes.",
            "For our milk protein, the ribosome attaches to the rough endoplasmic reticulum, or rough ER. The growing protein enters the interior and begins to fold.",
            "Ribosomes give rough ER its dotted appearance. Smooth ER lacks attached ribosomes. It helps make lipids, including cholesterol.",
            "A small membrane sac called a transport vesicle carries our protein away from the rough ER.",
        ],
    ],
    [
        "The Golgi apparatus",
        "Sorting and delivery",
        [
            "Follow the gold protein to the Golgi apparatus. Its stack of flattened sacs has a receiving side and a shipping side.",
            "The Golgi apparatus modifies proteins and sorts them for different destinations.",
            "A secretory vesicle carries our milk protein to the plasma membrane.",
            "The vesicle fuses with the membrane and releases the protein outside by exocytosis.",
        ],
    ],
    [
        "Mitochondria",
        "Supplying energy",
        [
            "Building and moving proteins requires energy. Where does the cell get much of its ATP?",
            "Look inside a mitochondrion. Beneath the smooth outer membrane, the inner membrane folds into ridges called cristae.",
            "The folds increase the surface area for proteins that help produce ATP during cellular respiration.",
            "A muscle cell that contracts repeatedly needs a steady supply of ATP. It often contains many mitochondria.",
        ],
    ],
    [
        "Lysosomes and peroxisomes",
        "Breakdown and recycling",
        [
            "These two small sacs look similar. Their enzymes do different jobs.",
            "On the left, digestive enzymes inside a lysosome break down worn cell parts. The cell can reuse many of the smaller molecules.",
            "On the right, a peroxisome helps break down certain fatty acids. Some of its reactions produce hydrogen peroxide.",
            "The enzyme catalase helps protect the cell by converting hydrogen peroxide into water and oxygen.",
        ],
    ],
    [
        "The cytoskeleton",
        "Support and movement",
        [
            "Look at the fibers that extend through the cytoplasm. Together they form the cytoskeleton.",
            "Thin actin microfilaments help the cell change shape. Intermediate filaments help it withstand pulling forces.",
            "Hollow microtubules provide tracks. Here a motor protein carries a vesicle along one of these tracks.",
            "Near the nucleus, the centrosome organizes microtubules. Notice its two centrioles at right angles. Centrosomes also help organize the spindle during cell division.",
        ],
    ],
    [
        "At the cell surface",
        "Specialized structures",
        [
            "Compare three different human cells. Look at how the shape of each surface fits its job.",
            "In the small intestine, short projections called microvilli increase surface area for absorption.",
            "In the airway, motile cilia beat together to move mucus along the surface.",
            "A sperm cell uses one long flagellum to propel itself. When you study a cell, ask what each structure allows the cell to do.",
        ],
    ],
]
experiments = [
    "A cell that secretes large amounts of protein needs many ribosomes on rough ER. If fewer ribosomes attach, the cell has less capacity to make proteins for secretion.",
    "A protein can be made correctly and still end up in the wrong place. If sorting in the Golgi apparatus is disrupted, fewer packages may reach the cell surface.",
    "Airway cilia normally sweep mucus along the surface. If their coordinated beating slows, mucus and trapped particles move more slowly.",
]


def speak(s):
    for a in ["DNA", "RNA", "ATP", "ER"]:
        s = s.replace(a, " ".join(a))
    file = Path("cache/" + hashlib.sha256((voice + s).encode()).hexdigest()[:14] + ".wav")
    if not file.exists():
        x, sr = k.create(s, voice=voice, lang="en-us", speed=1.02)
        assert sr == 24000
        x = x / max(0.01, np.max(abs(x))) * 0.83
        sf.write(file, x, sr)
    return sf.read(file, dtype="float32")[0]


def stamp(t):
    ms = round(t * 1000)
    return f"00:{ms // 60000:02}:{ms // 1000 % 60:02}.{ms % 1000:03}"


parts = []
cues = []
chapters = []
n = 0


def add(x):
    global n
    parts.append(x)
    n += len(x)


def delay(t):
    add(np.zeros(int(24000 * t), np.float32))


for i, (title, loc, lines) in enumerate(scenes):
    chapter = dict(title=title, loc=loc, start=n / 24000, lines=[])
    delay(0.65 if i else 1)
    for s in lines:
        start = n / 24000
        x = speak(s)
        add(x)
        end = n / 24000
        print(round(start, 2), round(end - start, 1), s, flush=True)
        chapter["lines"].append([start, end, s])
        import textwrap

        chunks = textwrap.wrap(s, 39, break_long_words=False)
        if len(chunks) > 2:
            j = min(range(1, len(s)), key=lambda j: abs(j - len(s) / 2) if s[j] == " " else 999)
            chunks = [s[:j], s[j + 1 :]]
        else:
            chunks = [s]
        t = start
        for ix, a in enumerate(chunks):
            stop = end + 0.14 if ix == len(chunks) - 1 else start + (end - start) * len(a) / len(s)
            if len(a) > 41:
                mid = min([j for j, c in enumerate(a) if c == " "], key=lambda j: abs(j - len(a) / 2))
                a = a[:mid] + "\n" + a[mid + 1 :]
            cues.append(f"{stamp(t)} --> {stamp(stop)}\n" + a)
            t = stop
        delay(0.38)
    delay(0.52)
    chapter["end"] = n / 24000
    chapters.append(chapter)
delay(4)
sf.write("cache/voice.wav", np.concatenate(parts), 24000)
Path("cache/scenes.json").write_text(json.dumps(chapters, indent=2))
Path("../app/data.js").write_text(
    "const chapters=" + json.dumps(chapters) + ";\nconst cases=" + json.dumps(experiments) + ";\n"
)
Path("../app/media/English.vtt").write_text("WEBVTT\n\n" + "\n\n".join(cues) + "\n", encoding="utf8")
for i, s in enumerate(experiments):
    x = np.concatenate([np.r_[speak(a + "."), np.zeros(9000)] for a in s[:-1].split(". ")])
    sf.write(f"cache/case{i}.wav", x, 24000)
    subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-loglevel",
            "error",
            "-y",
            "-i",
            f"cache/case{i}.wav",
            f"../app/media/case{i}.mp3",
        ],
        check=True,
    )
