"""Sci-fi weapon catalogue.

Six combat classes, ten weapons in each, four tiers on every weapon, twenty elements. The element is the
material that refills the weapon's charge bar. Ultimates are the same weapons
again, built from dragon horn, blood, and scale in a different mix each time.
They are patched only when those three dragon products are already in the
table. Each weapon has twelve upgrade modules that require that weapon.
"""

from __future__ import annotations

from dataclasses import dataclass

DRAGON_HORN = "NH_DRAGON_HORN"
DRAGON_BLOOD = "NH_DRAGON_BLOOD"
DRAGON_SCALE = "NH_DRAGON_SCALE"
DRAGON_PARTS = (DRAGON_HORN, DRAGON_BLOOD, DRAGON_SCALE)

CRATE_ID = "NH_WCRATE"
CRATE_SELL_REWARD = "NH_SCRATE"
PLANET_REWARD = "NH_WPLANET"
PLANET_REWARD_IDS = ("SALVAGE_C", "SALVAGE_B", "SALVAGE_A", "SALVAGE_S", "CARGO_LOOT")
GROUP_ID = "NH_WEAPONS"

DEALER_LOC = (
    "NH_WDEALER_TITLE",
    "NH_WDEALER_TEXT",
    "NH_WDEALER_DRACO",
    "NH_WBUY_TITLE",
    "NH_WBUY_TEXT",
    "NH_WSELL_TITLE",
    "NH_WSELL_TEXT",
    "NH_WBUY_OPT",
    "NH_WSELL_OPT",
    "NH_WLEAVE",
    "NH_WBACK",
    "NH_WINSTALL",
    "NH_WOPEN",
    "NH_WUP_OPT",
    "NH_WULT_OPT",
    "NH_WULT_SELL",
    "NH_WUP_TITLE",
    "NH_WUP_TEXT",
    "NH_WULT_TITLE",
    "NH_WULT_TEXT",
    "NH_WCRATE_NAME",
    "NH_WCRATE_SUB",
    "NH_WCRATE_DESC",
    "NH_WCRATE_SELL",
    "NH_WTIER_TITLE",
    "NH_WTIER_TEXT",
    "NH_WC_S",
    "NH_WC_T",
    "NH_WC_D",
    "NH_WC_L",
    "NH_WC_C",
    "NH_WC_B",
)

MARKS = ("lattice", "prism", "return", "nova", "ion", "filament", "starline", "shard", "halo", "vector")
TIERS = ("C", "B", "A", "S")
_TIER_DAMAGE = {"C": 1.0, "B": 1.2, "A": 1.45, "S": 1.8}
_TIER_PRICE = {"C": 1.0, "B": 1.6, "A": 2.4, "S": 3.6}
_TIER_RANGE = {"C": 0, "B": 1, "A": 2, "S": 3}
_TIER_LEVEL = {"C": 0, "B": 1, "A": 2, "S": 3}

_STAT_NAMES = {
    "Weapon_Melee",
    "Weapon_Grenade",
    "Weapon_Grenade_Damage",
    "Weapon_Grenade_Radius",
    "Weapon_Grenade_Speed",
    "Weapon_Grenade_Bounce",
    "Weapon_Grenade_Homing",
    "Weapon_Grenade_Clusterbomb",
    "Weapon_Burst",
    "Weapon_Rail",
    "Weapon_ChargedProjectile_ExtraSpeed",
    "Weapon_ChargedProjectile_ChargeTime",
    "Weapon_ChargedProjectile_CooldownDuration",
    "Weapon_ChargedProjectile_Drain",
    "Weapon_Projectile_Damage",
    "Weapon_Projectile_Range",
    "Weapon_Projectile_Rate",
    "Weapon_Projectile_ClipSize",
    "Weapon_Projectile_ReloadTime",
    "Weapon_Projectile_Recoil",
    "Weapon_Projectile_Bounce",
    "Weapon_Projectile_Homing",
    "Weapon_Projectile_Dispersion",
    "Weapon_Projectile_BulletsPerShot",
    "Weapon_Projectile_BurstCap",
    "Weapon_Projectile_BurstCooldown",
    "Weapon_Stun_Duration",
    "Weapon_Stun_Damage_Multiplier",
    "Weapon_FireDOT_Duration",
    "Weapon_FireDOT_DPS",
    "Weapon_FireDOT_Damage_Multiplier",
}


def f6(value: float) -> str:
    return f"{float(value):.6f}"


@dataclass(frozen=True)
class Ingredient:
    item_id: str
    amount: int
    kind: str


@dataclass(frozen=True)
class Element:
    key: str
    fuel_id: str
    fuel_kind: str
    category: str
    damage: str
    colour: tuple[str, str, str]


