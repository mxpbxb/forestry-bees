"""Writes the `assets/` and `data/` of the mod `forestry` (in `mod/`), and `mod/src/species.rs`,
`recipes.rs` and `worldgen.rs`: Forestry 1.7.10's bees, their hives, combs and products, the
Apiary, the Bee House and the Centrifuge, with Forestry's own textures (art/forestry/, LGPL-3.0)
and the species, alleles and mutations read out of Forestry's classes (art/data/bees.json, by
tools/extract.py).

usage: gen_content.py

What the bees do is in `mod/src/genetics.rs` and `mod/src/housing.rs`.
"""
import json
import shutil
import sys
from pathlib import Path

NS = "forestry"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "tools"))
import pngio  # noqa: E402

out = HERE / "mod"
for tree in ("assets", "data"):
    if (out / tree).exists():
        shutil.rmtree(out / tree)
oa, od = out / "assets" / NS, out / "data" / NS
ART = HERE / "art" / "forestry"
BEES = json.loads((HERE / "art" / "data" / "bees.json").read_text())
FORESTRY_LANG = {}
for line in (HERE / "art" / "data" / "en_US.lang").read_text(encoding="utf-8", errors="replace").splitlines():
    if "=" in line and not line.startswith("#"):
        k, _, v = line.partition("=")
        FORESTRY_LANG[k.strip()] = v.strip()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def tex(name):
    return f"{NS}:item/{name}"


lang = {}
items_tab = []
ITEM_TEX = oa / "textures" / "item"
BLOCK_TEX = oa / "textures" / "block"
ITEM_TEX.mkdir(parents=True, exist_ok=True)
BLOCK_TEX.mkdir(parents=True, exist_ok=True)


def copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)


def flat_item(item, name, texture, stack=64, rarity="common", components=None, template="minecraft:paper"):
    """An item drawn flat from its texture (item/<texture>.png)."""
    comp = {"minecraft:item_name": {"translate": f"item.{NS}.{item}"}}
    comp.update(components or {})
    write(od / "horizon" / "item" / f"{item}.json", {
        "template": template, "max_stack_size": stack, "rarity": rarity, "components": comp})
    write(oa / "items" / f"{item}.json", {"model": {"type": "minecraft:model", "model": f"{NS}:item/{item}"}})
    write(oa / "models" / "item" / f"{item}.json",
          {"parent": "minecraft:item/handheld" if item == "scoop" else "minecraft:item/generated",
           "textures": {"layer0": tex(texture)}})
    lang[f"item.{NS}.{item}"] = name
    items_tab.append(f"{NS}:{item}")


def two_tone(base_png, top_png, colours, dst):
    """Forestry's two render passes, flattened: `base_png` tinted the first colour, then
    `top_png` tinted the second over it (each multiplied, as the game tints items)."""
    _, _, a = pngio.read(base_png)
    rows = pngio.tint(a, colours[0])
    if top_png is not None:
        _, _, b = pngio.read(top_png)
        rows = pngio.over(rows, pngio.tint(b, colours[1]))
    pngio.write(dst, rows)


# ---- Species (from Forestry's BeeDefinition and BeeBranchDefinition) ----
SPEED = ["SLOWEST", "SLOWER", "SLOW", "NORMAL", "FAST", "FASTER", "FASTEST"]
LIFESPAN = ["SHORTEST", "SHORTER", "SHORT", "SHORTENED", "NORMAL", "ELONGATED", "LONG", "LONGER", "LONGEST"]
FERTILITY = ["LOW", "NORMAL", "HIGH", "MAXIMUM"]
TOLERANCE = ["NONE"] + [f"{d}_{n}" for d in ("BOTH", "UP", "DOWN") for n in range(1, 6)]
FLOWERS = ["VANILLA", "NETHER", "CACTI", "MUSHROOMS", "END", "JUNGLE", "SNOW", "WHEAT", "GOURD"]
# EnumAllele.Flowers: these four are dominant, the others recessive.
FLOWERS_DOMINANT = {"VANILLA", "SNOW", "WHEAT", "GOURD"}
FLOWERS_NAMES = {"VANILLA": "Flowers", "NETHER": "Nether", "CACTI": "Cacti", "MUSHROOMS": "Mushrooms",
                 "END": "End", "JUNGLE": "Jungle", "SNOW": "Flowers", "WHEAT": "Wheat", "GOURD": "Gourds"}
FLOWERING = ["SLOWEST", "SLOWER", "SLOW", "AVERAGE", "FAST", "FASTER", "FASTEST", "MAXIMUM"]
TERRITORY = ["AVERAGE", "LARGE", "LARGER", "LARGEST"]
EFFECTS = ["effectNone"]
for s in BEES["species"] + BEES["branches"]:
    e = s["alleles"].get("EFFECT")
    if e and e.split(".")[-1] not in EFFECTS:
        EFFECTS.append(e.split(".")[-1])
CHROMOSOMES = ["SPECIES", "SPEED", "LIFESPAN", "FERTILITY", "TEMPERATURE_TOLERANCE", "NOCTURNAL",
               "HUMIDITY_TOLERANCE", "TOLERANT_FLYER", "CAVE_DWELLING", "FLOWER_PROVIDER", "FLOWERING",
               "TERRITORY", "EFFECT"]
TABLES = {"SPEED": SPEED, "LIFESPAN": LIFESPAN, "FERTILITY": FERTILITY, "TEMPERATURE_TOLERANCE": TOLERANCE,
          "HUMIDITY_TOLERANCE": TOLERANCE, "FLOWER_PROVIDER": FLOWERS, "FLOWERING": FLOWERING,
          "TERRITORY": TERRITORY, "EFFECT": EFFECTS}
