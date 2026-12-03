// Catálogo compartido de ítems de la ruleta y variantes de cofre.
// Los índices (0..15) coinciden 1 a 1 con Texture.item_XX y Texture.nombre_XX.

export const ITEMS_RULETA = [
  { key: "diamond",           id: "minecraft:diamond",                amount: 4,  name: "Diamante x4",            peso: 10 },
  { key: "emerald",           id: "minecraft:emerald",                amount: 6,  name: "Esmeralda x6",           peso: 14 },
  { key: "gold_ingot",        id: "minecraft:gold_ingot",             amount: 8,  name: "Lingote de Oro x8",      peso: 18 },
  { key: "netherite_ingot",   id: "minecraft:netherite_ingot",        amount: 1,  name: "Lingote de Netherita",   peso: 6  },
  { key: "netherite_sword",   id: "minecraft:netherite_sword",        amount: 1,  name: "Espada de Netherita",    peso: 6  },
  { key: "diamond_pickaxe",   id: "minecraft:diamond_pickaxe",        amount: 1,  name: "Pico de Diamante",       peso: 10 },
  { key: "apple_golden",      id: "minecraft:enchanted_golden_apple", amount: 1,  name: "Manzana Encantada",      peso: 5  },
  { key: "totem",             id: "minecraft:totem_of_undying",       amount: 1,  name: "Totem de Inmortalidad",  peso: 6  },
  { key: "elytra",            id: "minecraft:elytra",                 amount: 1,  name: "Elitros",                peso: 5  },
  { key: "trident",           id: "minecraft:trident",                amount: 1,  name: "Tridente",               peso: 8  },
  { key: "ender_pearl",       id: "minecraft:ender_pearl",            amount: 6,  name: "Perla de Ender x6",      peso: 14 },
  { key: "nether_star",       id: "minecraft:nether_star",            amount: 1,  name: "Estrella del Nether",    peso: 5  },
  { key: "mace",              id: "minecraft:mace",                   amount: 1,  name: "Maza",                   peso: 5  },
  { key: "wind_charge",       id: "minecraft:wind_charge",            amount: 16, name: "Carga de Viento x16",    peso: 18 },
  { key: "experience_bottle", id: "minecraft:experience_bottle",      amount: 16, name: "Frasco de Exp. x16",     peso: 18 },
  { key: "amethyst_shard",    id: "minecraft:amethyst_shard",         amount: 12, name: "Fragmento Amatista x12", peso: 15 },
];

function particulasDe(color) {
  return {
    aura:      `cofre_ruleta:aura_${color}`,
    abrir:     `cofre_ruleta:abrir_${color}`,
    subida:    `cofre_ruleta:subida_${color}`,
    premio:    `cofre_ruleta:premio_${color}`,
    explosion: `cofre_ruleta:explosion_${color}`,
  };
}

export const COFRES_POR_ITEM = {
  "cofre_ruleta:cofre_madera":   { skin: 0, nombre: "Cofre de Madera",   ...particulasDe("madera") },
  "cofre_ruleta:cofre_hierro":   { skin: 1, nombre: "Cofre de Hierro",   ...particulasDe("hierro") },
  "cofre_ruleta:cofre_oro":      { skin: 2, nombre: "Cofre de Oro",      ...particulasDe("oro") },
  "cofre_ruleta:cofre_diamante": { skin: 3, nombre: "Cofre de Diamante", ...particulasDe("diamante") },
  "cofre_ruleta:cofre_amatista": { skin: 4, nombre: "Cofre Amatista",    ...particulasDe("amatista") },
};