@dataclass(frozen=True)
class WeaponClass:
    key: str
    code: str
    clip: str
    filename: str
    origin: str
    author: str
    license: str
    page: str
    mirror: str
    vanilla_mode: str
    damage_stat: str
    range_stat: str | None = None
    rate_stat: str | None = None
    spread_stat: str | None = None
    charge_stat: str | None = None
    bounce_stat: str | None = None
    clip_stat: str | None = None
    radius: float = 0.2
    homing: bool = False
    piercing: bool = False


@dataclass(frozen=True)
class Gear:
    key: str
    kind: str
    weapon_class: str
    element_key: str
    mark_index: int
    grade: str
    family: str
    level: int
    price: int
    buyback_percent: int
    damage: int
    range_m: int
    fire_rate: float
    heat: int
    accuracy: float
    knockback: float
    charge: float
    magazine: int
    status: float
    speed: int
    bounces: int
    crit: float
    gravity: float
    charge_pool: int
    time_to_make: int
    recipe: tuple[Ingredient, ...]
    stats: tuple[tuple[str, str], ...]
    base_stat: str
    required_tech: str
    label_key: str
    parent_key: str
    parent_kind: str
    radius: float
    homing: bool
    piercing: bool
    chargeable: bool
    craftable: bool
    product_id: str
    tech_id: str
    projectile_id: str
    recipe_id: str
    buy_reward_id: str
    sell_reward_id: str
    use_reward_id: str
    name_id: str
    lower_id: str
    sub_id: str
    desc_id: str
    buy_option_id: str
    sell_option_id: str
    upgrade_puzzle: str
    sell_upgrade_puzzle: str

    def buyback_units(self) -> int:
        total = self.price * self.buyback_percent
        if total % 100:
            raise ValueError(f"{self.product_id} buyback is not a whole number of units")
        return total // 100

    def life(self) -> float:
        if self.speed <= 0:
            return 0.0
        return self.range_m / self.speed

    def item_ids(self) -> tuple[str, ...]:
        return tuple(
            item
            for item in (
                self.product_id,
                self.tech_id,
                self.projectile_id,
                self.recipe_id,
                self.buy_reward_id,
                self.sell_reward_id,
                self.use_reward_id,
            )
            if item
        )

    def loc_ids(self) -> tuple[str, ...]:
        return tuple(
            item
            for item in (
                self.name_id,
                self.lower_id,
                self.sub_id,
                self.desc_id,
                self.buy_option_id,
                self.sell_option_id,
            )
            if item and item not in DEALER_LOC
        )


_KAYKIT_PAGE = "https://kaylousberg.itch.io/kaykit-adventurers"
_KAYKIT_MIRROR = (
    "https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0"
    "/blob/main/addons/kaykit_character_pack_adventures/Characters/gltf/Knight.glb"
)
_QUATERNIUS_PAGE = "https://quaternius.itch.io/universal-animation-library"
_QUATERNIUS_MIRROR = (
    "https://github.com/J-Ponzo/gltf-universal-animation-library"
    "/blob/main/glTF/AnimationLibrary_Godot_Standard.gltf"
)


def _kaykit(key: str, code: str, clip: str, filename: str, mode: str, damage_stat: str, **stats: str | float | bool | None) -> WeaponClass:
    return WeaponClass(
        key=key,
        code=code,
        clip=clip,
        filename=filename,
        origin="kaykit",
        author="Kay Lousberg",
        license="CC0-1.0",
        page=_KAYKIT_PAGE,
        mirror=_KAYKIT_MIRROR,
        vanilla_mode=mode,
        damage_stat=damage_stat,
        range_stat=stats.get("range_stat"),  # type: ignore[arg-type]
        rate_stat=stats.get("rate_stat"),  # type: ignore[arg-type]
        spread_stat=stats.get("spread_stat"),  # type: ignore[arg-type]
        charge_stat=stats.get("charge_stat"),  # type: ignore[arg-type]
        bounce_stat=stats.get("bounce_stat"),  # type: ignore[arg-type]
        clip_stat=stats.get("clip_stat"),  # type: ignore[arg-type]
        radius=float(stats.get("radius", 0.2)),
        homing=bool(stats.get("homing", False)),
        piercing=bool(stats.get("piercing", False)),
    )


