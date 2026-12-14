"use strict";
const $ = (id) => document.getElementById(id);
const video = $("film"),
  sound = $("listen"),
  experiment = $("explain");
let player = video,
  current = -1,
  shortcuts = true;
try {
  shortcuts = localStorage.getItem("cell-organelles-keys") !== "off";
} catch {}
// Browsers commonly block external caption requests under file://.
if (location.protocol === "file:" && typeof VTTCue === "function") {
  const track = video.querySelector("track");
  track.remove();
  const local = video.addTextTrack("captions", "English", "en");
  local.mode = "hidden";
  for (const ch of chapters)
    for (const [start, end, text] of ch.lines)
      local.addCue(new VTTCue(start, end + 0.14, text));
}
const slides = [
  "cover",
  "nucleus",
  "er",
  "golgi",
  "mitochondrion",
  "recycling",
  "fibers",
  "surface",
];
const descriptions = [
  "A cutaway cell shows a teal boundary around a violet nucleus, folded membranes, orange mitochondria and smaller sacs suspended in cytosol.",
  "The nucleus contains colored chromatin threads and a dense pink nucleolus. A gold RNA message exits through a pore between the two layers of the nuclear envelope.",
  "On the left, small ribosomes stud sheets of rough ER. The gold protein grows and travels in a vesicle. Blue tubes of smooth ER on the right lack ribosomes.",
  "Gold cargo moves from the receiving side of a green stack of sacs to its shipping side. A vesicle travels right and fuses with the plasma membrane, releasing the protein.",
  "A cutaway mitochondrion shows a smooth outer boundary around a deeply folded inner membrane. The folds are cristae.",
  "On the left, material inside a lysosome separates into smaller pieces. On the right, a peroxisome uses enzymes to process fatty acids and break down peroxide.",
  "Two cylindrical centrioles lie at right angles. A motor protein carries a round vesicle along a microtubule above a set of thinner fibers.",
  "Three views show short intestinal microvilli, beating airway cilia moving mucus, and a sperm cell with a single moving tail.",
];
const stamp = (t) =>
  String(Math.floor(t / 60)).padStart(2, "0") +
  ":" +
  String(Math.floor(t % 60)).padStart(2, "0");
const press = (el, b) => el.setAttribute("aria-pressed", String(b));
$("chapters").innerHTML = chapters
  .map(
    (ch, i) =>
      "<button><b>0" +
      (i + 1) +
      "</b><span>" +
      ch.title +
      "</span><time>" +
      stamp(ch.start) +
      "</time></button>",
  )
  .join("");
const buttons = [...$("chapters").children];
buttons.forEach(
  (b, i) => (b.onclick = () => jump(chapters[i].start + 0.46, !player.paused)),
);
function update() {
  const t = player.currentTime;
  const n = Math.max(
    0,
    chapters.findLastIndex((ch) => ch.start <= t),
  );
  const ch = chapters[n];
  if (n !== current) {
    buttons.forEach((b, i) => b.setAttribute("aria-current", String(i === n)));
    $("where").textContent = "0" + (n + 1) + "  /  " + ch.loc;
    const still = $("still").querySelector("img");
    still.src = "media/" + slides[n] + ".jpg";
    still.alt = descriptions[n];
    current = n;
  }
  const phrase = ch.lines.findLast((l) => l[0] <= t);
  $("words").textContent =
    t >= ch.end
      ? "Created by Dr. Victor Garcia Martinez, MSN-FNP, RN · Lone Star College-North Harris"
      : phrase?.[2] || descriptions[n];
  $("watch").textContent = player.ended
    ? "Replay journey"
    : player.paused
      ? "Play journey"
      : "Pause journey";
}
function toggle() {
  if (player.paused)
    player.play().catch(() => {
      $("words").textContent = "Use the media controls to start playback.";
    });
  else player.pause();
}
function jump(t, resume = false, focus = false) {
  experiment.pause();
  player.pause();
  player.currentTime = t;
  update();
  if (resume) toggle();
  if (focus) {
    $("journey").focus();
    $("journey").scrollIntoView({ block: "start" });
  }
}
function mode(reduce) {
  const next = reduce ? sound : video;
  if (next === player) return;
  player.pause();
  const t = player.currentTime;
  next.preload = "metadata";
  next.volume = player.volume;
  next.muted = player.muted;
  next.playbackRate = player.playbackRate;
  next.currentTime = t;
  player = next;
  video.hidden = reduce;
  $("still").hidden = !reduce;
  press($("motion"), reduce);
  $("cc").hidden = reduce;
  update();
}
$("watch").onclick = toggle;
$("motion").onclick = () => mode(player === video);
document.addEventListener("lsc-accessibility-change", (e) =>
  mode(e.detail.reduceMotion),
);
mode(window.LSCAccessibility?.prefersReducedMotion() || false);
for (const el of [sound, video]) {
  for (const ev of ["play", "timeupdate", "pause", "ended", "seeked"])
    el.addEventListener(ev, () => {
      if (el === player) update();
    });
  el.onplay = () => experiment.pause();
  el.onratechange = () => {
    if (el === player) {
      $("rate").value = el.playbackRate + "×";
      experiment.playbackRate = el.playbackRate;
    }
  };
  el.onvolumechange = () => {
    experiment.volume = el.volume;
    experiment.muted = el.muted;
  };
}
experiment.onplay = () => player.pause();
$("rate").onchange = () =>
  (player.defaultPlaybackRate = player.playbackRate =
    parseFloat($("rate").value));
