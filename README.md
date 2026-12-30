# Forestry Bees (1.7.10) for Horizon

The bees of **Forestry** for Minecraft 1.7.10 (4.2.16, by SirSengir and contributors, LGPL-3.0),
ported to Horizon as an SDK native mod, with Forestry's own textures.

## What is in it

- **Hives** in the world: Forest and Tropical hives under tree leaves, and Meadows, Modest
  (desert), Wintry, Marshy and Ender hives on the ground of their biomes, about four times as common
  as in Forestry, in Biomes O' Plenty's and Gensokyo's biomes too. A broken hive gives a princess, a drone and its comb (Forestry's hive drops, ignoble
  princesses and the rare Valiant bee included). The **Scoop** takes them quickly.
- **44 species** in Forestry's branches, each with its colours, products, specialties, climate and
  template; **13 chromosomes** (species, speed, lifespan, fertility, temperature and humidity
  tolerance, nocturnal, tolerant flyer, cave dwelling, flowers, flowering, territory, effect) with
  Forestry's dominant and recessive alleles; and Forestry's **mutations**, with their biome, climate
  and date restrictions.
- The **Apiary** and the **Bee House**. A princess and a drone become a queen; a queen works when
  her climate, the time of day, the weather, the open sky and her flowers in her territory suit her,
  producing and aging every 550 ticks, and when she dies she leaves a princess and her fertility in
  drones, bred from her genes and her mate's. The Apiary takes **Untreated Frames**; the Bee House
  makes a quarter as much, never mutates and keeps its queens three times as long.
- The **Centrifuge** spins every comb into beeswax, honey drops, honeydew, propolis and the rest,
  by Forestry's recipes. It takes FE (20 a tick) or a crank: sneak and right-click it with an empty
  hand.
- The **Beealyzer**: right-click with a bee in the other hand, for a honey drop or honeydew, and
  its tooltip shows its genes.
- Products: the 17 combs, honey drops, honeydew, royal jelly, beeswax, refractory wax, pollen,
  propolis, wax capsules, honey pots, honeyed slices, ambrosia, phosphor, silk wisps, peat, ash and
  ice shards, with Forestry's crafting recipes for them.
- **Vanilla honey** (not Forestry's): four honey drops and a glass bottle, or a honey pot and a
  glass bottle, make a honey bottle; any comb makes a honeycomb, and so do two beeswax; beeswax
  and string make a candle. The Centrifuge also spins vanilla honeycomb and honey bottles.
- Steadfast drones in dungeon chests, and the naturalist's bees, scoop and combs in village houses.

## What is not ported

The alveary and its parts, the squeezer and the other Forestry machines and engines (the
centrifuge runs on FE or by hand instead), fluids and capsules of fluid, the bees' effects (the
Effect gene is kept and inherited but does nothing), the Impregnated and Proven frames, the
analyzer machine, swarming and swarm hives, the apiarist villager, apiarist's armour and
backpacks, the habitat locator, the bee chest and Forestry's other modes than Normal. Where
Forestry used its carpenter or machines in a recipe (the impregnated casing, the centrifuge, the
Beealyzer, string from silk wisps), vanilla parts stand in.

## Building

`tools/build.sh` (in WSL): `gen_content.py` writes `mod/assets`, `mod/data`, `mod/src/species.rs`,
`recipes.rs` and `worldgen.rs`; the tests run against the pinned SDK; `cargo-horizon-mod` packages
`mod/` into `release/forestry-<version>.hmod`.

## Licence

LGPL-3.0, as Forestry is. See `CREDITS.md` and `LICENSE`.