TEMPS = ["NONE", "ICY", "COLD", "NORMAL", "WARM", "HOT", "HELLISH"]
HUMS = ["ARID", "NORMAL", "DAMP"]

species = BEES["species"]
order = [s["enum"] for s in species]
branch_alleles = {b["enum"]: b["alleles"] for b in BEES["branches"]}


def allele_index(chromosome, value):
    if chromosome in ("NOCTURNAL", "TOLERANT_FLYER", "CAVE_DWELLING"):
        return int(bool(value))
    return TABLES[chromosome].index(str(value).split(".")[-1])


def template_of(s):
    alleles = dict(BEES["default"])
    alleles.update(branch_alleles.get(s["branch"], {}))
    alleles.update(s["alleles"])
    t = [order.index(s["enum"])]
    for c in CHROMOSOMES[1:]:
        t.append(allele_index(c, alleles[c]))
    return t


VANILLA_ITEMS = {"Items.field_151102_aT": "minecraft:sugar", "Items.field_151114_aO": "minecraft:glowstone_dust",
                 "Items.field_151110_aK": "minecraft:egg", "Items.field_151106_aX": "minecraft:cookie"}
SKULLS = {0: "minecraft:skeleton_skull", 2: "minecraft:zombie_head", 3: "minecraft:player_head",
          4: "minecraft:creeper_head"}


def product_id(desc):
    if "item" in desc:
        kind = desc["kind"].lower()
        return {"ItemHoneycomb": f"{NS}:{kind}_comb",
                "ItemPollenCluster": f"{NS}:pollen_cluster" if kind == "normal" else f"{NS}:{kind}_pollen_cluster",
                }[desc["item"]]
    if "stack" in desc:
        if desc["stack"] == "Items.field_151144_bL":
            return SKULLS[desc["meta"]]
        return VANILLA_ITEMS[desc["stack"]]
    recv = desc["recv"].split(".")[-1]
    return {"royalJelly": f"{NS}:royal_jelly", "ash": f"{NS}:ash", "craftingMaterial": f"{NS}:ice_shard",
            "peat": f"{NS}:peat"}[recv]


def name_of(s):
    return FORESTRY_LANG.get(f"for.bees.species.{s['enum'].lower()}", s["enum"].title())


# Mutations: Forestry registers most on the result species; COMMON, CULTIVATED, SINISTER and
# FIENDISH come from loops (BeeDefinition$3, $4, $14, $15), written out here as they register.
HIVE_BEES = ["FOREST", "MEADOWS", "MODEST", "TROPICAL", "WINTRY", "MARSHY"]
mutations = []
for i, a in enumerate(HIVE_BEES):
    for b in HIVE_BEES[i + 1:]:
        mutations.append((a, b, "COMMON", 15, ["None"]))
for a in HIVE_BEES:
    mutations.append((a, "COMMON", "CULTIVATED", 12, ["None"]))
for a in ("MODEST", "TROPICAL"):
    mutations.append(("CULTIVATED", a, "SINISTER", 60, ["Biome", "nether"]))
for a in ("CULTIVATED", "MODEST", "TROPICAL"):
    mutations.append(("SINISTER", a, "FIENDISH", 40, ["Biome", "nether"]))
for s in species:
    for m in s["mutations"]:
        restrict = ["None"]
        kinds = {r[0]: r[1:] for r in m["restrict"]}
        if "restrictBiomeType" in kinds:
            restrict = ["Biome", kinds["restrictBiomeType"][0].split(".")[-1].strip("']").lower()]
        elif "restrictDateRange" in kinds:
            restrict = ["Date"] + [int(x) for x in kinds["restrictDateRange"]]
        elif "restrictTemperature" in kinds:
            t = [x.split(".")[-1] for x in kinds["restrictTemperature"]]
            lo, hi = TEMPS.index(t[0]), TEMPS.index(t[-1])
            hum = kinds.get("restrictHumidity")
            restrict = ["Climate", lo, hi, HUMS.index(hum[0].split(".")[-1]) if hum else -1]
        mutations.append((m["a"], m["b"], s["enum"], m["chance"], restrict))


def rust_restrict(r):
    if r[0] == "None":
        return "Restrict::None"
    if r[0] == "Biome":
        return f'Restrict::Biome("{r[1]}")'
    if r[0] == "Date":
        return f"Restrict::Date({r[1]}, {r[2]}, {r[3]}, {r[4]})"
    return f"Restrict::Climate({r[1]}, {r[2]}, {r[3]})"


def products_rs(lst):
    return "&[" + ", ".join(f'("{product_id(d)}", {float(c)!r})' for d, c in lst) + "]"


def table(name, kind, names, values, dominant, title=str.title):
    rows = ", ".join(f'("{title(n)}", {values(n)}, {str(dominant(n)).lower()})' for n in names)
    return f"pub const {name}: [(&str, {kind}, bool); {len(names)}] = [{rows}];"