function captions() {
  const track = video.textTracks[0];
  track.mode = track.mode === "showing" ? "disabled" : "showing";
  press($("cc"), track.mode === "showing");
}
$("cc").onclick = captions;
video.textTracks.onchange = () =>
  press($("cc"), video.textTracks[0].mode === "showing");
update();
function showDialog(script) {
  player.pause();
  experiment.pause();
  $("dialogtitle").textContent = script ? "Transcript" : "Keyboard shortcuts";
  $("inside").innerHTML = script
    ? '<a href="transcript.txt">Descriptive transcript</a>' +
      chapters
        .map(
          (ch, i) =>
            "<h3>" +
            ch.title +
            '</h3><p class="muted">' +
            descriptions[i] +
            "</p>" +
            ch.lines
              .map(
                ([t, end, s]) =>
                  '<button data-sec="' +
                  t +
                  '"><time>' +
                  stamp(t) +
                  "</time>" +
                  s +
                  "</button>",
              )
              .join(""),
        )
        .join("")
    : "<p><b>K</b> plays or pauses the journey.</p><p><b>J</b> goes back 10 seconds. <b>L</b> skips ahead 10 seconds.</p><p><b>C</b> toggles video captions.</p><p><b>T</b> opens the transcript. Select a line to hear it.</p><p><b>Alt + A</b> opens accessibility preferences.</p><p><b>Escape</b> closes a dialog.</p><p>These shortcuts are active outside media controls, form fields and dialogs.</p>";
  if (!script) {
    const label = document.createElement("label"),
      checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.checked = shortcuts;
    checkbox.onchange = () => {
      shortcuts = checkbox.checked;
      try {
        localStorage.setItem("cell-organelles-keys", shortcuts ? "on" : "off");
      } catch {}
    };
    label.append(checkbox, "Enable single-letter shortcuts");
    $("inside").prepend(label);
  }
  $("modal").showModal();
  $("modal").scrollTop = 0;
}
$("inside").onclick = (e) => {
  const b = e.target.closest("[data-sec]");
  if (b) {
    $("modal").close();
    jump(+b.dataset.sec, true, true);
  }
};
$("script").onclick = () => showDialog(true);
$("keys").onclick = () => showDialog(false);
$("close").onclick = () => $("modal").close();
document.addEventListener("keydown", (e) => {
  if (
    !shortcuts ||
    e.altKey ||
    e.ctrlKey ||
    e.metaKey ||
    document.querySelector("dialog[open]") ||
    e.target.closest("input,select,audio,video,textarea")
  )
    return;
  const key = e.key.toLowerCase();
  if (key === "k") toggle();
  if (key === "j" || key === "l")
    jump(
      Math.max(
        0,
        Math.min(
          player.duration || 232.74,
          player.currentTime + (key === "j" ? -10 : 10),
        ),
      ),
      !player.paused,
    );
  if (key === "c" && player === video) captions();
  if (key === "t") showDialog(true);
});
const features = [
  [
    "Nucleolus",
    "nucleus",
    42,
    49,
    "The dense pink body inside the nucleus makes ribosomal RNA and assembles ribosome subunits.",
    24,
  ],
  [
    "Nuclear pore",
    "nucleus",
    55,
    50,
    "The small openings in the nuclear envelope regulate the passage of material, including messenger RNA.",
    24,
  ],
  [
    "Rough ER",
    "er",
    26,
    51,
    "Look for the dots on the sheets. These ribosomes make proteins for secretion, membranes and certain organelles.",
    54,
  ],
  [
    "Smooth ER",
    "er",
    72,
    50,
    "The tubes lack attached ribosomes. They help make lipids, including cholesterol.",
    54,
  ],
  [
    "Golgi apparatus",
    "golgi",
    39,
    50,
    "These flattened sacs modify, sort and package cargo such as secreted proteins.",
    90,
  ],
  [
    "Cristae",
    "mitochondrion",
    50,
    50,
    "Folds of the inner mitochondrial membrane provide surface area for proteins involved in ATP production.",
    115,
  ],
  [
    "Lysosome",
    "recycling",
    30,
    50,
    "Digestive enzymes here break down worn cell material into smaller components.",
    144,
  ],
  [
    "Peroxisome",
    "recycling",
    70,
    50,
    "Enzymes here break down certain fatty acids. Catalase helps convert hydrogen peroxide to water and oxygen.",
    144,
  ],
];
function selectFeature(i) {
  const [name, n, x, y, body] = features[i];
  $("anatomy").src = "media/" + n + ".jpg";
  $("anatomy").alt = "The ring marks " + name + ". " + body;
  $("pin").style.left = x + "%";
  $("pin").style.top = y + "%";
  $("structureText").innerHTML =
    "<h3>" + name + "</h3><p>" + body + "</p><button>Review the scene</button>";
  $("structureText").querySelector("button").onclick = () =>
    jump(features[i][5], true, true);
  [...$("structures").children].forEach((b, j) => press(b, i === j));
}
features.forEach(([name], i) => {
  const b = document.createElement("button");
  b.textContent = name;
  b.onclick = () => {
    player.pause();
    selectFeature(i);
  };
  $("structures").append(b);
});
selectFeature(0);
document.querySelectorAll("[data-view]").forEach(
  (b) =>
    (b.onclick = () => {
      player.pause();
      experiment.pause();
      document.querySelectorAll("[data-view]").forEach((a) => {
        press(a, a === b);
        $(a.dataset.view).hidden = a !== b;
      });
    }),
);
function condition() {
  player.pause();
  experiment.pause();
  const i = $("condition").selectedIndex;
  $("changed").textContent = $("condition").options[i].text;
  $("normal").textContent = [
    "Ribosomes attach to rough ER to make proteins for secretion.",
    "The Golgi sorts proteins into vesicles bound for different destinations.",
    "Motile cilia move a layer of mucus along the airway.",
  ][i];
  $("result").textContent = cases[i];
  experiment.defaultPlaybackRate = player.playbackRate;
  experiment.src = "media/case" + i + ".mp3";
  experiment.playbackRate = player.playbackRate;
  document.querySelector(".review").onclick = () =>
    jump([62.9, 97.5, 215.4][i], true, true);
}
$("condition").onchange = condition;
condition();
const quiz = [
  [
    "Which structure assembles ribosome subunits?",
    ["A lysosome", "The nucleolus", "The Golgi apparatus"],
    1,
    "The nucleolus makes ribosomal RNA and assembles the subunits inside the nucleus.",
    44.6,
  ],
  [
    "A cell makes large amounts of cholesterol. Which membrane network would you expect to be especially well developed?",
    ["Rough ER", "Nuclear envelope", "Smooth ER"],
    2,
    "Smooth ER makes lipids, including cholesterol.",
    73.6,
  ],
  [
    "Which route does a secreted milk protein follow?",
    [
      "Rough ER → Golgi → secretory vesicle → plasma membrane",
      "Golgi → nucleus → lysosome",
      "Smooth ER → nucleus → mitochondrion",
    ],
    0,
    "Transport vesicles carry proteins from the rough ER to the Golgi. Secretory vesicles then deliver them to the membrane.",
    89.9,
  ],
  [
    "Why are cristae useful in a muscle cell?",
    [
      "They digest worn components.",
      "They provide more inner membrane surface for ATP production.",
      "They package proteins for secretion.",
    ],
    1,
    "Mitochondrial folds increase the area available to proteins involved in ATP production.",
    120.4,
  ],
  [
    "Which modifications help move mucus along an airway?",
    ["Microvilli", "A sperm flagellum", "Motile cilia"],
    2,
    "Coordinated ciliary beating moves material along the cell surface. Microvilli increase area for absorption.",
    215.4,
  ],
];
let index = 0,
  score = 0,
  marked = false;