CLASSES: dict[str, WeaponClass] = {
    "Saber": WeaponClass(
        key="Saber",
        code="S",
        clip="Sword_Attack",
        filename="saber.glb",
        origin="quaternius",
        author="Quaternius",
        license="CC0-1.0",
        page=_QUATERNIUS_PAGE,
        mirror=_QUATERNIUS_MIRROR,
        vanilla_mode="Melee",
        damage_stat="Weapon_Melee",
        radius=0.2,
    ),
    "Throw": _kaykit(
        "Throw",
        "T",
        "Throw",
        "throw.glb",
        "Grenade",
        "Weapon_Grenade_Damage",
        bounce_stat="Weapon_Grenade_Bounce",
        radius=0.25,
        homing=True,
    ),
    "Disc": _kaykit("Disc", "D", "2H_Melee_Attack_Spin", "disc.glb", "Burst", "Weapon_Burst", radius=0.45, homing=True),
    "Lance": _kaykit(
        "Lance",
        "L",
        "2H_Melee_Attack_Stab",
        "lance.glb",
        "Rail",
        "Weapon_Rail",
        charge_stat="Weapon_ChargedProjectile_ChargeTime",
        radius=0.12,
        piercing=True,
    ),
    "Caster": _kaykit(
        "Caster",
        "C",
        "Spellcast_Shoot",
        "caster.glb",
        "Bolt",
        "Weapon_Projectile_Damage",
        range_stat="Weapon_Projectile_Range",
        rate_stat="Weapon_Projectile_Rate",
        spread_stat="Weapon_Projectile_Dispersion",
        clip_stat="Weapon_Projectile_ClipSize",
        radius=0.15,
    ),
    "Bow": _kaykit(
        "Bow",
        "B",
        "2H_Ranged_Shoot",
        "bow.glb",
        "Rail",
        "Weapon_Rail",
        charge_stat="Weapon_ChargedProjectile_ChargeTime",
        radius=0.12,
        piercing=True,
    ),
}

ELEMENTS: dict[str, Element] = {
    item.key: item
    for item in (
        Element("Carbon", "FUEL1", "Substance", "Fuel", "Laser", ("0.250000", "0.250000", "0.250000")),
        Element("Phosphorus", "HOT1", "Substance", "Earth", "Explosion", ("1.000000", "0.350000", "0.050000")),
        Element("Dioxite", "COLD1", "Substance", "Earth", "Laser", ("0.550000", "0.900000", "1.000000")),
        Element("Ammonia", "TOXIC1", "Substance", "Earth", "CombatEffects", ("0.450000", "0.950000", "0.200000")),
        Element("Uranium", "RADIO1", "Substance", "Earth", "Rail", ("0.200000", "0.900000", "0.250000")),
        Element("Antimatter", "ANTIMATTER", "Product", "Exotic", "Explosion", ("0.750000", "1.000000", "0.550000")),
        Element("Plasma", "GRENFUEL", "Product", "Exotic", "Explosion", ("0.850000", "0.200000", "1.000000")),
        Element("Storm", "STORM_CRYST", "Product", "Exotic", "Rail", ("0.850000", "0.900000", "1.000000")),
        Element("Tritium", "ROCKETSUB", "Substance", "Exotic", "Rail", ("0.200000", "0.800000", "0.750000")),
        Element("Pugneum", "ROBOT1", "Substance", "Exotic", "CombatEffects", ("0.550000", "0.200000", "0.750000")),
        Element("Indium", "EX_BLUE", "Substance", "Stellar", "Laser", ("0.200000", "0.450000", "1.000000")),
        Element("Emeril", "EX_GREEN", "Substance", "Stellar", "Laser", ("0.200000", "0.850000", "0.350000")),
        Element("Cadmium", "EX_RED", "Substance", "Stellar", "Explosion", ("0.900000", "0.150000", "0.150000")),
        Element("Copper", "EX_YELLOW", "Substance", "Stellar", "Gun", ("0.850000", "0.500000", "0.200000")),
        Element("Gold", "ASTEROID2", "Substance", "Exotic", "Melee", ("1.000000", "0.780000", "0.200000")),
        Element("Silver", "ASTEROID1", "Substance", "Exotic", "Gun", ("0.780000", "0.800000", "0.850000")),
        Element("Cobalt", "CAVE1", "Substance", "Earth", "Burst", ("0.150000", "0.350000", "0.950000")),
        Element("Sodium", "CATALYST1", "Substance", "Catalyst", "Explosion", ("1.000000", "0.900000", "0.300000")),
        Element("Mordite", "CREATURE1", "Substance", "Flora", "CombatEffects", ("0.450000", "0.100000", "0.150000")),
        Element("Sulphurine", "GAS1", "Substance", "Exotic", "Explosion", ("0.900000", "0.850000", "0.200000")),
    )
}

_STATUS = (
    ("ST", "Weapon_Stun_Duration", "flat", 1.5, "stun"),
    ("SM", "Weapon_Stun_Damage_Multiplier", "flat", 0.25, "stun_power"),
    ("FD", "Weapon_FireDOT_Duration", "flat", 2.0, "burn_time"),
    ("DP", "Weapon_FireDOT_DPS", "damage", 0.08, "burn_dps"),
    ("FM", "Weapon_FireDOT_Damage_Multiplier", "flat", 0.20, "burn_mult"),
)