A = BEES["alleles"]
rs = ["//! Forestry 1.7.10's bee species, alleles and mutations, written by gen_content.py from",
      "//! art/data/bees.json (read out of Forestry's BeeDefinition, BeeBranchDefinition and",
      "//! EnumAllele classes). Forestry is LGPL-3.0, (c) SirSengir and contributors.", "",
      "use crate::genetics::{Mutation, Restrict, Species};", "",
      "/// Each allele table: its name, value and whether it is dominant.",
      table("SPEED", "f32", SPEED, lambda n: repr(float(A["Speed"][n][0])), lambda n: len(A["Speed"][n]) > 1),
      table("LIFESPAN", "u32", LIFESPAN, lambda n: A["Lifespan"][n][0], lambda n: len(A["Lifespan"][n]) > 1),
      table("FERTILITY", "u32", FERTILITY, lambda n: A["Fertility"][n][0], lambda n: len(A["Fertility"][n]) > 1),
      table("FLOWERING", "u32", FLOWERING, lambda n: A["Flowering"][n][0], lambda n: len(A["Flowering"][n]) > 1),
      table("TERRITORY", "[i32; 3]", TERRITORY, lambda n: "[" + ", ".join(str(v) for v in A["Territory"][n][:3]) + "]",
            lambda n: len(A["Territory"][n]) > 3),
      table("TOLERANCE", "u8", TOLERANCE, lambda n: 0 if n == "NONE" else int(n[-1]),
            lambda n: len(A["Tolerance"][n]) > 0, title=lambda n: n.replace("_", " ").title()),
      table("FLOWERS", "u8", FLOWERS, lambda n: FLOWERS.index(n), lambda n: n in FLOWERS_DOMINANT,
            title=lambda n: FLOWERS_NAMES[n]),
      f"pub const EFFECTS: [&str; {len(EFFECTS)}] = [" + ", ".join(f'"{e}"' for e in EFFECTS) + "];",
      "",
      f"pub const SPECIES: [Species; {len(species)}] = ["]
for s in species:
    jub = "hermit" in str(s.get("jubilance", "")).lower()
    rs.append(
        f'    Species {{ uid: "{s["enum"].lower()}", name: "{name_of(s)}", binomial: "{s["binomial"]}", '
        f'branch: "{s["branch"].title()}", dominant: {str(s["dominant"]).lower()}, '
        f'primary: 0x{s["primary"]:06X}, secondary: 0x{s["secondary"]:06X}, '
        f'template: {template_of(s)}, products: {products_rs(s["products"])}, '
        f'specialties: {products_rs(s["specialties"])}, '
        f'temperature: {TEMPS.index(s.get("temperature", "x.NORMAL").split(".")[-1])}, '
        f'humidity: {HUMS.index(s.get("humidity", "x.NORMAL").split(".")[-1])}, '
        f'hermit: {str(jub).lower()}, secret: {str(bool(s.get("issecret"))).lower()} }},')
rs.append("];")
rs.append("")
rs.append(f"pub const MUTATIONS: [Mutation; {len(mutations)}] = [")
for a, b, r, c, restrict in mutations:
    rs.append(f"    Mutation {{ a: {order.index(a)}, b: {order.index(b)}, result: {order.index(r)}, chance: {c}, "
              f"restrict: {rust_restrict(restrict)} }},")
rs.append("];")
(out / "src" / "species.rs").write_text("\n".join(rs) + "\n", encoding="utf-8")

# ---- Bees: drone, princess and queen, one icon per species and kind, Forestry's three passes
# (outline in the species' first colour, body in its second, the stripes as drawn) ----
BEE_ART = ART / "items" / "bees" / "default"
_, _, body1 = pngio.read(BEE_ART / "body1.png")
KINDS = [("drone", "Drone", 64), ("princess", "Princess", 1), ("queen", "Queen", 1)]
for kind, kind_name, stack in KINDS:
    _, _, outline = pngio.read(BEE_ART / f"{kind}.outline.png")
    _, _, body2 = pngio.read(BEE_ART / f"{kind}.body2.png")
    meta = json.loads((BEE_ART / f"{kind}.outline.png.mcmeta").read_text())
    anim = {"animation": {k: v for k, v in meta["animation"].items() if k not in ("width", "height")}}
    cases = []
    for s in species:
        uid = s["enum"].lower()
        frames = len(outline) // 16
        rows = pngio.tint(outline, s["primary"])
        b1 = pngio.tint(body1, s["secondary"]) * frames
        rows = pngio.over(rows, b1)
        rows = pngio.over(rows, body2)
        dst = ITEM_TEX / "bee" / f"{uid}_{kind}.png"
        dst.parent.mkdir(parents=True, exist_ok=True)
        pngio.write(dst, rows)
        write(Path(str(dst) + ".mcmeta"), anim)
        write(oa / "models" / "item" / "bee" / f"{uid}_{kind}.json",
              {"parent": "minecraft:item/generated", "textures": {"layer0": tex(f"bee/{uid}_{kind}")}})
        cases.append({"when": uid, "model": {"type": "minecraft:model", "model": f"{NS}:item/bee/{uid}_{kind}"}})
    item = f"bee_{kind}"
    write(od / "horizon" / "item" / f"{item}.json", {
        "template": "minecraft:paper", "max_stack_size": stack, "rarity": "common",
        "components": {"minecraft:item_name": {"translate": f"item.{NS}.{item}"}}})
    write(oa / "items" / f"{item}.json", {"model": {
        "type": "minecraft:select", "property": "minecraft:custom_model_data", "index": 0, "cases": cases,
        "fallback": {"type": "minecraft:model", "model": f"{NS}:item/bee/forest_{kind}"}}})
    lang[f"item.{NS}.{item}"] = kind_name
    items_tab.append(f"{NS}:{item}")

# ---- Combs, drops, pollen and propolis: Forestry's two-pass icons in each kind's colours ----
COMBS = BEES["items"]["EnumHoneyComb"]
for kind, cols in COMBS.items():
    item = f"{kind.lower()}_comb"
    two_tone(ART / "items" / "beeCombs.0.png", ART / "items" / "beeCombs.1.png", cols[:2], ITEM_TEX / f"{item}.png")
    flat_item(item, FORESTRY_LANG.get(f"item.for.beeCombs.{kind.lower()}.name", kind.title() + " Comb"), item)