function ask(focus) {
  marked = false;
  $("feedback").textContent = "";
  $("revisit").hidden = true;
  $("submit").hidden = false;
  $("submit").textContent = "Check answer";
  const [q, options] = quiz[index];
  $("practice").innerHTML =
    "<fieldset><legend>" +
    (index + 1) +
    " of 5 · " +
    q +
    "</legend>" +
    options
      .map(
        (s, i) =>
          '<label><input type="radio" name="option" value="' +
          i +
          '">' +
          s +
          "</label>",
      )
      .join("") +
    "</fieldset>";
  if (focus) $("practice").querySelector("input").focus();
}
$("reset").onclick = () => {
  index = score = 0;
  ask(true);
};
$("submit").onclick = () => {
  if (marked) {
    if (++index < quiz.length) return ask(true);
    $("submit").hidden = $("revisit").hidden = true;
    $("practice").textContent = "";
    $("feedback").textContent = "You answered " + score + " of 5 correctly.";
    $("reset").focus();
    return;
  }
  const answer = $("practice").querySelector("input:checked");
  if (!answer) {
    $("feedback").textContent = "Choose one answer first.";
    return;
  }
  const correct = +answer.value === quiz[index][2];
  if (correct) score++;
  $("feedback").textContent =
    (correct ? "Correct. " : "Review this idea. ") + quiz[index][3];
  $("practice").querySelector("fieldset").disabled = true;
  marked = true;
  $("revisit").hidden = false;
  $("revisit").onclick = () => jump(quiz[index][4], true, true);
  $("submit").textContent = index === 4 ? "See score" : "Next question";
};
ask(false);