UPGRADE_SPECS: dict[str, tuple[tuple[str, str, str, float, str], ...]] = {
    "Saber": (
        ("DM", "Weapon_Melee", "damage", 0.30, "melee"),
        ("ED", "Weapon_Melee", "damage", 0.18, "edge"),
        ("WT", "Weapon_Melee", "damage", 0.12, "weight"),
        ("CR", "Weapon_Melee", "damage", 0.22, "core"),
        ("GD", "Weapon_Melee", "damage", 0.16, "guard"),
        ("LT", "Weapon_Melee", "damage", 0.14, "lattice"),
        ("IM", "Weapon_Melee", "damage", 0.20, "impact"),
        *_STATUS,
    ),
    "Throw": (
        ("DM", "Weapon_Grenade_Damage", "damage", 0.25, "damage"),
        ("RG", "Weapon_Grenade_Radius", "range", 0.20, "radius"),
        ("SP", "Weapon_Grenade_Speed", "speed", 0.20, "speed"),
        ("BN", "Weapon_Grenade_Bounce", "flat", 1.0, "bounce"),
        ("HM", "Weapon_Grenade_Homing", "flat", 1.0, "homing"),
        ("CL", "Weapon_Grenade_Clusterbomb", "flat", 1.0, "cluster"),
        ("GR", "Weapon_Grenade", "flat", 8.0, "grenade"),
        *_STATUS,
    ),
    "Disc": (
        ("DM", "Weapon_Burst", "damage", 0.28, "burst"),
        ("ED", "Weapon_Burst", "damage", 0.16, "edge"),
        ("WT", "Weapon_Burst", "damage", 0.12, "weight"),
        ("CR", "Weapon_Burst", "damage", 0.20, "core"),
        ("IM", "Weapon_Burst", "damage", 0.18, "impact"),
        ("GD", "Weapon_Burst", "damage", 0.14, "guard"),
        ("LT", "Weapon_Burst", "damage", 0.10, "lattice"),
        *_STATUS,
    ),
    "Lance": (
        ("DM", "Weapon_Rail", "damage", 0.25, "rail"),
        ("RG", "Weapon_ChargedProjectile_ExtraSpeed", "speed", 0.15, "extra_speed"),
        ("CT", "Weapon_ChargedProjectile_ChargeTime", "neg", 0.15, "charge_time"),
        ("CD", "Weapon_ChargedProjectile_CooldownDuration", "neg", 0.20, "cooldown"),
        ("DR", "Weapon_ChargedProjectile_Drain", "neg", 1.0, "drain"),
        ("SP", "Weapon_ChargedProjectile_ExtraSpeed", "flat", 6.0, "speed"),
        ("ED", "Weapon_Rail", "damage", 0.15, "edge"),
        *_STATUS,
    ),
    "Caster": (
        ("DM", "Weapon_Projectile_Damage", "damage", 0.25, "damage"),
        ("RG", "Weapon_Projectile_Range", "range", 0.20, "range"),
        ("RT", "Weapon_Projectile_Rate", "rate", 0.20, "rate"),
        ("CL", "Weapon_Projectile_ClipSize", "flat", 4.0, "clip"),
        ("RL", "Weapon_Projectile_ReloadTime", "neg", 0.15, "reload"),
        ("RC", "Weapon_Projectile_Recoil", "neg", 5.0, "recoil"),
        ("BN", "Weapon_Projectile_Bounce", "flat", 1.0, "bounce"),
        ("HM", "Weapon_Projectile_Homing", "flat", 1.0, "homing"),
        ("AC", "Weapon_Projectile_Dispersion", "neg", 0.40, "spread"),
        ("BS", "Weapon_Projectile_BulletsPerShot", "flat", 1.0, "bullets"),
        ("BC", "Weapon_Projectile_BurstCap", "flat", 1.0, "burst_cap"),
        ("BD", "Weapon_Projectile_BurstCooldown", "neg", 0.10, "burst_cd"),
    ),
    "Bow": (
        ("DM", "Weapon_Rail", "damage", 0.25, "rail"),
        ("RG", "Weapon_ChargedProjectile_ExtraSpeed", "speed", 0.15, "extra_speed"),
        ("CT", "Weapon_ChargedProjectile_ChargeTime", "neg", 0.20, "charge_time"),
        ("CD", "Weapon_ChargedProjectile_CooldownDuration", "neg", 0.25, "cooldown"),
        ("DR", "Weapon_ChargedProjectile_Drain", "neg", 1.0, "drain"),
        ("SP", "Weapon_ChargedProjectile_ExtraSpeed", "flat", 10.0, "speed"),
        ("ED", "Weapon_Rail", "damage", 0.12, "edge"),
        *_STATUS,
    ),
}