two_tone(ART / "items" / "honeyDrop.0.png", ART / "items" / "honeyDrop.1.png",
         BEES["items"]["EnumHoneyDrop"]["HONEY"][:2], ITEM_TEX / "honey_drop.png")
flat_item("honey_drop", "Honey Drop", "honey_drop")
for kind, cols in BEES["items"]["EnumPollenCluster"].items():
    item = "pollen_cluster" if kind == "NORMAL" else f"{kind.lower()}_pollen_cluster"
    two_tone(ART / "items" / "pollen.0.png", ART / "items" / "pollen.1.png", cols[:2], ITEM_TEX / f"{item}.png")
    flat_item(item, FORESTRY_LANG.get(f"item.for.pollen.{kind.lower()}.name", "Pollen Cluster"), item)
for kind, cols in BEES["items"]["EnumPropolis"].items():
    item = "propolis" if kind == "NORMAL" else f"{kind.lower()}_propolis"
    two_tone(ART / "items" / "propolis.0.png", None, [cols[0]], ITEM_TEX / f"{item}.png")
    flat_item(item, FORESTRY_LANG.get(f"item.for.propolis.{kind.lower()}.name", "Propolis"), item)


def food(nutrition, saturation, seconds=1.6, effects=None, always=False):
    return {"minecraft:food": {"nutrition": nutrition, "saturation": saturation, "can_always_eat": always},
            "minecraft:consumable": {"consume_seconds": seconds, "animation": "eat",
                                     "sound": "minecraft:entity.generic.eat", "on_consume_effects": effects or []}}


# ---- Other items, Forestry's textures as they are ----
PLAIN = [
    # id, name, texture file, stack, components
    ("honeydew", "Honeydew", "honeydew", 64, None),
    ("royal_jelly", "Royal Jelly", "royalJelly", 64, None),
    ("beeswax", "Beeswax", "beeswax", 64, None),
    ("refractory_wax", "Refractory Wax", "refractoryWax", 64, None),
    ("ice_shard", "Ice Shard", "iceShard", 64, None),
    ("wax_capsule", "Wax Capsule", "waxCapsule", 64, None),
    ("phosphor", "Phosphor", "phosphor", 64, None),
    ("silk_wisp", "Silk Wisp", "silkWisp", 64, None),
    ("peat", "Peat", "peat", 64, None),
    ("ash", "Ash", "ash", 64, None),
    ("impregnated_casing", "Impregnated Casing", "impregnatedCasing", 64, None),
    ("beealyzer", "Beealyzer", "beealyzer", 1, None),
    ("frame_untreated", "Untreated Frame", "frameUntreated", 1, {"minecraft:max_damage": 80}),
    ("scoop", "Scoop", "scoop", 1, {
        "minecraft:max_damage": 10,
        "minecraft:tool": {"rules": [{"blocks": f"#{NS}:hives", "speed": 8.0, "correct_for_drops": True}],
                           "damage_per_block": 1, "can_destroy_blocks_in_creative": False}}),
    # Forestry's foods (PluginApiculture): the honey pot heals 2, the honeyed slice and ambrosia 8,
    # and ambrosia gives regeneration.
    ("honey_pot", "Honey Pot", "honeyPot", 64, food(2, 0.8)),
    ("honeyed_slice", "Honeyed Slice", "honeyedSlice", 64, food(8, 9.6)),
    ("ambrosia", "Ambrosia", "ambrosia", 64, food(8, 9.6, effects=[{"type": "minecraft:apply_effects", "effects": [
        {"id": "minecraft:regeneration", "duration": 40, "amplifier": 0}], "probability": 1.0}], always=True)),
]
for item, name, src, stack, comp in PLAIN:
    copy(ART / "items" / f"{src}.png", ITEM_TEX / f"{item}.png")
    flat_item(item, name, item, stack, "rare" if item == "ambrosia" else "common", comp)

# ---- Hives: Forestry's beehive textures, a column of side and top ----
HIVES = [
    # id, Forestry's texture number, name
    ("forest_hive", 1, "Forest Hive"),
    ("meadows_hive", 2, "Meadows Hive"),
    ("modest_hive", 3, "Modest Hive"),
    ("tropical_hive", 4, "Tropical Hive"),
    ("ender_hive", 5, "Ender Hive"),
    ("wintry_hive", 6, "Wintry Hive"),
    ("marshy_hive", 7, "Marshy Hive"),
]
blocks_tab = []
for hive, n, name in HIVES:
    copy(ART / "blocks" / "beehives" / f"beehive.{n}.side.png", BLOCK_TEX / f"{hive}_side.png")
    copy(ART / "blocks" / "beehives" / f"beehive.{n}.top.png", BLOCK_TEX / f"{hive}_top.png")
    # BlockBeehives: hardness 1, light 0.8 (12 of 15).
    write(od / "horizon" / "block" / f"{hive}.json", {
        "template": "minecraft:oak_planks",
        "properties": {"hardness": 1.0, "explosion_resistance": 1.0, "sounds": "minecraft:oak_planks", "light": 12},
        "item": True,
    })
    write(oa / "models" / "block" / f"{hive}.json", {"parent": "minecraft:block/cube_column", "textures": {
        "end": f"{NS}:block/{hive}_top", "side": f"{NS}:block/{hive}_side"}})
    write(oa / "items" / f"{hive}.json", {"model": {"type": "minecraft:model", "model": f"{NS}:block/{hive}"}})
    write(oa / "blockstates" / f"{hive}.json", {"variants": {"": {"model": f"{NS}:block/{hive}"}}})
    # Its bees and comb are rolled by the code (`mod/src/hives.rs`) into this table's drops,
    # which has none of its own.
    write(od / "loot_table" / "blocks" / f"{hive}.json", {"type": "minecraft:block", "pools": []})
    lang[f"block.{NS}.{hive}"] = lang[f"item.{NS}.{hive}"] = name
    blocks_tab.append(f"{NS}:{hive}")