const rounds = [
  [
    1,
    "Where is the gene for a milk protein located?",
    ["Nucleus", "Golgi apparatus"],
    0,
    "The gene is part of nuclear DNA. A messenger RNA copy carries its instructions out.",
  ],
  [
    2,
    "What links amino acids to build the protein?",
    ["Smooth ER", "A ribosome"],
    1,
    "A ribosome reads messenger RNA. For this secreted protein, it attaches to the rough ER.",
  ],
  [
    2,
    "Which structure carries our protein from the ER to the Golgi?",
    ["Transport vesicle", "Nuclear pore"],
    0,
    "The protein travels inside a small membrane-bound sac.",
  ],
  [
    3,
    "Which structure modifies and sorts the protein before secretion?",
    ["Mitochondrion", "Golgi apparatus"],
    1,
    "The receiving side accepts incoming cargo. The shipping side sends it toward its destination.",
  ],
  [
    3,
    "What releases this protein at the cell surface?",
    ["Endocytosis", "Exocytosis"],
    1,
    "The secretory vesicle fuses with the plasma membrane and releases the protein outside.",
  ],
];
let stage = 0;
function setStage(focus = false) {
  const [scene, q, answers, answer, why] = rounds[stage];
  const view = $("scene");
  view.src = "media/" + slides[scene] + ".jpg";
  view.alt = descriptions[scene];
  $("step").textContent =
    "Step " +
    (stage + 1) +
    " of " +
    rounds.length +
    " · " +
    chapters[scene].title;
  $("prompt").textContent = q;
  $("choices").replaceChildren();
  $("hint").textContent = "";
  $("advance").hidden = true;
  answers.forEach((a, j) => {
    const b = document.createElement("button");
    b.textContent = a;
    b.onclick = () => {
      [...$("choices").children].forEach((el) => press(el, b === el));
      $("hint").textContent =
        (j === answer ? "Correct. " : "Look again. ") + why;
      $("advance").hidden = j !== answer;
      $("advance").textContent =
        stage === rounds.length - 1 ? "Start again" : "Next step";
    };
    $("choices").append(b);
  });
  $("replay").onclick = () => jump(chapters[scene].start + 0.46, true, true);
  if (focus) $("prompt").focus();
}
$("advance").onclick = () => {
  stage = (stage + 1) % rounds.length;
  setStage(true);
};
setStage();