_CLASS_BASE = {
    "Saber": dict(damage=80, range_m=4, speed=16, fire=1.50, heat=6, acc=2.0, knock=10, wind=0.12, mag=0, bounce=0, crit=1.25, grav=0.0, price=22000),
    "Throw": dict(damage=100, range_m=22, speed=14, fire=0.80, heat=5, acc=5.0, knock=6, wind=0.35, mag=1, bounce=3, crit=1.30, grav=1.4, price=28000),
    "Disc": dict(damage=120, range_m=18, speed=12, fire=0.90, heat=4, acc=8.0, knock=8, wind=0.40, mag=2, bounce=1, crit=1.35, grav=0.6, price=32000),
    "Lance": dict(damage=140, range_m=48, speed=90, fire=0.50, heat=7, acc=1.5, knock=12, wind=0.80, mag=6, bounce=0, crit=1.70, grav=0.0, price=36000),
    "Caster": dict(damage=90, range_m=16, speed=32, fire=3.20, heat=8, acc=4.0, knock=4, wind=0.08, mag=16, bounce=0, crit=1.20, grav=0.0, price=30000),
    "Bow": dict(damage=130, range_m=60, speed=70, fire=0.45, heat=9, acc=2.0, knock=9, wind=1.00, mag=8, bounce=0, crit=1.90, grav=0.15, price=34000),
}