write(od / "tags" / "block" / "hives.json", {"replace": False, "values": [f"{NS}:{h[0]}" for h in HIVES]})
write(od / "tags" / "item" / "combs.json", {"replace": False, "values": [f"{NS}:{k.lower()}_comb" for k in COMBS]})
write(od / "tags" / "item" / "bees.json", {"replace": False, "values": [f"{NS}:bee_{k[0]}" for k in KINDS]})

# ---- The Apiary and the Bee House: Forestry's faces (0 bottom, 1 top, 2 front and back, 4 the
# sides) ----
HOUSES = [("apiary", "Apiary", "apiary", 12), ("bee_house", "Bee House", "beehouse", 9)]
for block, name, src, slots in HOUSES:
    for face in (0, 1, 2, 4):
        copy(ART / "blocks" / f"{src}.{face}.png", BLOCK_TEX / f"{block}_{face}.png")
    write(od / "horizon" / "block" / f"{block}.json", {
        "template": "minecraft:iron_block",
        "properties": {"hardness": 1.5, "explosion_resistance": 3.0, "sounds": "minecraft:oak_planks"},
        "item": True,
    })
    t = lambda f: f"{NS}:block/{block}_{f}"  # noqa: E731
    write(oa / "models" / "block" / f"{block}.json", {"parent": "minecraft:block/cube", "textures": {
        "down": t(0), "up": t(1), "north": t(2), "south": t(2), "east": t(4), "west": t(4), "particle": t(2)}})
    write(oa / "items" / f"{block}.json", {"model": {"type": "minecraft:model", "model": f"{NS}:block/{block}"}})
    write(oa / "blockstates" / f"{block}.json", {"variants": {"": {"model": f"{NS}:block/{block}"}}})
    write(od / "loot_table" / "blocks" / f"{block}.json", {"type": "minecraft:block", "pools": [{
        "rolls": 1, "conditions": [{"condition": "minecraft:survives_explosion"}],
        "entries": [{"type": "minecraft:item", "name": f"{NS}:{block}"}]}]})
    write(od / "horizon" / "menu" / f"{block}.json", {"slots": slots, "data_slots": 5})
    lang[f"block.{NS}.{block}"] = lang[f"item.{NS}.{block}"] = lang[f"container.{NS}.{block}"] = name
    blocks_tab.append(f"{NS}:{block}")

# ---- The Centrifuge: Forestry's machine model (two plates and two tanks), its 1.7.10 textures,
# facing the player as a stonecutter does ----
_, _, base = pngio.read(ART / "blocks" / "centrifuge_base.png")
# The base's open middle was drawn by Forestry's renderer; here it is dark wood, so it is solid.
base = [[p if p[3] else [0x3B, 0x2A, 0x17, 255] for p in row] for row in base]
pngio.write(BLOCK_TEX / "centrifuge_base.png", base)
copy(ART / "blocks" / "centrifuge_tank_resource_empty.png", BLOCK_TEX / "centrifuge_tank_resource.png")
copy(ART / "blocks" / "centrifuge_tank_product_empty.png", BLOCK_TEX / "centrifuge_tank_product.png")


def box_faces(uv, texture):
    return {f: {"uv": uv[f], "texture": texture} for f in uv}


PLATE_UV = {"up": [4, 0, 8, 8], "down": [8, 0, 12, 8], "east": [0, 8, 4, 10], "north": [4, 8, 8, 10],
            "west": [8, 8, 12, 10], "south": [12, 8, 16, 10]}
TANK_UV = {"up": [1.5, 0, 4.5, 3], "down": [4.5, 0, 7.5, 3], "east": [0, 3, 1.5, 11], "north": [1.5, 3, 4.5, 11],
           "west": [4.5, 3, 6, 11], "south": [6, 3, 9, 11]}
write(oa / "models" / "block" / "centrifuge.json", {
    "parent": "minecraft:block/block",
    "textures": {"base": f"{NS}:block/centrifuge_base", "resource": f"{NS}:block/centrifuge_tank_resource",
                 "product": f"{NS}:block/centrifuge_tank_product", "particle": f"{NS}:block/centrifuge_base"},
    "elements": [
        {"from": [0, 0, 0], "to": [16, 4, 16], "faces": box_faces(PLATE_UV, "#base")},
        {"from": [0, 12, 0], "to": [16, 16, 16], "faces": box_faces(PLATE_UV, "#base")},
        {"from": [2, 4, 2], "to": [14, 12, 8], "faces": box_faces(TANK_UV, "#resource")},
        {"from": [2, 4, 8], "to": [14, 12, 14], "faces": box_faces(TANK_UV, "#product")},
    ]})
write(od / "horizon" / "block" / "centrifuge.json", {
    "template": "minecraft:stonecutter",
    "properties": {"hardness": 1.5, "explosion_resistance": 3.0, "sounds": "minecraft:iron_block"},
    "item": True,
    "shapes": {"default": [[0.0, 0.0, 0.0, 1.0, 1.0, 1.0]]},
    "collision_shapes": {"default": [[0.0, 0.0, 0.0, 1.0, 1.0, 1.0]]},
})
write(oa / "items" / "centrifuge.json", {"model": {"type": "minecraft:model", "model": f"{NS}:block/centrifuge"}})
write(oa / "blockstates" / "centrifuge.json", {"variants": {
    f"facing={f}": {"model": f"{NS}:block/centrifuge", **({"y": y} if y else {})}
    for f, y in (("north", 0), ("east", 90), ("south", 180), ("west", 270))}})