const bank = [
  [
    "Plasma membrane",
    "Controls which substances enter and leave the cell.",
    "A phospholipid bilayer with embedded proteins forms the selective boundary.",
    0,
  ],
  [
    "Cytoplasm",
    "Contains the cytosol, organelles and cytoskeleton outside the nucleus.",
    "Cytosol is the fluid part of this region.",
    0,
  ],
  [
    "Nucleus",
    "Houses the cell’s chromosomes inside a double membrane.",
    "Nuclear pores control traffic through the envelope.",
    1,
  ],
  [
    "Chromatin",
    "Packages DNA with proteins inside the nucleus.",
    "Long threads condense into visible chromosomes during cell division.",
    1,
  ],
  [
    "Nucleolus",
    "Makes ribosomal RNA and assembles ribosome subunits.",
    "This dense region lies inside the nucleus.",
    1,
  ],
  [
    "Ribosome",
    "Reads messenger RNA and joins amino acids.",
    "Free and attached ribosomes both make proteins.",
    2,
  ],
  [
    "Rough ER",
    "Receives newly made secretory proteins as they enter its interior and fold.",
    "Attached ribosomes give its membranes a dotted appearance.",
    2,
  ],
  [
    "Smooth ER",
    "Makes lipids, including cholesterol, on membranes without attached ribosomes.",
    "Its membrane network often looks tubular.",
    2,
  ],
  [
    "Golgi apparatus",
    "Modifies and sorts proteins in stacked, flattened sacs.",
    "It receives cargo from the ER and directs it to different destinations.",
    3,
  ],
  [
    "Vesicle",
    "Carries material in a small membrane-bound sac between cell compartments.",
    "A secretory vesicle can fuse with the plasma membrane.",
    3,
  ],
  [
    "Mitochondrion",
    "Produces much of a typical aerobic cell’s ATP using a folded inner membrane.",
    "The folds are called cristae.",
    4,
  ],
  [
    "Lysosome",
    "Digests worn cell structures and makes their components available for reuse.",
    "Its digestive enzymes work inside an acidic compartment.",
    5,
  ],
  [
    "Peroxisome",
    "Breaks down certain fatty acids and contains catalase to break down hydrogen peroxide.",
    "Oxidative reactions in this compartment can generate peroxide.",
    5,
  ],
  [
    "Cytoskeleton",
    "Provides support and internal tracks through a network of protein fibers.",
    "Its fibers include microfilaments, intermediate filaments and microtubules.",
    6,
  ],
  [
    "Centrosome",
    "Organizes microtubules near the nucleus and helps form the spindle.",
    "It typically contains two centrioles at right angles in animal cells.",
    6,
  ],
  [
    "Microvilli",
    "Increase the surface area available for absorption in the intestine.",
    "These short projections contain bundles of actin.",
    7,
  ],
  [
    "Motile cilia",
    "Beat in coordinated waves to move mucus along an airway.",
    "Many short projections move material along the cell surface.",
    7,
  ],
  [
    "Flagellum",
    "Propels a human sperm cell.",
    "A single long projection bends to move the cell.",
    7,
  ],
];
function shuffle(items) {
  const list = [...items];
  for (let j = list.length - 1; j > 0; j--) {
    const k = Math.floor(Math.random() * (j + 1));
    [list[j], list[k]] = [list[k], list[j]];
  }
  return list;
}
let deck, position, firstScore, attempted;
function startDeck(focus = false) {
  deck = shuffle(bank);
  position = 0;
  firstScore = 0;
  showCard(focus);
}
function showCard(focus) {
  const entry = deck[position];
  attempted = false;
  $("counter").textContent =
    "Function " + (position + 1) + " of " + deck.length;
  $("clue").textContent = entry[1];
  $("matchStatus").textContent = "";
  $("answers").replaceChildren();
  $("more").hidden = true;
  $("watchMatch").hidden = true;
  const other = shuffle(bank.filter((r) => r !== entry));
  const related = other.find((r) => r[3] === entry[3]) || other[0];
  for (const opt of shuffle([
    entry,
    related,
    other.find((r) => r !== related),
  ])) {
    const btn = document.createElement("button");
    btn.textContent = opt[0];
    btn.onclick = () => {
      if (!$("more").hidden) return;
      if (opt !== entry) {
        attempted = true;
        $("matchStatus").textContent = "Try again. " + opt[0] + " — " + opt[1];
        return;
      }
      if (!attempted) firstScore++;
      $("matchStatus").textContent =
        "Correct. " +
        entry[2] +
        (position === deck.length - 1
          ? " You matched all " +
            deck.length +
            " functions, with " +
            firstScore +
            " right on your first try."
          : "");
      $("watchMatch").hidden = false;
      $("more").hidden = false;
      $("more").textContent =
        position === deck.length - 1 ? "Play again" : "Next function";
      $("watchMatch").onclick = () =>
        jump(chapters[entry[3]].start + 0.46, true, true);
      [...$("answers").children].forEach((b) => {
        b.setAttribute("aria-disabled", "true");
        press(b, b === btn);
      });
    };
    $("answers").append(btn);
  }
  if (focus) $("clue").focus();
}
$("more").onclick = () => {
  if (++position === deck.length) startDeck(true);
  else showCard(true);
};
$("shuffle").onclick = () => startDeck(true);
startDeck();
