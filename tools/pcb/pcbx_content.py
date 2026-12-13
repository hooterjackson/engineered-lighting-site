"""What the PCB Explorer says about each board, and which files it says it about.

Every revision names its native source by its path inside the hardware
repository and its SHA-256; pcbx_build.py refuses a file that does not match.
Statements here were checked against those sources and the latest attributable
status records on 13 December 2026. Status wording follows the evidence:

  built      assembled boards exist and at least one has been powered
  fabricated boards were made and handled; no installed fixture is claimed
  ordered    boards were ordered; arrival, fitting or installation is not recorded
  delivered  bare boards arrived; nothing fitted or installed is claimed
  design     a design or quote-stage revision; nothing ordered or built
  archive    an earlier revision kept for history; never built

Supplier names, quote, order and account identifiers, correspondence, private
records and local paths never appear here. Status records that live in the
hardware repository's private or supplier folders are cited only as
"build record (not published)" with their month.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

import pcbx_kicad as K
import pcbx_pan as PAN

GENERATED = "2026-12-13"

COMMON_NOTES = [
    "Coordinates are native KiCad millimetres, x right and y down. The back view mirrors the whole drawing once about the board's centre line.",
    "Layer art, pads and hit targets are all drawn from the same native board file. Nothing on this page is a photograph or a measurement.",
]

STATUS = {
    "built": "Built · bring-up",
    "fabricated": "Fabricated · tried",
    "ordered": "Ordered",
    "delivered": "Delivered bare",
    "design": "Design · quote stage",
    "archive": "Archive",
}


@dataclass
class Context:
    board: K.Board
    rev: dict
    box: list


def H(ref):  # helper: a hardware-repository path as a public-safe reference
    return {"path": ref}


# --------------------------------------------------------------------------
# Revisions. `key` is internal; `board`/`id` form the public URL.

MAIN_LAYERS_ARCHIVE = {"F": ["Edge_Cuts", "B_Cu", "F_Cu", "F_Silkscreen", "Holes"],
                       "B": ["Edge_Cuts", "F_Cu", "B_Cu", "B_Silkscreen", "Holes"]}

REVISIONS = [
    # ---------------------------------------------------------------- controller
    {"key": "c12-v0.2", "d356": {"site": "assets/pcb/light-v0.1/fabrication/LIGHT-v0.2-cbb8d9fc-fabrication-reference.zip", "member": "engineered-lighting-rev-a.d356", "sha256": "c8c4290f366a4e9868dc48ad0edff23a6ee7b4e9ba2bbe9df925bec74ebcb2a9"}, "board": "c12", "id": "light-v0.2", "kind": "el-pcb",
     "label": "LIGHT v0.2 · grouped arm connectors and branding", "short": "LIGHT v0.2",
     "data_root": "assets/pcb/light-v0.1",
     "source": {"path": "hardware/branding-revision/main/engineered-lighting-rev-a.kicad_pcb",
                "site": "assets/pcb/light-v0.1/kicad/engineered-lighting-rev-a.kicad_pcb",
                "sha256": "cbb8d9fc060c7f2b3e6b27b096a5728e789e816102ddba393c69e91020144abb"},
     "status": {"code": "built", "detail": "Assembled boards arrived in October 2026. One has been powered on the bench and runs flashed firmware. LED, CAN, loaded, thermal and Zigbee acceptance are not done yet.",
                "evidence": ["Native board and 20 schematic sheets, 8 September 2026 (published with Doc 9)",
                             "Assembly, inspection and bench bring-up records, October 2026 (hardware repository; not published)"]},
     "changed": "The released board. It differs from the arm-connector candidate only in the back legend: the logo, the revision mark and the web address.",
     "notes": ["The native file is still called engineered-lighting-rev-a.kicad_pcb; the revision is LIGHT v0.2.",
               "The part explanations come from Doc 9 and were written in September 2026, before any board was built. Where they say nothing has been powered, that describes that date."],
     "sides": {"F": "Front: radio, logic and drivers", "B": "Back: power, connectors and legend"}},
    {"key": "c12-arm", "board": "c12", "id": "arm-connector-candidate", "kind": "native", "archive": True,
     "label": "LIGHT v0.2 candidate · grouped arm connectors", "short": "v0.2 arm-connector candidate",
     "source": {"path": "hardware/arm-connector-revision/main/engineered-lighting-rev-a.kicad_pcb",
                "sha256": "80195efd4e08157d8bc64d08c70a84c45f8aff5d4f8d6fb31fbb2f623022d958"},
     "status": {"code": "archive", "detail": "Quote package only, 8 September 2026. Replaced the same day by the branded release, which changed only the back legend.",
                "evidence": ["Revision review and quote package, 8 September 2026 (hardware repository; not published)"]},
     "changed": "J9 became one 6-contact JST GH spotlight connector, and J10 and J11 were removed.",
     "content": "archive_main", "only_layers": ["Edge.Cuts", "F.Cu", "B.Cu", "F.SilkS", "B.SilkS"],
     "default_layers": MAIN_LAYERS_ARCHIVE,
     "sides": {"F": "Front", "B": "Back"}},
    {"key": "c12-central", "board": "c12", "id": "central-led-candidate", "kind": "native", "archive": True,
     "label": "LIGHT v0.2 candidate · central LED connector", "short": "v0.2 central-LED candidate",
     "source": {"path": "hardware/central-led-revision/main/engineered-lighting-rev-a.kicad_pcb",
                "sha256": "9c42ff8df4a3ef58ac7f16b248242f106f784dc73b5744aa6eeb2591ec120096"},
     "status": {"code": "archive", "detail": "Sent for quotation on 8 September 2026, never ordered, and withdrawn when the grouped-connector revision replaced it.",
                "evidence": ["Multi-supplier quote request, 8 September 2026 (hardware repository; not published)"]},
     "changed": "Gathered the six radial LED zones onto one 30-contact connector, J2, the interface every later radial flex and wrap uses.",
     "content": "archive_main", "only_layers": ["Edge.Cuts", "F.Cu", "B.Cu", "F.SilkS", "B.SilkS"],
     "default_layers": MAIN_LAYERS_ARCHIVE,
     "sides": {"F": "Front", "B": "Back"}},
    {"key": "c12-v0.1", "board": "c12", "id": "light-v0.1", "kind": "native", "archive": True,
     "label": "LIGHT v0.1 · enclosure revision", "short": "LIGHT v0.1",
     "source": {"path": "deliverables/LIGHT-v0.1-review/hardware/rev-a/engineered-lighting-rev-a.kicad_pcb",
                "sha256": "c046202efa3896d59d12bf19f55ed48b3a6c77532aac199a3a1e9a993e449310"},
     "status": {"code": "archive", "detail": "Uploaded for a quotation on 7 September 2026, never paid for, and withdrawn on 8 September.",
                "evidence": ["LIGHT v0.1 review package, 6 September 2026 (hardware repository; not published)"]},
     "changed": "Added the J1 power-input terminal, four M3 mounting holes, a TMP112 temperature sensor, the J18 GPIO pads and the v0.1 legend.",
     "content": "archive_main", "only_layers": ["Edge.Cuts", "F.Cu", "B.Cu", "F.SilkS", "B.SilkS"],
     "default_layers": MAIN_LAYERS_ARCHIVE,
     "sides": {"F": "Front", "B": "Back"}},
    {"key": "c12-reva", "board": "c12", "id": "rev-a-draft", "kind": "native", "archive": True,
     "label": "Rev A · first draft", "short": "Rev A draft",
     "source": {"path": "hardware/rev-a/engineered-lighting-rev-a.kicad_pcb",
                "sha256": "cd5db500e59666bc8449f44f983f647db3b5b72e6f8e42a830815e13d450e775"},
     "status": {"code": "archive", "detail": "The first integrated layout, 6 September 2026. Never uploaded or quoted.",
                "evidence": ["Deliverables manifest, September 2026 (hardware repository; not published)"]},
     "changed": "The first time the hand-wired bench of Docs 4 and 8 became one board, on the same 76.2 mm round outline every later revision keeps.",
     "content": "archive_main", "only_layers": ["Edge.Cuts", "F.Cu", "B.Cu", "F.SilkS", "B.SilkS"],
     "default_layers": MAIN_LAYERS_ARCHIVE,
     "sides": {"F": "Front", "B": "Back"}},

    # ------------------------------------------------------------- downward light
    {"key": "z7-r1", "d356": {"path": "output/pentagon-lower-led-pcb-pcbway-20261110/fab/EL-Z7-PENTAGON-R1.d356", "sha256": "4e517125e2b5c9f7ba9b64b50b053822c953b3890963e7e2dad42b8471a8db9f"}, "board": "z7-pentagon", "id": "r1", "kind": "native",
     "label": "EL-Z7-PENTAGON-R1", "short": "R1",
     "source": {"path": "output/pentagon-lower-led-pcb-pcbway-20261110/source/EL-Z7-PENTAGON-R1.kicad_pcb",
                "sha256": "1e95455b88d3b06dc7cebcf7a312c08a546363f4893cd3640dd1f9be1c5ea80c"},
     "status": {"code": "delivered", "detail": "Bare boards were delivered by 1 December 2026: standard TG150 FR-4 with white solder mask on both faces, J1 pads bare. The J1 header is fitted separately; no fitting or installation is recorded yet.",
                "evidence": ["Release package and checklist, 10 November to 1 December 2026 (hardware repository)",
                             "Fabrication and material correspondence, November 2026 (not published)"]},
     "changed": "The first and only downward-light carrier. An earlier draft of the same day had no title block, mask or per-net bus widths and was never released.",
     "concept": "The first quotation described a transparent FR-4 board with clear mask. Renders of that concept show an appearance study, not the delivered white board.",
     "content": "pentagon",
     "material_layers": [{"layer": "Dwgs.User", "label": "Tape positions", "plain": "the 63 x 12 mm outline of each LED tape section, from the design's drawing layer", "side": "B"}],
     "default_layers": {"F": ["Edge_Cuts", "B_Cu", "F_Cu", "F_Silkscreen", "Holes"],
                        "B": ["Edge_Cuts", "F_Cu", "B_Cu", "B_Silkscreen", "Dwgs_User", "Holes"]},
     "notes": ["The delivered boards' thickness, copper weight and finish are those of the fabricator's standard white-mask FR-4; the design file says 1.6 mm."],
     "sides": {"F": "Connector face (up)", "B": "Tape face (down)"}},

    # ------------------------------------------------------------- flex circuits
    {"key": "upper-w65", "board": "upper-flex", "id": "w65-r1", "kind": "native",
     "label": "W65-R1 · wide-slot upper band", "short": "W65-R1",
     "source": {"path": "output/radial-flex-solder-revision-20261108/led-upper-wide-slot-anchor-mockup.kicad_pcb",
                "sha256": "d4bd0efcbf3225c4bc516916674af5af9ff790aebe1a3d35d7445d5a6d2c4983",
                "bundle": "output/pcbway-wide-slot-flex-handoff-20261108/"},
     "status": {"code": "fabricated", "detail": "Approved for fabrication in November 2026, five of each band. The made flexes were tried on the fixture and attaching the LED strips stayed difficult, which is what led to the populated radial wrap.",
                "evidence": ["Package verification for the wide-slot handoff, 8 November 2026 (hardware repository)",
                             "Fabrication approval, November 2026 (not published)",
                             "Owner's account of the fit trial, December 2026"]},
     "changed": "Replaces v0.3's solder lands with 96 open plated slots, 0.65 x 0.80 mm in 1.30 x 1.28 mm lands, each tied into the polyimide by small copper anchors on both faces under the coverlay. Routing, outline and tail are v0.3's. Two review steps came between, round 0.60 mm holes and then 0.60 x 0.80 mm slots; neither was released.",
     "content": "flexband", "material_layers": [{"layer": "Dwgs.User", "label": "Stiffener outline", "plain": "where the polyimide stiffener sits behind the tail contacts, from the design's drawing layer", "side": "F"}],
     "notes": ["The native file is named led-upper-wide-slot-anchor-mockup.kicad_pcb; it is the source of the quoted and released W65-R1 package."],
     "sides": {"F": "Front: strip ends and legend", "B": "Back: tail contacts"}},
    {"key": "upper-v0.3", "board": "upper-flex", "id": "v0.3", "kind": "native",
     "label": "Upper v0.3 · 30-contact insertion tail", "short": "v0.3",
     "source": {"path": "deliverables/FLEX-mixed-2026-09-08-review/led-upper-v0.3/led-upper-v0.3.kicad_pcb",
                "site": "assets/pcb/flex-v0.2/upper/kicad/led-upper-v0.3.kicad_pcb",
                "sha256": "0af25f8f72fb999db1bad16a8d59541a02c4eb95f838ada6dd6abadba8fe058d"},
     "status": {"code": "ordered", "detail": "Ordered with the first assembled main boards in October 2026. No fitting or installation is recorded. Doc 10's \"not built\" describes 8 September.",
                "evidence": ["Doc 10 native project and verification, 8 September 2026 (published)",
                             "Bring-up order notes, October 2026 (not published)"]},
     "changed": "Feeds all six zones from one 30-contact tail that plugs straight into the main board's J2, instead of v0.2's six wired input tabs.",
     "content": "flexband", "material_layers": [{"layer": "Dwgs.User", "label": "Stiffener outline", "plain": "where the polyimide stiffener sits behind the tail contacts, from the design's drawing layer", "side": "F"}],
     "sides": {"F": "Front: strip ends and legend", "B": "Back: tail contacts"}},
    {"key": "upper-v0.2", "board": "upper-flex", "id": "v0.2", "kind": "native", "archive": True,
     "label": "Upper v0.2 · six wired input tabs", "short": "v0.2",
     "source": {"path": "deliverables/FLEX-v0.2-review/led-upper-v0.2/led-upper-v0.2.kicad_pcb",
                "sha256": "a5acd2a0ca0a0134b26fcce2757d164a1250080bb73f65dd778f97ea8f821d2f"},
     "status": {"code": "archive", "detail": "Sent for quotation on 8 September 2026 and replaced by v0.3 the same week. Never ordered.",
                "evidence": ["Flex quote submission record, 8 September 2026 (not published)"]},
     "changed": "The first upper band: each zone took its feed from its own wired input tab, labelled for the main board connectors of that time.",
     "content": "flexband",
     "sides": {"F": "Front: strip ends and legend", "B": "Back"}},
    {"key": "lower-w65", "board": "lower-flex", "id": "w65-r1", "kind": "native",
     "label": "W65-R1 · wide-slot lower band", "short": "W65-R1",
     "source": {"path": "output/radial-flex-solder-revision-20261108/led-lower-wide-slot-anchor-mockup.kicad_pcb",
                "sha256": "84d55d8576175946d8b802c5bd98b033a711085b296c02cf78ed752da1009dcf",
                "bundle": "output/pcbway-wide-slot-flex-handoff-20261108/"},
     "status": {"code": "fabricated", "detail": "Made with the W65-R1 upper band in November 2026 and tried on the fixture. Strip attachment stayed difficult, which led to the populated wrap.",
                "evidence": ["Package verification for the wide-slot handoff, 8 November 2026 (hardware repository)",
                             "Owner's account of the fit trial, December 2026"]},
     "changed": "The same slot-and-anchor change as the upper band: 96 open plated slots replace v0.2's lands. The 48 bridges and the outline are unchanged.",
     "content": "flexband",
     "notes": ["The native file is named led-lower-wide-slot-anchor-mockup.kicad_pcb; it is the source of the quoted and released W65-R1 package."],
     "sides": {"F": "Front: strip ends", "B": "Back"}},
    {"key": "lower-v0.2", "board": "lower-flex", "id": "v0.2", "kind": "native",
     "label": "Lower v0.2 · strip-end bridges", "short": "v0.2",
     "source": {"path": "deliverables/FLEX-mixed-2026-09-08-review/led-lower-v0.2/led-lower-v0.2.kicad_pcb",
                "site": "assets/pcb/flex-v0.2/lower/kicad/led-lower-v0.2.kicad_pcb",
                "sha256": "21db9dba94c6b4fd992e7c361f79d360b84270ea8c3a89099156e5972f7d6379"},
     "status": {"code": "ordered", "detail": "Ordered with the first assembled main boards in October 2026. No fitting or installation is recorded. Doc 10's \"not built\" describes 8 September.",
                "evidence": ["Doc 10 native project and verification, 8 September 2026 (published)",
                             "Bring-up order notes, October 2026 (not published)"]},
     "changed": "Unchanged since its first quotation; the September package carried it byte for byte.",
     "content": "flexband",
     "sides": {"F": "Front: strip ends", "B": "Back"}},
    {"key": "gimbal-v0.2", "board": "gimbal-flex", "id": "v0.2", "kind": "native",
     "label": "Gimbal static v0.2 · arm ribbon", "short": "v0.2",
     "source": {"path": "deliverables/FLEX-mixed-2026-09-08-review/gimbal-static-v0.2/gimbal-static-v0.2.kicad_pcb",
                "site": "assets/pcb/flex-v0.2/gimbal/kicad/gimbal-static-v0.2.kicad_pcb",
                "sha256": "7136c5c343da3194c0ada81330edd99336b3078152bb8f1ce47f5da158f2287d"},
     "status": {"code": "ordered", "detail": "The revision that was ordered, with the first assembled main boards in October 2026: one copper layer on a 0.10 mm base with seven back stiffeners. No fitting or installation is recorded.",
                "evidence": ["Doc 10 native project and verification, 8 September 2026 (published)",
                             "Supplier file review, 16 September 2026, and bring-up order notes, October 2026 (not published)"]},
     "changed": "Marks each termination bank with the arm length it serves, from 25.4 to 152.4 mm, and keeps the input end labelled.",
     "content": "gimbal", "material_layers": [{"layer": "Dwgs.User", "label": "Cut lines and stiffeners", "plain": "the marked cut lines and stiffener outlines, from the design's drawing layer", "side": "F"}],
     "default_layers": {"F": ["Edge_Cuts", "F_Cu", "F_Silkscreen", "Dwgs_User"]},
     "notes": ["The ribbon has one physical copper layer. Its file declares an empty back copper layer; that is an editor artefact and is never ordered."],
     "sides": {"F": "Copper face"}},
    {"key": "gimbal-v0.1", "board": "gimbal-flex", "id": "v0.1", "kind": "native", "archive": True,
     "label": "Gimbal static v0.1 · editable draft", "short": "v0.1",
     "source": {"path": "hardware/flex-drafts/gimbal-static-v0.1/gimbal-static-v0.1.kicad_pcb",
                "sha256": "b777b9eb492a1968bc6caa11f8d45c4e4808b16b5edb01ee9a8412cb2e2a0ee0"},
     "status": {"code": "archive", "detail": "An editable design draft. Never released for fabrication or sent for quotation.",
                "evidence": ["Draft README, September 2026 (hardware repository)"]},
     "changed": "The same ten lanes and seven banks as v0.2, before the banks were labelled with their cut lengths.",
     "content": "gimbal", "material_layers": [{"layer": "Dwgs.User", "label": "Cut lines and stiffeners", "plain": "the marked cut lines and stiffener outlines, from the design's drawing layer", "side": "F"}],
     "default_layers": {"F": ["Edge_Cuts", "F_Cu", "F_Silkscreen", "Dwgs_User"]},
     "sides": {"F": "Copper face"}},

    *PAN.REVISIONS,

    # --------------------------------------------------------------- radial wrap
    {"key": "wrap-r2", "d356": {"path": "deliverables/radial-wrap-1728-r2/a15fcbbc8a2bfcfc/EL-RADIAL-WRAP-1728-R2-FAB-DFM-QUOTE-ONLY.zip", "member": "EL-RADIAL-WRAP-1728-R2.d356", "sha256": "e34856642d437b41065f37fb9c64f316a9d021019987099a91c878fdfd20b3af"}, "board": "radial-wrap", "id": "r2", "kind": "native",
     "label": "R2 · staggered columns, 1,728 emitters", "short": "R2",
     "source": {"path": "hardware/radial-wrap-1728-r2/radial-wrap-1728-r2.kicad_pcb",
                "sha256": "177e6ea48b8770a651eace0d91e73572cb473c14b58bafff078b3a2ad7f118d1",
                "bundle": "deliverables/radial-wrap-1728-r2/a15fcbbc8a2bfcfc/"},
     "status": {"code": "design", "detail": "Quote and design-for-manufacture review only. Nothing has been ordered or built, and no optical result has been measured. The frozen files list 1800, 2700 and 3500 K; the later procurement direction makes the third channel 3000 K, pending a corrected production BOM and qualification.",
                "evidence": ["Pinned quote bundle a15fcbbc8a2bfcfc: export receipt, DRC and independent CAM review (hardware repository)"]},
     "changed": "Moves alternate columns 1.39 mm up and down for a 2.775 mm stagger, and centres the emitter field on the body with equal 3.3 mm margins. Outline, tail, parts and strings are unchanged from R1.",
     "content": "wrap",
     "default_layers": {"F": ["Edge_Cuts", "F_Cu", "F_Silkscreen"], "B": ["Edge_Cuts", "B_Cu", "Holes"]},
     "notes": ["Colour temperatures below are those of the frozen R2 files (1800/2700/3500 K). The current target for the third channel is 3000 K; no board or BOM with that part exists yet.",
               "The 30-contact tail's polyimide stiffener is drawn in the fabrication package, not in this board file, so it is described rather than drawn."],
     "sides": {"F": "Emitter face (outward)", "B": "Inner face and tail contacts"}},
    {"key": "wrap-r1", "d356": {"path": "deliverables/radial-wrap-1728-r1/d71d9c8525c7e1a2/EL-RADIAL-WRAP-1728-R1-FAB-DFM-QUOTE-ONLY.zip", "member": "EL-RADIAL-WRAP-1728-R1.d356", "sha256": "2f6e6ef9aaa78d1052b88f2b21f7fb3129e8f49c413c897eece343dca474a3f0"}, "board": "radial-wrap", "id": "r1", "kind": "native",
     "label": "R1 · aligned columns, 1,728 emitters", "short": "R1",
     "source": {"path": "hardware/radial-wrap-2304-r1/radial-wrap-1728-r1.kicad_pcb",
                "sha256": "2e67f7c1870fdf5f076ca882f696650854b523d60bbfea32415707bfe052e8f5",
                "bundle": "deliverables/radial-wrap-1728-r1/d71d9c8525c7e1a2/"},
     "status": {"code": "design", "detail": "Quote and design-for-manufacture review only, superseded by R2. Nothing has been ordered or built.",
                "evidence": ["Pinned quote bundle d71d9c8525c7e1a2: export receipt, DRC and independent CAM review (hardware repository)"]},
     "changed": "The first populated wrap: every column aligned, the emitter field close to the lower edge. Its folder is named for an earlier 2,304-emitter idea; this file is the 1,728-emitter R1.",
     "content": "wrap",
     "default_layers": {"F": ["Edge_Cuts", "F_Cu", "F_Silkscreen"], "B": ["Edge_Cuts", "B_Cu", "Holes"]},
     "sides": {"F": "Emitter face (outward)", "B": "Inner face and tail contacts"}},
]


# --------------------------------------------------------------------------
# The catalog

FAMILIES = [
    {"id": "controller", "label": "Controller", "boards": [
        {"id": "c12", "label": "Main controller (C12)",
         "purpose": "The fixture's one integrated board: 24 V entry and protection, the ESP32-C6 radio, PWM drivers for seven tunable-white zones, three constant-current spotlight drivers and two CAN motor outputs.",
         "connects": [
             {"label": "J2 → radial LED flex or wrap tail", "to": ["radial-wrap", "upper-flex"]},
             {"label": "J8 → downward zone 7 carrier", "to": ["z7-pentagon"]},
             {"label": "J9 → spotlight; J12 and J13 → CAN motor ports", "to": []},
             {"label": "J9 and J13 → gimbal arm ribbon by wire", "to": ["gimbal-flex"]},
             {"label": "Proposed adapter from J9, J12 and J13 → fixed pan slip ring", "to": ["pan-stator"]}],
         "chapters": [{"label": "Doc 9 · Understand the PCB", "href": "../09-understand-the-pcb/"},
                      {"label": "Doc 9a · PCB build shopping list", "href": "../09a-pcb-build-bom/"},
                      {"label": "Hardware", "href": "../hardware/"}],
         "revisions": ["c12-v0.2", "c12-arm", "c12-central", "c12-v0.1", "c12-reva"]}]},
    {"id": "downward", "label": "Downward light", "boards": [
        {"id": "z7-pentagon", "label": "Zone 7 pentagon carrier",
         "purpose": "A 139 mm ring that carries five LED tape sections face-down under the fixture as one zone, fed from the main board's J8.",
         "connects": [{"label": "J1 → main board J8, straight-through 4-wire JST GH cable", "to": ["c12"]}],
         "chapters": [],
         "revisions": ["z7-r1"]}]},
    {"id": "flex", "label": "Flex interconnects", "boards": [
        {"id": "upper-flex", "label": "Upper radial flex",
         "purpose": "A passive polyimide band that wraps the cylinder above the LED strips and feeds all six radial zones, four rails each, from the main board. Strip ends solder straight onto it.",
         "connects": [{"label": "J100 tail → main board J2 (30 contacts)", "to": ["c12"]},
                      {"label": "Strip ends ↔ the lower band, through the strips' own rails", "to": ["lower-flex"]}],
         "chapters": [{"label": "Doc 10 · The flex circuits", "href": "../10-the-flex-circuits/"}],
         "revisions": ["upper-w65", "upper-v0.3", "upper-v0.2"]},
        {"id": "lower-flex", "label": "Lower radial flex",
         "purpose": "The band below the strips. It has no tail: it bridges pairs of strip ends so each zone's four rails form a ladder with the upper band.",
         "connects": [{"label": "Strip ends ↔ the upper band, through the strips' own rails", "to": ["upper-flex"]}],
         "chapters": [{"label": "Doc 10 · The flex circuits", "href": "../10-the-flex-circuits/"}],
         "revisions": ["lower-w65", "lower-v0.2"]},
        {"id": "gimbal-flex", "label": "Gimbal arm ribbon",
         "purpose": "A one-layer static ribbon that carries motor power, the CAN pair and three spotlight pairs along the gimbal arm. It never flexes in service; ordinary wires cross the moving joints.",
         "connects": [{"label": "Input bank J1 ← main board J9, J13 (spotlight, tilt motor) by wire", "to": ["c12"]}],
         "chapters": [{"label": "Doc 10 · The flex circuits", "href": "../10-the-flex-circuits/"}],
         "revisions": ["gimbal-v0.2", "gimbal-v0.1"]}]},
    PAN.FAMILY,
    {"id": "wrap", "label": "Radial LED wrap", "boards": [
        {"id": "radial-wrap", "label": "Six-zone radial LED wrap",
         "purpose": "A populated four-layer flex that wraps once around the 101.6 mm cylinder: 1,728 emitters in six zones, three white channels per zone, every string with its own ballast resistor. It plugs straight into the main board's J2.",
         "connects": [{"label": "J100 tail → main board J2 (30 contacts)", "to": ["c12"]}],
         "chapters": [],
         "revisions": ["wrap-r2", "wrap-r1"]}]},
]

# Cross-board links the inspector offers. ref on one board -> ref on another.
LINKS = [
    {"from": ["c12", "J8"], "to": ["z7-pentagon", "J1"], "label": "Cable to the pentagon carrier's J1"},
    {"from": ["z7-pentagon", "J1"], "to": ["c12", "J8"], "label": "Cable to the main board's J8"},
    {"from": ["radial-wrap", "J100"], "to": ["c12", "J2"], "label": "Plugs into the main board's J2"},
    {"from": ["c12", "J2"], "to": ["radial-wrap", "J100"], "label": "Takes the radial wrap's tail"},
    {"from": ["c12", "J2"], "to": ["upper-flex", "J100"], "label": "Takes the upper flex's tail"},
    {"from": ["upper-flex", "J100"], "to": ["c12", "J2"], "label": "Plugs into the main board's J2"},
    *PAN.link_specs(),
]


def by_key(key):
    for r in REVISIONS:
        if r["key"] == key:
            return r
    raise KeyError(key)


def manifest(built: dict) -> dict:
    fams = []
    for fam in FAMILIES:
        boards = []
        for b in fam["boards"]:
            revs = []
            for key in b["revisions"]:
                r = by_key(key)
                info = built.get(key, {})
                entry = {
                    "id": r["id"], "label": r["label"], "short": r.get("short", r["label"]),
                    "archive": bool(r.get("archive")),
                    "status": {"code": r["status"]["code"], "label": STATUS[r["status"]["code"]],
                               "detail": r["status"]["detail"], "evidence": r["status"]["evidence"]},
                    "changed": r.get("changed", ""),
                    "source": info.get("source", {k: r["source"][k] for k in ("path", "sha256")}),
                    "loader": "el-pcb" if r["kind"] == "el-pcb" else "pcbx",
                    "data": info.get("data"),
                    "features": info.get("features"), "layers": info.get("layers"),
                    "size_mm": info.get("size_mm"),
                    "sides": r["sides"],
                }
                if r["source"].get("bundle"):
                    entry["source"]["bundle"] = r["source"]["bundle"]
                if r.get("concept"):
                    entry["concept"] = r["concept"]
                if r.get("open"):
                    entry["open"] = r["open"]
                if r.get("connects"):
                    entry["connects"] = r["connects"]
                if info.get("crosscheck"):
                    entry["crosscheck"] = info["crosscheck"]
                if info.get("data_meta"):
                    entry["data_sha256"] = info["data_meta"]["sha256"]
                if info.get("preview"):
                    entry["preview"] = info["preview"]
                    entry["preview_sha256"] = info["preview_meta"]["sha256"]
                if r["kind"] == "el-pcb":
                    entry["teaching"] = info["data"] + "teaching.json"
                    entry["bom"] = info["data"] + "bom.json"
                    entry["preview"] = "../pcb/light-v0.1/assembly/assembly-top.svg"
                    entry["notes"] = r.get("notes", [])
                revs.append(entry)
            boards.append({"id": b["id"], "label": b["label"], "purpose": b["purpose"],
                           "connects": b.get("connects", []), "chapters": b.get("chapters", []),
                           "revisions": revs})
        fams.append({"id": fam["id"], "label": fam["label"], "boards": boards})
    return {"schema": "pcbx-manifest/1", "generated": GENERATED,
            "status_codes": STATUS, "families": fams, "links": LINKS}


# --------------------------------------------------------------------------
# Feature builders


def comp(fp_: K.Footprint, family: str, kind: str = "electrical", **extra):
    """A footprint as a feature. id defaults to ref and kind to the family's kind
    in the browser, so they are written only when they differ."""
    fp = fp_
    pads = [K.pad_record(pad) for pad in fp.pads]
    faces = [fp.side if pad.through else
             ("".join(face for face in ("F", "B") if K.pad_on(pad, face + ".Cu")) or fp.side)
             for pad in fp.pads]
    # A front-placed flex tail can put every contact on the back copper.
    # Mixed-face footprints, such as plated slots with surface anchors, keep their body face.
    side = faces[0] if faces and faces[0] in ("F", "B") and all(face == faces[0] for face in faces) else fp.side
    for pad, face in zip(pads, faces):
        if face != side:
            pad["side"] = face
    f = {"ref": fp.ref, "family": family, "side": side,
         "bbox": K.footprint_box(fp), "pads": pads}
    if kind != "electrical":
        f["kind"] = kind
    if any(p.through for p in fp.pads):
        f["through"] = True
    if fp.value and not extra.pop("family_value", False):
        f["value"] = fp.value
    f.update(extra)
    return f


def lid(layer):
    return K.LAYER_IDS.get(layer, layer.replace(".", "_"))


def net_shapes(board: K.Board, net: str, layers=None):
    """Track and via geometry of one net, as hit/highlight shapes."""
    shapes = []
    for tl, w, d, n, box, geom in board.tracks:
        if n != net or (layers and tl not in layers):
            continue
        if len(geom) == 2:
            pts = [geom[0], geom[1]]
        else:
            cx, cy, r, a0, a1 = K._arc_params(*geom)
            steps = max(2, int(abs(a1 - a0) / math.radians(8)))
            pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / steps), cy + r * math.sin(a0 + (a1 - a0) * i / steps)) for i in range(steps + 1)]
        shapes.append({"t": "line", "l": lid(tl), "w": round(w, 3), "pts": [[K.r4(x), K.r4(y)] for x, y in pts]})
    for at, size, drill, ly, n in board.vias:
        if n == net:
            shapes.append({"t": "circle", "l": "*", "c": [K.r4(at[0]), K.r4(at[1])], "r": round(size / 2, 3)})
    return merge_lines(shapes)


def merge_lines(shapes):
    """Join touching segments of one width and layer into polylines (smaller files)."""
    out, groups = [], {}
    for s in shapes:
        if s["t"] == "line":
            groups.setdefault((s["l"], s["w"]), []).append([tuple(p) for p in s["pts"]])
        else:
            out.append(s)
    lines = []
    for (layer, w), segs in groups.items():
        ends = {}
        for i, seg in enumerate(segs):
            ends.setdefault(seg[0], []).append(i)
            ends.setdefault(seg[-1], []).append(i)
        used = [False] * len(segs)
        for i in range(len(segs)):
            if used[i]:
                continue
            used[i] = True
            chain = list(segs[i])
            for _ in (0, 1):
                while True:
                    tail = chain[-1]
                    nxt = next((j for j in ends.get(tail, []) if not used[j]), None)
                    if nxt is None:
                        break
                    used[nxt] = True
                    seg = segs[nxt]
                    chain.extend(seg[1:] if seg[0] == tail else list(reversed(seg))[1:])
                chain.reverse()
            lines.append({"t": "line", "l": layer, "w": w, "pts": [list(p) for p in chain]})
    return lines + out


def shapes_box(shapes):
    box = None
    for s in shapes:
        if s["t"] in ("line", "poly"):
            b = K.bbox_of([tuple(p) for p in s["pts"]])
            pad = s.get("w", 0) / 2
            b = [b[0] - pad, b[1] - pad, b[2] + 2 * pad, b[3] + 2 * pad]
        elif s["t"] in ("circle", "ring"):
            r = s["r"] + s.get("w", 0) / 2
            b = [s["c"][0] - r, s["c"][1] - r, 2 * r, 2 * r]
        else:
            continue
        box = K.union_box(box, b)
    return [K.r4(v) for v in box] if box else None


def features_for(ctx: Context):
    fn = {"pentagon": pentagon, "wrap": wrap, "archive_main": archive_main,
          "flexband": flexband, "gimbal": gimbal, "pan-archive": pan_archive}[ctx.rev["content"]]
    return fn(ctx)


# --------------------------------------------------------------- archive main


def archive_main(ctx: Context):
    families = {
        "part": {"label": "Part on an archived revision", "kind": "electrical",
                 "what": "A component as placed in this revision's own board file.",
                 "here": "This revision was never built, so its parts are listed but not explained one by one. The current board, LIGHT v0.2, carries the full explanations; reference designators can differ between revisions."},
        "hole": {"label": "Mounting hole", "kind": "mechanical",
                 "what": "A drilled hole for a screw that holds the board.",
                 "here": "Fixes the board to the fixture. Part of this archived revision's own outline."},
    }
    feats = []
    for fp in sorted(ctx.board.footprints, key=lambda f: K_refkey(f.ref)):
        if not fp.pads:
            continue
        fam = "hole" if fp.ref.startswith("H") and all(p.kind == "np_thru_hole" or not p.net for p in fp.pads) else "part"
        feats.append(comp(fp, fam, families[fam]["kind"], title=f"{fp.ref} · {fp.value or fp.lib.split(':')[-1]}",
                          fp=fp.lib.split(":")[-1]))
    return families, feats, []


def K_refkey(ref):
    m = re.match(r"([A-Za-z]+)(\d+)", ref or "")
    return (m.group(1), int(m.group(2))) if m else (ref or "", 0)


# ---------------------------------------------------------------- pentagon

PENT_ROLE = {"ZONE7_24V": "the fused +24 V feed every strip shares",
             "ZONE7_W": "the warm-white return, switched on the main board",
             "ZONE7_N": "the neutral-white return, switched on the main board",
             "ZONE7_C": "the cool-white return, switched on the main board"}
PENT_SHORT = {"ZONE7_24V": "+24 V", "ZONE7_W": "warm (W)", "ZONE7_N": "neutral (N)", "ZONE7_C": "cool (C)"}


def pentagon(ctx: Context):
    b = ctx.board
    cx = cy = 100.0
    families = {
        "connector": {"label": "Zone 7 input connector", "kind": "electrical",
                      "what": "A 4-contact JST GH vertical header footprint, 1.25 mm pitch, with two mechanical tabs.",
                      "here": "The only way power reaches the carrier. A straight-through 4-wire cable runs contact 1 to 1 through 4 to 4 from the main board's J8: +24 V, then the warm, neutral and cool returns. The header itself is fitted after delivery; the boards arrived with these pads bare."},
        "lands": {"label": "Tape-end solder lands", "kind": "electrical",
                  "what": "Four 2.0 x 1.4 mm hand-solder lands on the downward face, labelled +24V, W, N and C.",
                  "here": "Where one LED tape section is wired in. The tape sits face-down beside these lands and four short jumpers from its end are soldered here. Every strip position gets the same four signals, so all five tapes run in parallel as one zone."},
        "bus": {"label": "Bus ring", "kind": "electrical",
                "what": "A circular copper track on the connector face, with seven vias to the tape face.",
                "here": "Shares one signal from J1 with the same-numbered land of all five strip positions. The four rings sit at radii of about 51 to 55 mm, inside the strip positions."},
        "hole": {"label": "Mounting hole", "kind": "mechanical",
                 "what": "A 2.5 mm unplated hole for an M2 screw.",
                 "here": ""},
        "opening": {"label": "Board edge", "kind": "mechanical",
                    "what": "The routed outline of the carrier.",
                    "here": ""},
        "tape": {"label": "LED tape section (drawing only)", "kind": "material",
                 "what": "The 63 x 12 mm footprint of one tape section, from the design's drawing layer. The tape is not part of the board.",
                 "here": "Shows where a tape section lies against the downward face. The fixture builder fits and wires the tape; the carrier only positions it and feeds it."},
    }
    feats = []
    fps = {fp.ref: fp for fp in b.footprints}
    # strip numbers in the design run LED1..LED5 anticlockwise from the top
    for ref in sorted(fps, key=K_refkey):
        fp = fps[ref]
        if ref == "J1":
            feats.append(comp(fp, "connector", title="J1 · zone 7 input",
                              facts=[["Contacts", "1 +24 V · 2 W · 3 N · 4 C"], ["Mates with", "JST GH 4-way cable to main board J8"],
                                     ["Header", "JST BM04B-GHS-TBT, fitted separately"]]))
        elif ref.startswith("LED"):
            n = ref[3:]
            feats.append(comp(fp, "lands", title=f"Strip {n} lands", facts=[["Lands", "1 +24V · 2 W · 3 N · 4 C"], ["Strip", f"position {n} of 5"]]))
        elif ref.startswith("H"):
            r = math.hypot(fp.xy[0] - cx, fp.xy[1] - cy)
            inner = r < 55
            here = ("One of four inner screw holes, 1.0 mm of board between its edge and the centre opening."
                    if inner else "One of four outer screw holes, 1.5 mm of board between its edge and the outside.")
            feats.append(comp(fp, "hole", "mechanical", title=f"{ref} · {'inner' if inner else 'outer'} M2 hole", here=here))
    for net in ("ZONE7_24V", "ZONE7_W", "ZONE7_N", "ZONE7_C"):
        shapes = net_shapes(b, net)
        feats.append({"id": "bus-" + net, "kind": "electrical", "family": "bus", "net": net,
                      "title": f"{PENT_SHORT[net]} bus ring", "side": "FB", "shapes": shapes, "bbox": shapes_box(shapes),
                      "here": f"Carries {PENT_ROLE[net]} from J1 to the matching land of all five strips."})
    # outline circles
    for g in K.outline_paths(b):
        if g.layer != "Edge.Cuts":
            continue
        r = g.box[2] / 2
        c = [K.r4(g.box[0] + r), K.r4(g.box[1] + r)]
        inner = r < 50
        feats.append({"id": "edge-inner" if inner else "edge-outer", "kind": "mechanical", "family": "opening",
                      "title": "Centre opening" if inner else "Outer edge", "side": "FB",
                      "shapes": [{"t": "ring", "l": "Edge_Cuts", "c": c, "r": round(r, 4), "w": 0.8}],
                      "bbox": [K.r4(c[0] - r), K.r4(c[1] - r), K.r4(2 * r), K.r4(2 * r)],
                      "here": (f"A {2 * r:.2f} mm opening at the centre. The carrier is a ring, not a plate: the five strips form the pentagon around it."
                               if inner else f"The outside of the carrier, {2 * r:.2f} mm across."),
                      "facts": [["Diameter", f"{2 * r:.2f} mm"]]})
    # tape envelopes: group the drawing-layer lines into five rectangles by nearest strip
    segs = [g for g in b.graphics if g.layer == "Dwgs.User"]
    lands = {ref: fps[ref].xy for ref in fps if ref.startswith("LED")}
    groups = {ref: [] for ref in lands}
    for g in segs:
        mx, my = g.box[0] + g.box[2] / 2, g.box[1] + g.box[3] / 2
        ref = min(lands, key=lambda r: math.hypot(lands[r][0] - mx, lands[r][1] - my))
        groups[ref].append(g)
    for ref in sorted(groups, key=K_refkey):
        pts = []
        for g in groups[ref]:
            m = re.findall(r"[-\d.]+", g.d)
            pts += [(float(m[0]), float(m[1])), (float(m[2]), float(m[3]))]
        hull = convex_hull(pts)
        n = ref[3:]
        feats.append({"id": f"tape-{n}", "kind": "material", "family": "tape", "side": "B",
                      "title": f"Strip {n} tape position", "shapes": [{"t": "poly", "l": "Dwgs_User", "pts": [[K.r4(x), K.r4(y)] for x, y in hull]}],
                      "bbox": [K.r4(v) for v in K.bbox_of(hull)], "related": [ref],
                      "facts": [["Tape", "63 x 12 mm section, facing down"]]})
    return families, feats, []


def convex_hull(points):
    pts = sorted(set((round(x, 4), round(y, 4)) for x, y in points))
    if len(pts) < 3:
        return pts
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


# ---------------------------------------------------------------- radial wrap

CCT = {"W": "1800 K", "N": "2700 K", "C": "3500 K"}
CHAN = {"W": "warm", "N": "neutral", "C": "cool"}
ZONE_ORDER = [4, 5, 6, 1, 2, 3]   # left to right on the flat board


def wrap(ctx: Context):
    b = ctx.board
    families = {
        "emitter_w": {"label": "Warm emitter, 1800 K", "kind": "electrical", "value": "BXCP-18H-11L-K11-3-A1-00-0-0", "title_t": "{ref} · warm emitter, zone {zone}",
                      "what": "A 1.1 mm chip-scale white LED (Bridgelux BXCP-18H-11L-K11-3-A1-00-0-0, 1800 K, 95 CRI in the frozen BOM).",
                      "here_t": "Zone {zone}, tile {tile}: emitter {pos} of 6 in warm string {string}. The string runs from the 24 V feed through its 787 Ω ballast and six emitters to the zone's switched warm return."},
        "emitter_n": {"label": "Neutral emitter, 2700 K", "kind": "electrical", "value": "YJ-APS-2835HC-G01-27", "title_t": "{ref} · neutral emitter, zone {zone}",
                      "what": "A 2835-size white LED (Yuji YJ-APS-2835HC-G01-27, 2700 K in the frozen BOM).",
                      "here_t": "Zone {zone}, tile {tile}: emitter {pos} of 2 in neutral string {string}, fed through a 3.30 kΩ ballast to the zone's switched neutral return."},
        "emitter_c": {"label": "Cool emitter, third channel", "kind": "electrical", "value": "YJ-APS-2835HC-G01-35", "title_t": "{ref} · cool emitter, zone {zone}",
                      "what": "A 2835-size white LED. The frozen BOM lists Yuji YJ-APS-2835HC-G01-35 (3500 K); the current target for this channel is 3000 K, not yet in any released BOM.",
                      "here_t": "Zone {zone}, tile {tile}: emitter {pos} of 2 in cool string {string}, fed through a 3.30 kΩ ballast to the zone's switched cool return."},
        "ballast_w": {"label": "Warm-string ballast, 787 Ω", "kind": "electrical", "value": "ERJ-P03F7870V", "title_t": "{ref} · 787 Ω ballast, zone {zone}",
                      "what": "A 0603 1 % resistor (Panasonic ERJ-P03F7870V) in series with one six-emitter warm string.",
                      "here_t": "Sets the current of warm string {string} in zone {zone}, tile {tile}. The design estimate is about 11 mA per warm string with all channels on. Every string has its own ballast, so one failed emitter darkens one short string, not the zone."},
        "ballast_nc": {"label": "Neutral or cool ballast, 3.30 kΩ", "kind": "electrical", "value": "ERJ-P03F3301V", "title_t": "{ref} · 3.30 kΩ ballast, zone {zone}",
                       "what": "A 0603 1 % resistor (Panasonic ERJ-P03F3301V) in series with one two-emitter string.",
                       "here_t": "Sets the current of {chan} string {string} in zone {zone}, tile {tile}: about 2.7 mA by the design estimate."},
        "tail": {"label": "30-contact tail", "kind": "electrical",
                 "what": "Thirty 0.55 x 3.5 mm gold contacts at 1.00 mm pitch on the inner face of a 31 mm tongue.",
                 "here": "Plugs straight into the main board's J2, a 30-contact bottom-contact FPC connector, with no harness. Contacts come in groups of five per zone, 24 V, 24 V, W, N, C, in zone order 4, 5, 6, 1, 2, 3. The tip must be 0.30 ± 0.05 mm thick; a polyimide stiffener on the fabrication drawing brings it there."},
        "rail": {"label": "Zone rail", "kind": "electrical",
                 "what": "One of the zone's four shared conductors.",
                 "here": ""},
        "body": {"label": "Wrap body", "kind": "material",
                 "what": "A four-layer flexible circuit, 319.2 x 75.4 mm, with a 30 mm tail.",
                 "here": "Wraps once around the 101.6 mm aluminium cylinder with the emitters facing out and is not flexed again in service. The tail leaves between zones 6 and 1 and the seam falls between zones 3 and 4. The board file sets 0.2 mm; the finished thickness is left to the fabricator's stack, apart from the tail tip."},
    }
    feats, sets = [], {}
    tiles = {}
    for fp in b.footprints:
        if fp.ref.startswith(("D", "R")):
            node = next((p.net for p in fp.pads if re.match(r"Z\d+T\d+_", p.net)), "")
            m = re.match(r"Z(\d+)T(\d+)_([WNC])(\d+)_(\d+)", node)
            if not m:
                continue
            zone, tile, ch, sn = int(m.group(1)), int(m.group(2)), m.group(3), m.group(4)
            sets.setdefault((zone, tile, ch, sn), []).append(fp)
    zone_box = {}
    for (zone, tile, ch, sn), members in sorted(sets.items()):
        sid = f"Z{zone}T{tile:02d}_{ch}{sn}"
        leds = [f for f in members if f.ref.startswith("D")]
        res = [f for f in members if f.ref.startswith("R")]
        # order the emitters along the string: anode side (node _0) first
        def node_index(f):
            idx = [int(re.search(r"_(\d+)$", p.net).group(1)) for p in f.pads if re.match(r"Z\d+T\d+_", p.net)]
            return min(idx) if idx else 99
        leds.sort(key=node_index)
        ballast = res[0].ref if res else ""
        for i, fp in enumerate(leds, 1):
            fam = {"W": "emitter_w", "N": "emitter_n", "C": "emitter_c"}[ch]
            feats.append(comp(fp, fam, set=sid, group=f"z{zone}", family_value=True,
                              v={"zone": zone, "tile": tile, "pos": i, "string": f"{ch}{sn}", "ballast": ballast}))
            zone_box[zone] = K.union_box(zone_box.get(zone), K.footprint_box(fp))
        for fp in res:
            fam = "ballast_w" if ch == "W" else "ballast_nc"
            feats.append(comp(fp, fam, set=sid, group=f"z{zone}", family_value=True,
                              v={"zone": zone, "tile": tile, "string": f"{ch}{sn}", "chan": CHAN[ch]}))
            zone_box[zone] = K.union_box(zone_box.get(zone), K.footprint_box(fp))
    j = next(f for f in b.footprints if f.ref == "J100")
    pinmap = []
    for z_i, zone in enumerate(ZONE_ORDER):
        base = z_i * 5 + 1
        pinmap.append([f"{base}–{base + 4}", f"zone {zone}: 24 V, 24 V, W, N, C"])
    feats.append(comp(j, "tail", title="J100 · 30-contact tail to main board J2", facts=pinmap))
    for zone in ZONE_ORDER:
        for rail, what in (("24V", "the fused 24 V feed every string in the zone starts from"),
                           ("W", "the warm (1800 K) return, switched on the main board"),
                           ("N", "the neutral (2700 K) return, switched on the main board"),
                           ("C", "the cool return (3500 K in the frozen files), switched on the main board")):
            net = f"ZONE{zone}_{rail}"
            shapes = net_shapes(b, net, layers={"F.Cu", "B.Cu", "In2.Cu"})
            feats.append({"id": "rail-" + net, "kind": "electrical", "family": "rail", "net": net, "group": f"z{zone}",
                          "title": f"Zone {zone} · {'24 V feed' if rail == '24V' else rail + ' return'}",
                          "side": "FB", "shapes": shapes, "bbox": shapes_box(shapes) or [K.r4(v) for v in zone_box[zone]],
                          "here": f"Carries {what}. Inside the board it is also a copper pour on the power layer, In1."})
    body = [g for g in K.outline_paths(b)]
    outline = K.bbox_of([(g.box[0], g.box[1]) for g in body] + [(g.box[0] + g.box[2], g.box[1] + g.box[3]) for g in body])
    feats.append({"id": "body", "kind": "material", "family": "body", "title": "Wrap body and bend", "side": "FB",
                  "shapes": [{"t": "poly", "l": "Edge_Cuts", "pts": [[K.r4(outline[0]), K.r4(outline[1] + 30)], [K.r4(outline[0] + outline[2]), K.r4(outline[1] + 30)],
                                                                   [K.r4(outline[0] + outline[2]), K.r4(outline[1] + outline[3])], [K.r4(outline[0]), K.r4(outline[1] + outline[3])]]}],
                  "bbox": [K.r4(v) for v in outline],
                  "facts": [["Wraps", "once around a 101.6 mm OD cylinder"], ["Circumference", "319.19 mm bare cylinder"],
                            ["Copper", "four layers: F, In1 (power), In2, B"]]})
    groups = [{"id": f"z{z}", "label": f"Zone {z}", "bbox": [K.r4(v) for v in zone_box[z]]} for z in ZONE_ORDER]
    groups.append({"id": "tail", "label": "Tail", "bbox": K.footprint_box(j)})
    return families, feats, groups


# ---------------------------------------------------------------- flex bands

RAILS = ["24 V", "W", "N", "C"]


def tail_feature(j):
    pinmap = []
    for z_i, zone in enumerate(ZONE_ORDER):
        base = z_i * 5 + 1
        pinmap.append([f"{base}–{base + 4}", f"zone {zone}: 24 V, 24 V, W, N, C"])
    return comp(j, "tail", title="J100 · 30-contact tail to main board J2", facts=pinmap)


def drawing_rects(board, layer="Dwgs.User"):
    """Closed rectangles drawn as four lines on a drawing layer."""
    segs = []
    for g in board.graphics:
        if g.layer == layer and g.d.count("L") == 1 and "A" not in g.d:
            m = re.findall(r"[-\d.]+", g.d)
            segs.append(((float(m[0]), float(m[1])), (float(m[2]), float(m[3]))))
    rects, used = [], set()
    for i, s in enumerate(segs):
        if i in used:
            continue
        pts = [s[0], s[1]]
        group = {i}
        changed = True
        while changed:
            changed = False
            for j, t in enumerate(segs):
                if j in group:
                    continue
                if any(abs(t[0][0] - p[0]) < 1e-3 and abs(t[0][1] - p[1]) < 1e-3 or abs(t[1][0] - p[0]) < 1e-3 and abs(t[1][1] - p[1]) < 1e-3 for p in pts):
                    group.add(j)
                    pts += [t[0], t[1]]
                    changed = True
        used |= group
        if len(group) == 4:
            rects.append(K.bbox_of(pts))
    return rects


def flexband(ctx: Context):
    b = ctx.board
    slots = any(p.drill and p.drill[0] != p.drill[1] for fp in b.footprints for p in fp.pads)
    families = {
        "strip_end": {"label": "Strip-end solder point", "kind": "electrical",
                      "what": ("Four open plated slots, 0.65 x 0.80 mm in 1.30 x 1.28 mm lands, one per rail: 24 V, W, N, C. "
                               "Each slot is tied into the polyimide by small copper anchors on both faces, under the coverlay."
                               if slots else
                               "Four 0.9 x 1.0 mm solder lands, one per rail: 24 V, W, N, C. The strip's own end pad overlaps a land by about 1 mm and is soldered to it."),
                      "here_t": "Where the end of zone {zone}'s strip {strip} is soldered. Each of its four rails is a separate copper island; the islands are joined only through the strip itself or through a bridge on this band."},
        "input": {"label": "Wired zone input", "kind": "electrical",
                  "what": "Four solder points where a zone's feed wires from the main board were attached.",
                  "here_t": "Zone {zone}'s input in this early revision. Later revisions replace the six wired inputs with one 30-contact tail."},
        "tail": {"label": "30-contact tail", "kind": "electrical",
                 "what": "Thirty 0.55 x 3.5 mm contacts at 1.00 mm pitch on the back of a 30 mm tongue.",
                 "here": "Plugs straight into the main board's J2, a 30-contact bottom-contact FPC connector. Contacts come in groups of five per zone, 24 V, 24 V, W, N, C, in zone order 4, 5, 6, 1, 2, 3. A polyimide stiffener behind them brings the tip to 0.30 ± 0.05 mm."},
        "stiffener": {"label": "Tail stiffener (drawing)", "kind": "material",
                      "what": "A 31 x 6 mm polyimide stiffener, bonded behind the tail contacts. It is not copper.",
                      "here": "Makes the tail thick and stiff enough to seat in J2: the finished insertion thickness is 0.30 ± 0.05 mm."},
        "body": {"label": "Polyimide band", "kind": "material",
                 "what": "A passive flexible circuit: copper on polyimide film, with coverlay over everything except the solder points and contacts.",
                 "here": "Wraps the cylinder outside the LED strips. Narrow polyimide webs join the fingers that reach each strip end, so the band stays one piece while every rail stays a separate island."},
    }
    feats, zone_box = [], {}
    for fp in sorted(b.footprints, key=lambda f: K_refkey(f.ref)):
        if fp.ref == "J100":
            feats.append(tail_feature(fp))
            continue
        m = re.match(r"Z(\d) S(\d) (TOP|BOTTOM)", fp.value or "")
        mi = re.match(r"Z(\d) INPUT", fp.value or "")
        pads = [p for p in fp.pads if p.drill or p.kind == "smd" and "F.Mask" in p.layers]
        if m:
            zone, strip = int(m.group(1)), int(m.group(2))
            f = comp(fp, "strip_end", group=f"z{zone}", v={"zone": zone, "strip": strip},
                     title=f"{fp.ref} · zone {zone}, strip {strip} end")
            isolated = sum(1 for p in fp.pads if p.net.startswith("unconnected"))
            if isolated:
                f["here"] = (f"Where the end of zone {zone}'s strip {strip} is soldered. Its pads are isolated islands on this band: "
                             "they are fed only through the strip's own rails from the other end.")
            feats.append(f)
            zone_box[zone] = K.union_box(zone_box.get(zone), K.footprint_box(fp))
        elif mi:
            zone = int(mi.group(1))
            feats.append(comp(fp, "input", group=f"z{zone}", v={"zone": zone}, title=f"{fp.ref} · zone {zone} input"))
            zone_box[zone] = K.union_box(zone_box.get(zone), K.footprint_box(fp))
    if any(fp.ref == "J100" for fp in b.footprints):
        for i, r in enumerate(drawing_rects(b)):
            pts = [[K.r4(r[0]), K.r4(r[1])], [K.r4(r[0] + r[2]), K.r4(r[1])], [K.r4(r[0] + r[2]), K.r4(r[1] + r[3])], [K.r4(r[0]), K.r4(r[1] + r[3])]]
            feats.append({"id": f"stiffener-{i + 1}", "kind": "material", "family": "stiffener", "side": "F",
                          "title": "Tail stiffener", "shapes": [{"t": "poly", "l": "Dwgs_User", "pts": pts}],
                          "bbox": [K.r4(v) for v in r], "related": ["J100"],
                          "facts": [["Size", f"{r[2]:.1f} x {r[3]:.1f} mm"]]})
    box = ctx.box
    band = [[K.r4(box[0]), K.r4(box[1] + box[3] - 8)], [K.r4(box[0] + box[2]), K.r4(box[1] + box[3] - 8)],
            [K.r4(box[0] + box[2]), K.r4(box[1] + box[3])], [K.r4(box[0]), K.r4(box[1] + box[3])]]
    feats.append({"id": "body", "kind": "material", "family": "body", "title": "Polyimide band", "side": "FB",
                  "shapes": [{"t": "poly", "l": "Edge_Cuts", "pts": band}], "bbox": [K.r4(v) for v in box],
                  "facts": [["Length", f"{box[2]:.1f} mm flat"], ["Copper", f"{len(b.copper)} layers"],
                            ["Separate nets", str(len([n for n in b.nets if not n.startswith('unconnected')]))]]})
    groups = [{"id": f"z{z}", "label": f"Zone {z}", "bbox": [K.r4(v) for v in zone_box[z]]} for z in ZONE_ORDER if z in zone_box]
    j = next((fp for fp in b.footprints if fp.ref == "J100"), None)
    if j:
        groups.append({"id": "tail", "label": "Tail", "bbox": K.footprint_box(j)})
    return families, feats, groups


# ---------------------------------------------------------------- arm ribbon

LANES = {"V24_MOTOR2": "motor +24 V", "GND": "motor and logic ground", "CAN_H": "CAN high", "CAN_L": "CAN low",
         "SPOT1_LED_PLUS": "spotlight LED 1 +", "SPOT1_LED_MINUS": "spotlight LED 1 −",
         "SPOT2_LED_PLUS": "spotlight LED 2 +", "SPOT2_LED_MINUS": "spotlight LED 2 −",
         "SPOT3_LED_PLUS": "spotlight LED 3 +", "SPOT3_LED_MINUS": "spotlight LED 3 −"}


def gimbal(ctx: Context):
    b = ctx.board
    families = {
        "bank": {"label": "Termination bank", "kind": "electrical",
                 "what": "Ten solder pads in a column, one per lane, 3 mm long.",
                 "here": ""},
        "lane": {"label": "Lane", "kind": "electrical",
                 "what": "One of ten parallel conductors running the length of the ribbon.",
                 "here": ""},
    }
    feats = []
    for fp in sorted(b.footprints, key=lambda f: K_refkey(f.ref)):
        v = fp.value or ""
        m = re.match(r"([\d.]+) mm CUT", v)
        if fp.ref == "J1" or "INPUT" in v:
            here = "The input end. Wires from the main board's motor, CAN and spotlight connectors are soldered here. Keep this end; the ribbon is cut at the other."
            title = "J1 · input bank"
        elif m:
            here = f"For an arm that needs {m.group(1)} mm of ribbon: cut at the marked line just past this bank and solder the arm-end wires here."
            title = f"{fp.ref} · {m.group(1)} mm termination"
        else:
            here = "A termination bank. In this draft the banks are not yet labelled with the arm length each one serves."
            title = f"{fp.ref} · termination bank"
        feats.append(comp(fp, "bank", title=title, here=here))
    for net in sorted({p.net for fp in b.footprints for p in fp.pads if p.net}, key=lambda n: list(LANES).index(n) if n in LANES else 99):
        shapes = net_shapes(b, net)
        if not shapes:
            continue
        widths = sorted({s["w"] for s in shapes if s["t"] == "line"})
        feats.append({"id": "lane-" + net, "kind": "electrical", "family": "lane", "net": net, "side": "F",
                      "title": f"Lane · {LANES.get(net, net)}", "shapes": shapes, "bbox": shapes_box(shapes),
                      "here": f"Carries {LANES.get(net, net)} ({net}) from the input bank to every termination bank.",
                      "facts": [["Width", ", ".join(f"{w:g} mm" for w in widths)]]})
    return families, feats, []


def pan_archive(ctx: Context):
    """Teach the archived six-circuit board from its own KiCad artwork."""
    families = {
        "track": {"label": "Sliding track", "kind": "electrical"},
        "termination": {"label": "Hand-wired termination", "kind": "electrical"},
        "post": {"label": "Mounting hole", "kind": "mechanical"},
    }
    features = []
    for footprint in ctx.board.footprints:
        ref = footprint.ref
        if ref == "W1":
            what, here = ("Six solder lands for the stator wiper roots.",
                          "One bank terminates six hand-wired spotlight circuits. The matching stator bank runs in parallel.")
        elif ref.startswith("H"):
            what, here = ("A non-plated mounting hole.", "It locates the termination board on the proposed fixed carrier.")
        else:
            what, here = (("Six rear solder lands for spotlight wiring." if ctx.rev["board"] == "pan-rotor" else
                           "Six plated holes for the incoming spotlight harness."),
                          "These lands terminate the six separate spotlight conductors at the moving output."
                          if ctx.rev["board"] == "pan-rotor" else
                          "These lands connect the fixed J9 harness to this termination board’s wiper roots.")
        family = "post" if ref.startswith("H") else "termination"
        features.append(comp(footprint, family, kind=families[family]["kind"], what=what, here=here,
                             title=f"{ref} · {footprint.value}"))
    if ctx.rev["board"] == "pan-rotor":
        circles = {}
        for layer, width, _path, net, _box, points in ctx.board.tracks:
            if layer == "F.Cu" and len(points) == 3:
                radius = math.dist(PAN.CENTER, points[0])
                circles[net] = (radius, width)
        for i, (net, (radius, width)) in enumerate(sorted(circles.items(), key=lambda item: item[1][0]), 1):
            features.append(PAN.ring_feature(f"T{i}", "track", "F", radius, width,
                                             title=f"T{i} · {net.replace('_', ' ')}",
                                             value=f"R{radius:.2f} mm × {width:.2f} mm",
                                             what="A continuous copper track in the archived six-circuit rotor.",
                                             here=f"It carries one spotlight conductor between C12 J9 and rear solder land {i}."))
    return families, features, []