write(od / "loot_table" / "blocks" / "centrifuge.json", {"type": "minecraft:block", "pools": [{
    "rolls": 1, "conditions": [{"condition": "minecraft:survives_explosion"}],
    "entries": [{"type": "minecraft:item", "name": f"{NS}:centrifuge"}]}]})
write(od / "horizon" / "menu" / "centrifuge.json", {"slots": 10, "data_slots": 4})
lang[f"block.{NS}.centrifuge"] = lang[f"item.{NS}.centrifuge"] = lang[f"container.{NS}.centrifuge"] = "Centrifuge"
blocks_tab.append(f"{NS}:centrifuge")

write(out / "data" / "minecraft" / "tags" / "block" / "mineable" / "axe.json",
      {"replace": False, "values": [f"{NS}:apiary", f"{NS}:bee_house", f"{NS}:centrifuge"]})

# ---- The screens' textures, Forestry's own ----
copy(ART / "gui" / "apiary.png", oa / "textures" / "gui" / "apiary.png")
copy(ART / "gui" / "centrifugesocket.png", oa / "textures" / "gui" / "centrifuge.png")

# ---- Worldgen: Forestry's hives (HiveDescription), each a single block, under tree leaves or
# on the ground of their biomes. Forestry tried genChance in 128 per chunk (3, 1, 1, 4, 4, 2, 2);
# these are tried about four times as often. ----
LEAF_HIVE = [{"type": "minecraft:heightmap", "heightmap": "MOTION_BLOCKING"},
             {"type": "minecraft:environment_scan", "direction_of_search": "down", "max_steps": 24,
              "target_condition": {"type": "minecraft:all_of", "predicates": [
                  {"type": "minecraft:matching_blocks", "blocks": "minecraft:air"},
                  {"type": "minecraft:matching_block_tag", "tag": "minecraft:leaves", "offset": [0, 1, 0]}]}}]


def ground(blocks, tags=(), heightmap="WORLD_SURFACE_WG"):
    return [{"type": "minecraft:heightmap", "heightmap": heightmap},
            {"type": "minecraft:block_predicate_filter", "predicate": {"type": "minecraft:all_of", "predicates": [
                {"type": "minecraft:matching_blocks", "blocks": ["minecraft:air", "minecraft:snow", "minecraft:short_grass", "minecraft:fern",
                                                               "minecraft:leaf_litter", "minecraft:short_dry_grass"]},
                {"type": "minecraft:any_of", "predicates": [
                    {"type": "minecraft:matching_blocks", "blocks": blocks, "offset": [0, -1, 0]}]
                    + [{"type": "minecraft:matching_block_tag", "tag": t, "offset": [0, -1, 0]} for t in tags]}]}}]


