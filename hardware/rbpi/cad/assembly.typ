// Assembly overview of the rbpi case. The pictures come from rbpi_case/assembly.py.
#let pic(name, ..size) = image(sys.inputs.pictures + "/" + name + ".png", fit: "contain", ..size)
#let accent = rgb("#f07f2e")
#let ink = rgb("#23262b")
#let soft = rgb("#f3f4f6")

#set document(title: "rbpi case: assembly", date: none)
#set page(paper: "a3", flipped: true, margin: (x: 12mm, top: 11mm, bottom: 9mm))
#set text(font: ("Helvetica Neue", "Libertinus Serif"), size: 9.6pt, fill: ink)
#set par(leading: 0.5em)
#set list(indent: 0pt, body-indent: 5pt, spacing: 0.55em)

#let header(title, note) = {
  grid(
    columns: (auto, 1fr),
    align: (left + horizon, right + horizon),
    text(size: 21pt, weight: "bold")[#title], text(size: 10.5pt, fill: luma(90))[#note],
  )
  v(-6pt)
  line(length: 100%, stroke: 1.5pt + accent)
  v(-2pt)
}
#let sheet(title, note, body) = grid(
  rows: (auto, 1fr),
  row-gutter: 5pt,
  header(title, note),
  body,
)
#let card(body, ..more) = block(fill: soft, radius: 4pt, inset: 7pt, width: 100%, ..more, body)
#let step(n, title, body) = card(height: 100%, {
  grid(
    columns: (auto, 1fr),
    column-gutter: 6pt,
    align: horizon,
    circle(radius: 9.5pt, fill: accent, inset: 0pt)[#set align(center + horizon); #text(fill: white, weight: "bold", size: 12pt)[#n]],
    text(size: 12pt, weight: "bold")[#title],
  )
  align(center + horizon, box(height: 84mm, width: 100%, pic("step-" + str(n), height: 100%, width: 100%)))
  set text(size: 9.6pt)
  body
})
#let detail(name, title, body) = card(height: 100%, {
  text(size: 12pt, weight: "bold")[#title]
  align(center, box(height: 112mm, width: 100%, clip: true, pic(name, width: 100%, height: 100%)))
  body
})
#let click = text(fill: accent, weight: "bold")[click]

#sheet[rbpi case: assembly][Orange: the part you add. Tool: 5 mm nut driver. No screws in the fans, no glue.][#grid(
  columns: (1fr,) * 5,
  rows: (1fr, 1fr),
  gutter: 6pt,
  step(1, "Power board")[
    - Solder the 12 V pair to the ZY12PDN first.
    - USB-C into the opening. Press the back down: #click.
  ],
  step(2, "Legs")[
    - Push a nut into each hex pocket below.
    - Turn in the four 30 mm rods, 0.5 mm short of the bottom face.
    - Tighten the four top nuts.
  ],
  step(3, "NVMe board")[
    - Fit both NVMe sticks and heatsinks to the Seeed HAT.
    - Standoffs L0 on the legs, then the HAT.
  ],
  step(4, "Pi, cooler, 52Pi HAT")[
    - Standoffs L1, Pi, copper cooler, 52Pi HAT, standoffs L3.
    - The studs screw into the cooler corners.
    - Plug in the PCIe cables.
  ],
  step(5, "SATA board")[
    - Penta HAT on the 40-pin header, then standoffs L4.
    - Plug in its PCIe cable and the Molex plug.
  ],
  step(6, "Rods and drives")[
    - Turn the four 105 mm rods into L4.
    - Push the drives into the SATA sockets.
  ],
  step(7, "Fan module (on the bench)")[
    - Fans into the duct from the back. Pull each lead out through its hole.
    - Press the back frame on: four times #click.
  ],
  step(8, "Fan module in")[
    - Lead both fan cables over the 52Pi HAT.
    - Lower the module into the two back grooves.
    - Connect the harness to the Pi FAN header.
  ],
  step(9, "Walls")[
    - Side panel first. Press the 12 V pair into its two clips.
    - Then the clear side and the front. Ribs in the grooves hold them upright.
  ],
  step(10, "Lid")[
    - Turn one nut onto each rod until 4 mm of rod stands above it.
    - Lid on: the walls find their grooves.
    - Four nuts on top. Tighten by hand, then a quarter turn.
  ],
)]

#pagebreak()
#sheet[Before you start][Print the fit test first. It takes little plastic and shows if the snaps, nuts and grooves fit.][#grid(
  columns: (1fr, 1fr, 1fr),
  rows: (1.15fr, 1fr),
  gutter: 6pt,
  detail("detail-power", "Click 1: power board")[
    Cut across the base. Two springs snap over the board edges. To take the board out, push both springs outwards.
  ],
  detail("detail-snap", "Click 2: back frame")[
    Cut through one arm. The hook sits in a notch of the duct. A post presses each fan corner on its rubber pad. To open, pull the frame straight off.
  ],
  detail("detail-nut", "Captive nut")[
    Seen from below. The hex pocket holds the nut: you tighten from the top only.
  ],
  card(height: 100%)[
    #text(size: 12pt, weight: "bold")[Fit test] (`export/fit-test.3mf`)
    #grid(
      columns: (1.25fr, 1fr, 1fr),
      gutter: 6pt,
      align: center + horizon,
      ..("fitbase", "fitfanduct", "fitframe").map(n => box(height: 48mm, pic(n, width: 100%, height: 100%))),
    )
    - An M2.5 nut goes into the hex pocket by hand.
    - The ZY12PDN clicks in and does not rattle.
    - 3 mm acrylic stands upright in the front groove.
    - The frame corner clicks onto the duct corner and comes off by hand.

    Too tight or too loose: change `clr`, `nut_c`, `ps_h` or `sn_h` and export again.
  ],
  card(height: 100%)[
    #text(size: 12pt, weight: "bold")[Print] #h(4pt) PETG, 0.2 mm layers, 4 walls, no supports
    #v(2pt)
    #table(
      columns: (auto, 1fr, auto),
      stroke: (x, y) => if y > 0 { (top: 0.5pt + luma(190)) },
      inset: (x: 3pt, y: 4.5pt),
      [*Part*], [*Face down*], [*Infill*],
      [Fit test], [as in the file], [15 %],
      [Base], [top (stands up)], [15 %],
      [Lid], [top], [15 %],
      [Side panel], [outer face], [100 %],
      [Back frame], [outer face (arms up)], [100 %],
      [Fan duct], [front flange], [10 %],
    )
    *Laser*, 3 mm clear acrylic: `acrylic-panel.dxf`, `front-panel.dxf`.
  ],
  card(height: 100%)[
    #text(size: 12pt, weight: "bold")[Small parts]
    #v(2pt)
    #table(
      columns: (auto, 1fr),
      stroke: (x, y) => if y > 0 { (top: 0.5pt + luma(190)) },
      inset: (x: 3pt, y: 4pt),
      [4 ×], [M2.5 brass rod, 105 mm],
      [4 ×], [M2.5 brass rod, 30 mm],
      [16 ×], [M2.5 brass nut],
      [4 sets], [M2.5 brass standoffs L0, L1, L3, L4],
      [10 ×], [M3 heat-set insert: 4 stands, 4 lid, 2 rack],
    )
    #v(2pt)
    #block(stroke: (left: 2.5pt + accent), inset: (left: 7pt, y: 2pt))[
      *The fans are 5 V.* Never connect them to 12 V. \
      *One supply only:* USB-C in the base. Do not connect the Pi USB-C or the barrel jack at the same time. \
      Wiring, pinout and tests: `docs/CASE.md`.
    ]
  ],
)]