def _price(raw: int) -> int:
    return max(100, int(raw) // 100 * 100)


def _check_item(value: str) -> str:
    if not value or len(value) > 15:
        raise ValueError(f"item id {value!r} is empty or longer than 15")
    return value


def _check_loc(value: str) -> str:
    if not value or len(value) > 31:
        raise ValueError(f"loc id {value!r} is empty or longer than 31")
    return value


def _blank_gear(**overrides: object) -> Gear:
    base: dict[str, object] = dict(
        key="",
        kind="weapon",
        weapon_class="Saber",
        element_key="Carbon",
        mark_index=0,
        grade="C",
        family="",
        level=1,
        price=100,
        buyback_percent=40,
        damage=1,
        range_m=1,
        fire_rate=1.0,
        heat=1,
        accuracy=1.0,
        knockback=1.0,
        charge=0.1,
        magazine=0,
        status=0.0,
        speed=1,
        bounces=0,
        crit=1.0,
        gravity=0.0,
        charge_pool=0,
        time_to_make=1,
        recipe=(),
        stats=(),
        base_stat="",
        required_tech="",
        label_key="",
        parent_key="",
        parent_kind="",
        radius=0.2,
        homing=False,
        piercing=False,
        chargeable=False,
        craftable=False,
        product_id="",
        tech_id="",
        projectile_id="",
        recipe_id="",
        buy_reward_id="",
        sell_reward_id="",
        use_reward_id="",
        name_id="",
        lower_id="",
        sub_id="",
        desc_id="",
        buy_option_id="",
        sell_option_id="",
        upgrade_puzzle="",
        sell_upgrade_puzzle="",
    )
    base.update(overrides)
    return Gear(**base)  # type: ignore[arg-type]


def _weapon_stats(info: WeaponClass, element: Element, gear: Gear) -> tuple[tuple[str, str], ...]:
    stats = [(info.damage_stat, f6(gear.damage))]
    if info.range_stat:
        stats.append((info.range_stat, f6(gear.range_m)))
    if info.rate_stat:
        stats.append((info.rate_stat, f6(gear.fire_rate)))
    if info.spread_stat:
        stats.append((info.spread_stat, f6(gear.accuracy)))
    if info.charge_stat:
        stats.append((info.charge_stat, f6(gear.charge)))
    if info.bounce_stat:
        stats.append((info.bounce_stat, f6(gear.bounces)))
    if info.clip_stat:
        stats.append((info.clip_stat, f6(gear.magazine)))
    if gear.status > 0 and element.damage in {"Explosion", "CombatEffects"}:
        stats.append(("Weapon_FireDOT_Duration", f6(gear.status)))
        stats.append(("Weapon_FireDOT_DPS", f6(max(1, gear.damage // 10))))
    elif gear.status > 0:
        stats.append(("Weapon_Stun_Duration", f6(gear.status)))
    if info.piercing:
        stats.append(("Weapon_ChargedProjectile_Drain", f6(gear.heat)))
    return tuple(stats)


def _craft(element: Element, index: int, tier_index: int) -> tuple[Ingredient, ...]:
    second = "LAND3" if index >= 5 else "LAND2"
    if second == element.fuel_id:
        second = "FUEL2"
    items = [
        Ingredient(element.fuel_id, 30 + index * 8 + tier_index * 6, element.fuel_kind),
        Ingredient(second, 20 + index * 4, "Substance"),
    ]
    if index >= 6:
        items.append(Ingredient("MICROCHIP", 1, "Product"))
    return tuple(items)


def _make_weapon(
    info: WeaponClass,
    index: int,
    element: Element,
    tier: str,
    *,
    ultimate: bool,
    ratio: tuple[int, int, int],
) -> Gear:
    base = _CLASS_BASE[info.key]
    family = f"{info.code}{index + 1:02d}"
    tier_index = TIERS.index(tier)
    ident = f"Z{family}{tier}" if ultimate else f"{family}{tier}"
    damage = int(base["damage"]) + index * 12
    range_m = int(base["range_m"]) + index * (1 if info.key == "Saber" else 2)
    damage = max(1, round(damage * _TIER_DAMAGE[tier]))
    range_m += _TIER_RANGE[tier]
    if ultimate:
        damage = int(damage * 1.8)
        range_m += 2
    level = 1 + index // 2 + _TIER_LEVEL[tier]
    if ultimate:
        level = min(10, level + 3)
    else:
        level = min(10, level)
    price = _price(round(int(base["price"]) * (index + 1) * _TIER_PRICE[tier]))
    if ultimate:
        price = _price(price * 4)
    status = 0 if index % 3 == 0 else float(1 + (index % 3))
    magazine = int(base["mag"]) + (index if int(base["mag"]) else 0)
    gear = _blank_gear(
        key=ident,
        kind="ultimate" if ultimate else "weapon",
        weapon_class=info.key,
        element_key=element.key,
        mark_index=index,
        grade=tier,
        family=family,
        level=level,
        price=price,
        buyback_percent=40,
        damage=damage,
        range_m=range_m,
        fire_rate=float(base["fire"]) + index * 0.04,
        heat=max(3, int(base["heat"]) + (index % 4) - (1 if ultimate else 0)),
        accuracy=float(base["acc"]) + (index % 3) * 0.4,
        knockback=float(base["knock"]) + index,
        charge=float(base["wind"]),
        magazine=magazine,
        status=status,
        speed=int(base["speed"]),
        bounces=int(base["bounce"]) + (1 if info.key == "Throw" and index >= 6 else 0),
        crit=float(base["crit"]) + index * 0.03 + tier_index * 0.05 + (0.2 if ultimate else 0),
        gravity=float(base["grav"]),
        charge_pool=(100 + level * 30) * (3 if ultimate else 2) // 2,
        time_to_make=(8 if ultimate else 4) + level,
        parent_key=family,
        parent_kind="weapon",
        radius=info.radius,
        homing=info.homing,
        piercing=info.piercing,
        chargeable=True,
        craftable=True,
        product_id=_check_item(f"NHZ_{family}{tier}" if ultimate else f"NH_{family}{tier}"),
        tech_id=_check_item(f"NH_TZ_{family}{tier}" if ultimate else f"NH_T_{family}{tier}"),
        projectile_id=_check_item(f"NH_PZ_{family}{tier}" if ultimate else f"NH_P_{family}{tier}"),
        recipe_id=_check_item(f"NHRZ_{family}{tier}" if ultimate else f"NHR_{family}{tier}"),
        buy_reward_id=_check_item(f"NHBZ_{family}{tier}" if ultimate else f"NHB_{family}{tier}"),
        sell_reward_id=_check_item(f"NHSZ_{family}{tier}" if ultimate else f"NHS_{family}{tier}"),
        use_reward_id=_check_item(f"NHUZ_{family}{tier}" if ultimate else f"NHU_{family}{tier}"),
        name_id=_check_loc(f"NHZ_{family}{tier}_NAME" if ultimate else f"NH_{family}{tier}_NAME"),
        lower_id=_check_loc(f"NHZ_{family}{tier}_NAML" if ultimate else f"NH_{family}{tier}_NAML"),
        sub_id=_check_loc(f"NHZ_{family}{tier}_SUB" if ultimate else f"NH_{family}{tier}_SUB"),
        desc_id=_check_loc(f"NHZ_{family}{tier}_DESC" if ultimate else f"NH_{family}{tier}_DESC"),
        buy_option_id=_check_loc(f"NH_BUYZ_{family}{tier}" if ultimate else f"NH_BUY_{family}{tier}"),
        sell_option_id=_check_loc(f"NH_SELZ_{family}{tier}" if ultimate else f"NH_SELL_{family}{tier}"),
        upgrade_puzzle=f"NH_WUP_{ident}",
        sell_upgrade_puzzle=f"NH_WSP_{ident}",
    )
    recipe = (
        (
            Ingredient(DRAGON_HORN, ratio[0], "Product"),
            Ingredient(DRAGON_BLOOD, ratio[1], "Product"),
            Ingredient(DRAGON_SCALE, ratio[2], "Product"),
        )
        if ultimate
        else _craft(element, index, tier_index)
    )
    gear = _blank_gear(**{**gear.__dict__, "recipe": recipe})
    return _blank_gear(**{**gear.__dict__, "stats": _weapon_stats(info, element, gear), "base_stat": info.damage_stat})


def _bonus(source: str, scale: float, parent: Gear) -> str:
    if source == "damage":
        return f6(max(1, round(parent.damage * scale)))
    if source == "range":
        return f6(max(1, round(parent.range_m * scale)))
    if source == "speed":
        return f6(max(1, round(parent.speed * scale)))
    if source == "rate":
        return f6(max(0.05, parent.fire_rate * scale))
    if source == "flat":
        return f6(scale)
    if source == "neg":
        return f6(-abs(scale))
    raise ValueError(source)


def _make_upgrade(parent: Gear, spec: tuple[str, str, str, float, str]) -> Gear:
    code, stat, source, scale, label = spec
    bonus = _bonus(source, scale, parent)
    return _blank_gear(
        key=f"{parent.key}_{code}",
        kind="upgrade",
        weapon_class=parent.weapon_class,
        element_key=parent.element_key,
        mark_index=parent.mark_index,
        grade=parent.grade,
        family=parent.family,
        level=parent.level,
        price=_price(max(1000, parent.price * 15 // 100)),
        buyback_percent=40,
        damage=parent.damage,
        range_m=parent.range_m,
        fire_rate=parent.fire_rate,
        heat=parent.heat,
        accuracy=parent.accuracy,
        knockback=parent.knockback,
        charge=parent.charge,
        magazine=parent.magazine,
        status=parent.status,
        speed=parent.speed,
        bounces=parent.bounces,
        crit=parent.crit,
        gravity=parent.gravity,
        stats=((stat, bonus),),
        base_stat=stat,
        required_tech=parent.tech_id,
        label_key=label,
        parent_key=parent.key,
        parent_kind=parent.kind,
        chargeable=False,
        craftable=False,
        product_id=_check_item(f"NHX_{parent.key}_{code}"),
        tech_id=_check_item(f"NHT_{parent.key}_{code}"),
        buy_reward_id=_check_item(f"NHXB_{parent.key}_{code}"),
        sell_reward_id=_check_item(f"NHXS_{parent.key}_{code}"),
        use_reward_id=_check_item(f"NHV_{parent.key}_{code}"),
        name_id=_check_loc(f"NHX_{parent.key}_{code}_NAME"),
        lower_id=_check_loc(f"NHX_{parent.key}_{code}_NAML"),
        sub_id=_check_loc(f"NHX_{parent.key}_{code}_SUB"),
        desc_id=_check_loc(f"NHX_{parent.key}_{code}_DESC"),
        buy_option_id=_check_loc(f"NH_BX_{parent.key}_{code}"),
        sell_option_id=_check_loc(f"NH_SX_{parent.key}_{code}"),
    )


def _dragon_ratios(count: int) -> list[tuple[int, int, int]]:
    triples: list[tuple[int, int, int]] = []
    for horn in range(1, 10):
        for blood in range(1, 9):
            for scale in range(1, 8):
                triples.append((horn, blood, scale))
                if len(triples) == count:
                    return triples
    raise ValueError("not enough dragon mixes")


def _build_all() -> tuple[Gear, ...]:
    element_list = list(ELEMENTS.values())
    ratios = _dragon_ratios(len(CLASSES) * len(MARKS) * len(TIERS))
    weapons: list[Gear] = []
    ultimates: list[Gear] = []
    ratio_at = 0
    for class_index, info in enumerate(CLASSES.values()):
        for index in range(len(MARKS)):
            element = element_list[(class_index * len(MARKS) + index) % len(element_list)]
            for tier in TIERS:
                weapons.append(_make_weapon(info, index, element, tier, ultimate=False, ratio=(1, 1, 1)))
                ultimates.append(_make_weapon(info, index, element, tier, ultimate=True, ratio=ratios[ratio_at]))
                ratio_at += 1
    upgrades: list[Gear] = []
    for parent in (*weapons, *ultimates):
        for spec in UPGRADE_SPECS[parent.weapon_class]:
            upgrades.append(_make_upgrade(parent, spec))
    crate = _blank_gear(
        key="CRATE",
        kind="crate",
        element_key="",
        grade="C",
        family="",
        level=1,
        price=5000,
        buyback_percent=40,
        chargeable=False,
        craftable=False,
        product_id=_check_item(CRATE_ID),
        sell_reward_id=_check_item(CRATE_SELL_REWARD),
        use_reward_id=_check_item(PLANET_REWARD),
        name_id="NH_WCRATE_NAME",
        lower_id="NH_WCRATE_NAME",
        sub_id="NH_WCRATE_SUB",
        desc_id="NH_WCRATE_DESC",
        sell_option_id="NH_WCRATE_SELL",
    )
    return tuple((*weapons, *ultimates, *upgrades, crate))


ALL_GEAR: tuple[Gear, ...] = _build_all()


def visible(ready: bool) -> tuple[Gear, ...]:
    """Ultimates, and their upgrades, stay out until the dragon parts are real."""
    kept = []
    for gear in ALL_GEAR:
        dragon_only = gear.kind == "ultimate" or gear.parent_kind == "ultimate"
        if dragon_only and not ready:
            continue
        kept.append(gear)
    return tuple(kept)


def by_kind(ready: bool, kind: str) -> tuple[Gear, ...]:
    return tuple(gear for gear in visible(ready) if gear.kind == kind)


def assert_catalog() -> None:
    if len(CLASSES) < 5:
        raise ValueError("need at least five weapon classes")
    if len(ELEMENTS) < 20:
        raise ValueError("need at least twenty elements")
    if len(MARKS) < 10:
        raise ValueError("need at least ten weapons in a class")
    for info in CLASSES.values():
        owned = [gear for gear in ALL_GEAR if gear.kind == "weapon" and gear.weapon_class == info.key]
        if len({gear.family for gear in owned}) < 10:
            raise ValueError(f"{info.key} has fewer than ten weapons")
        for family in {gear.family for gear in owned}:
            grades = [gear.grade for gear in owned if gear.family == family]
            if grades != list(TIERS):
                raise ValueError(f"{info.key} {family} tiers are {grades}")
        specs = UPGRADE_SPECS[info.key]
        if len(specs) < 12:
            raise ValueError(f"{info.key} needs twelve upgrades")
        if len({spec[0] for spec in specs}) != len(specs):
            raise ValueError(f"{info.key} upgrade codes repeat")
        if not any(spec[4] in {"damage", "melee", "burst", "rail"} for spec in specs):
            raise ValueError(f"{info.key} needs a damage upgrade")
    used = {gear.element_key for gear in ALL_GEAR if gear.kind == "weapon"}
    if used != set(ELEMENTS):
        raise ValueError("every element needs a weapon")
    ratios = []
    item_ids: list[str] = []
    loc_ids = list(DEALER_LOC)
    for gear in ALL_GEAR:
        if gear.kind in {"weapon", "ultimate"}:
            if gear.charge_pool <= 0 or gear.price <= 0 or gear.damage <= 0:
                raise ValueError(f"{gear.product_id} is missing a charge, a price, or damage")
            if not 1 <= len(gear.recipe) <= 3:
                raise ValueError(f"{gear.product_id} needs one to three ingredients")
            element = ELEMENTS[gear.element_key]
            if not gear.chargeable or not element.fuel_id:
                raise ValueError(f"{gear.product_id} has no refill")
        if gear.kind == "ultimate":
            parts = tuple(item.item_id for item in gear.recipe)
            if parts != DRAGON_PARTS:
                raise ValueError(f"{gear.product_id} is not horn, blood, and scale")
            ratios.append(tuple(item.amount for item in gear.recipe))
        if gear.kind == "upgrade":
            if gear.required_tech == "" or len(gear.stats) != 1:
                raise ValueError(f"{gear.product_id} is not one stat on one weapon")
            stat = gear.stats[0][0]
            if stat not in _STAT_NAMES:
                raise ValueError(f"{gear.product_id} uses an unknown stat {stat}")
            if len(UPGRADE_SPECS[gear.weapon_class]) < 12:
                raise ValueError(gear.product_id)
        if gear.price and gear.buyback_units() >= gear.price:
            raise ValueError(f"{gear.product_id} buyback is not under the shelf price")
        for item_id in gear.item_ids():
            _check_item(item_id)
            item_ids.append(item_id)
        for loc_id in gear.loc_ids():
            _check_loc(loc_id)
            loc_ids.append(loc_id)
        if len(gear.upgrade_puzzle) > 31 or len(gear.sell_upgrade_puzzle) > 31:
            raise ValueError(f"{gear.key} puzzle id is too long")
    if len(item_ids) != len(set(item_ids)):
        raise ValueError("gear item ids repeat")
    if len(loc_ids) != len(set(loc_ids)):
        raise ValueError("gear loc ids repeat")
    if len(ratios) != len(set(ratios)):
        raise ValueError("ultimate dragon mixes repeat")
    if "Saber" not in CLASSES or "Throw" not in CLASSES:
        raise ValueError("the pack needs a saber and a boomerang")


assert_catalog()