DIRT = ["minecraft:dirt", "minecraft:grass_block", "minecraft:podzol", "minecraft:coarse_dirt"]
SOIL = ["minecraft:dirt", "minecraft:grass_blocks"]
WORLDGEN = [
    # hive, one try in so many chunks, placement, biomes
    ("forest_hive", 10, LEAF_HIVE, ["minecraft:forest", "minecraft:flower_forest", "minecraft:birch_forest",
                                   "minecraft:old_growth_birch_forest", "minecraft:dark_forest", "minecraft:taiga",
                                   "minecraft:old_growth_pine_taiga", "minecraft:old_growth_spruce_taiga",
                                   "minecraft:windswept_forest"]),
    ("meadows_hive", 24, ground(DIRT, SOIL), ["minecraft:plains", "minecraft:sunflower_plains", "minecraft:meadow",
                                       "minecraft:flower_forest", "minecraft:cherry_grove"]),
    ("modest_hive", 24, ground(DIRT + ["minecraft:sand", "minecraft:red_sand", "minecraft:sandstone",
                                      "minecraft:red_sandstone", "minecraft:terracotta"], SOIL + ["minecraft:sand"]),
     ["minecraft:desert", "minecraft:savanna", "minecraft:savanna_plateau", "minecraft:badlands",
      "minecraft:wooded_badlands", "minecraft:eroded_badlands"]),
    ("tropical_hive", 8, LEAF_HIVE, ["minecraft:jungle", "minecraft:bamboo_jungle", "minecraft:sparse_jungle"]),
    ("ender_hive", 8, ground(["minecraft:end_stone"]), ["minecraft:end_highlands", "minecraft:end_midlands",
                                                        "minecraft:small_end_islands", "minecraft:end_barrens"]),
    ("wintry_hive", 16, ground(DIRT + ["minecraft:snow_block", "minecraft:snow"], SOIL),
     ["minecraft:snowy_plains", "minecraft:snowy_taiga", "minecraft:ice_spikes", "minecraft:snowy_slopes",
      "minecraft:grove"]),
    ("marshy_hive", 16, ground(DIRT + ["minecraft:mud"], SOIL), ["minecraft:swamp", "minecraft:mangrove_swamp"]),
]
# Other mods' biomes with each hive: Biomes O' Plenty's, Gensokyo's, and any a mod puts in the
# game's own groups. Each is optional, so a mod that is not there is no error.
MODDED = {
    "forest_hive": [
        "#minecraft:is_forest",
        "biomesoplenty:coniferous_forest",
        "biomesoplenty:dead_forest",
        "biomesoplenty:old_growth_dead_forest",
        "biomesoplenty:fir_clearing",
        "biomesoplenty:forested_field",
        "biomesoplenty:maple_woods",
        "biomesoplenty:mediterranean_forest",
        "biomesoplenty:mystic_grove",
        "biomesoplenty:old_growth_woodland",
        "biomesoplenty:woodland",
        "biomesoplenty:ominous_woods",
        "biomesoplenty:orchard",
        "biomesoplenty:origin_valley",
        "biomesoplenty:pumpkin_patch",
        "biomesoplenty:redwood_forest",
        "biomesoplenty:seasonal_forest",
        "biomesoplenty:hot_springs",
        "biomesoplenty:spider_nest",
        "horizon_gensokyo_legacy:magical_forest",
        "horizon_gensokyo_legacy:sakura_forest",
        "horizon_gensokyo_legacy:sanctuary",
        "horizon_gensokyo_legacy:secret_heaven_cliff",
        "horizon_gensokyo_legacy:tengu_settlement",
        "horizon_gensokyo_legacy:untrodden_valley",
        "horizon_gensokyo_legacy:youkai_mountain_foothills",
        "horizon_gensokyo_legacy:youkai_mountain_summit",
        "horizon_gensokyo_legacy:muenzuka",
        "horizon_gensokyo_legacy:myouren_temple_barrens",
    ],
    "meadows_hive": [
        "biomesoplenty:field",
        "biomesoplenty:kerria_field",
        "biomesoplenty:lavender_field",
        "biomesoplenty:lily_field",
        "biomesoplenty:rose_field",
        "biomesoplenty:spider_lily_field",
        "biomesoplenty:pasture",
        "biomesoplenty:prairie",
        "biomesoplenty:highland",
        "biomesoplenty:moor",
        "biomesoplenty:overgrown_greens",
        "biomesoplenty:shrubland",
        "biomesoplenty:rocky_shrubland",
        "biomesoplenty:jade_cliffs",
        "biomesoplenty:orchard",
        "horizon_gensokyo_legacy:hill_of_the_nameless",
        "horizon_gensokyo_legacy:plain_of_the_past",
        "horizon_gensokyo_legacy:sunflower_plains",
        "horizon_gensokyo_legacy:sakura_forest",
        "horizon_gensokyo_legacy:misty_lake_shore",
    ],
    "modest_hive": [
        "#minecraft:is_savanna",
        "#minecraft:is_badlands",
        "biomesoplenty:cold_desert",
        "biomesoplenty:dryland",
        "biomesoplenty:lush_desert",
        "biomesoplenty:lush_savanna",
        "biomesoplenty:scrubland",
        "biomesoplenty:dune_beach",
        "biomesoplenty:wasteland_steppe",
        "biomesoplenty:volcanic_plains",
    ],
    "tropical_hive": [
        "#minecraft:is_jungle",
        "biomesoplenty:rainforest",
        "biomesoplenty:rocky_rainforest",
        "biomesoplenty:fungal_jungle",
        "biomesoplenty:floodplain",
        "biomesoplenty:tropics",
        "biomesoplenty:subtropics",
        "horizon_gensokyo_legacy:bamboo_forest_of_the_lost",
    ],
    "ender_hive": [
        "biomesoplenty:end_wilds",
        "biomesoplenty:end_reef",
        "biomesoplenty:end_corruption",
    ],
    "wintry_hive": [
        "biomesoplenty:auroral_garden",
        "biomesoplenty:snowblossom_grove",
        "biomesoplenty:snowy_coniferous_forest",
        "biomesoplenty:snowy_fir_clearing",
        "biomesoplenty:snowy_maple_woods",
        "biomesoplenty:tundra",
        "biomesoplenty:wintry_origin_valley",
        "biomesoplenty:muskeg",
    ],
    "marshy_hive": [
        "biomesoplenty:bayou",
        "biomesoplenty:bog",
        "biomesoplenty:marsh",
        "biomesoplenty:wetland",
        "horizon_gensokyo_legacy:genbu_ravine",
        "horizon_gensokyo_legacy:misty_lake",
    ],
}
worldgen_rs = ["//! Where the hives grow, written by gen_content.py: the placed features of",
               "//! `data/forestry/worldgen/`, each added to the biomes of `#forestry:has_hive/<hive>`.", "",
               "pub const HIVE_FEATURES: &[&str] = &["]
for hive, chance, placement, biomes in WORLDGEN:
    write(od / "worldgen" / "configured_feature" / f"{hive}.json", {
        "type": "minecraft:simple_block",
        "config": {"to_place": {"type": "minecraft:simple_state_provider", "state": {"Name": f"{NS}:{hive}"}}}})
    write(od / "worldgen" / "placed_feature" / f"{hive}.json", {
        "feature": f"{NS}:{hive}",
        "placement": [{"type": "minecraft:rarity_filter", "chance": chance},
                      {"type": "minecraft:in_square"}] + placement + [{"type": "minecraft:biome"}]})
    write(od / "tags" / "worldgen" / "biome" / "has_hive" / f"{hive}.json", {
        "values": biomes + [{"id": b, "required": False} for b in MODDED[hive]]})
    worldgen_rs.append(f'    "{hive}",')
worldgen_rs.append("];")
(out / "src" / "worldgen.rs").write_text("\n".join(worldgen_rs) + "\n", encoding="utf-8")


# ---- Recipes: Forestry's, with vanilla parts where Forestry used its own machines ----
def shaped(result, pattern, key, count=1, name=None):
    write(od / "recipe" / f"{name or result}.json", {
        "type": "minecraft:crafting_shaped", "category": "misc", "pattern": pattern, "key": key,
        "result": {"id": result if ":" in result else f"{NS}:{result}", "count": count}})


def shapeless(result, ingredients, count=1, name=None):
    write(od / "recipe" / f"{name or result.split(':')[-1]}.json", {
        "type": "minecraft:crafting_shapeless", "category": "misc", "ingredients": ingredients,
        "result": {"id": result if ":" in result else f"{NS}:{result}", "count": count}})


P = f"{NS}:"
shaped("scoop", ["#X#", "###", " # "], {"#": "minecraft:stick", "X": "#minecraft:wool"})
shaped("bee_house", ["XXX", "#C#", "###"], {"X": "#minecraft:wooden_slabs", "#": "#minecraft:planks", "C": f"#{NS}:combs"})
# Forestry made the casing in its carpenter from planks and seed oil: here, planks round beeswax.
shaped("impregnated_casing", ["###", "#W#", "###"], {"#": "#minecraft:planks", "W": P + "beeswax"})
shaped("apiary", ["XXX", "#C#", "###"], {"X": "#minecraft:wooden_slabs", "#": "#minecraft:planks", "C": P + "impregnated_casing"})
# Forestry's centrifuge took its sturdy casing and gears; here iron, glass and a piston.
shaped("centrifuge", ["I#I", "IYI", "I#I"], {"I": "minecraft:iron_ingot", "#": "minecraft:glass", "Y": "minecraft:piston"})
shaped("frame_untreated", ["###", "#S#", "###"], {"#": "minecraft:stick", "S": "minecraft:string"})
shaped("wax_capsule", ["###"], {"#": P + "beeswax"}, 4)
shaped("honey_pot", ["# #", " X ", "# #"], {"#": P + "honey_drop", "X": P + "wax_capsule"})
shaped("honeyed_slice", ["###", "#X#", "###"], {"#": P + "honey_drop", "X": "minecraft:bread"}, 4)
shaped("ambrosia", ["#Y#", "XXX", "###"], {"#": P + "honeydew", "X": P + "royal_jelly", "Y": P + "wax_capsule"})
shaped("minecraft:torch", [" # ", " # ", " Y "], {"#": P + "beeswax", "Y": "minecraft:stick"}, 3, name="torch_from_beeswax")
shaped("minecraft:slime_ball", ["#X#", "#X#", "#X#"], {"#": P + "propolis", "X": P + "pollen_cluster"}, name="slime_ball_from_propolis")
shapeless("minecraft:glistering_melon_slice", [P + "honey_drop", P + "honeydew", "minecraft:melon_slice"], name="glistering_melon_from_honey")
shaped("beealyzer", ["X#X", "X#X", "RDR"], {"X": "minecraft:glass_pane", "#": "minecraft:iron_ingot", "R": "minecraft:redstone", "D": "minecraft:diamond"})
# Forestry's silk wisps were woven in its carpenter; here three make a string.
shapeless("minecraft:string", [P + "silk_wisp"] * 3, name="string_from_silk_wisps")
# Not Forestry's: the way to vanilla's honey, honeycomb and candles (and so honey blocks,
# honeycomb blocks, beehives and waxed copper) from the bees' products.
shapeless("minecraft:honey_bottle", [P + "honey_drop"] * 4 + ["minecraft:glass_bottle"], name="honey_bottle_from_drops")
shapeless("minecraft:honey_bottle", [P + "honey_pot", "minecraft:glass_bottle"], name="honey_bottle_from_honey_pot")
shapeless("minecraft:honeycomb", [f"#{NS}:combs"], name="honeycomb_from_comb")
shapeless("minecraft:honeycomb", [P + "beeswax"] * 2, name="honeycomb_from_beeswax")
shapeless("minecraft:candle", [P + "beeswax", "minecraft:string"], name="candle_from_beeswax")

SYNCED = ["minecraft:crafting_shaped", "minecraft:crafting_shapeless", "minecraft:crafting_transmute",
          "minecraft:smelting", "minecraft:blasting", "minecraft:smoking", "minecraft:campfire_cooking",
          "minecraft:stonecutting", "minecraft:smithing_transform", "minecraft:smithing_trim",
          "arcadiandream:ritual_crafting"]
rust = ["//! This mod's recipes, written by gen_content.py: handed to the server's data load",
        "//! (`data_pack_files`) and their type sent to the clients (`datapack_sync`) for JEI.", "",
        "/// The recipe types the server sends its Horizon clients, every one the installed mods'",
        "/// recipes use, as Kappa Tech sends them: a type left out keeps the client's own.",
        'pub const SYNCED_TYPES: &[&str] = &[' + ", ".join(f'"{t}"' for t in SYNCED) + '];', "",
        "/// `recipe/<namespace>:<path>` and the recipe's JSON.", "pub const FILES: &[(&str, &str)] = &["]
for f in sorted((od / "recipe").glob("*.json")):
    rust.append(f'    ("recipe/{NS}:{f.stem}", r#####"{json.dumps(json.loads(f.read_text()), separators=(",", ":"))}"#####),')
rust.append("];")
(out / "src" / "recipes.rs").write_text("\n".join(rust) + "\n", encoding="utf-8")

# ---- Names, the creative tab ----
lang[f"itemGroup.{NS}.forestry"] = "Forestry Bees"
write(od / "horizon" / "creative_tab" / "forestry.json", {
    "title": "Forestry Bees", "icon": f"{NS}:apiary", "items": blocks_tab + items_tab})
write(oa / "lang" / "en_us.json", lang)
for f in ("LICENSE", "CREDITS.md"):
    if (HERE / f).exists():
        shutil.copyfile(HERE / f, out / f)
print("wrote", out / "assets", "and", out / "data", f"({len(species)} species, {len(mutations)} mutations)")
